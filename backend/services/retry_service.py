"""
Retry service for handling transient failures in backend operations
"""
import asyncio
import logging
import time
from typing import Any, Callable, Optional, Type, Union, List, Dict
from functools import wraps
from dataclasses import dataclass
from enum import Enum
import random

from .error_service import ErrorCategory, ErrorSeverity, classify_error

logger = logging.getLogger(__name__)


class RetryStrategy(Enum):
    """Retry strategy types"""
    FIXED_DELAY = "fixed_delay"
    EXPONENTIAL_BACKOFF = "exponential_backoff"
    LINEAR_BACKOFF = "linear_backoff"
    CUSTOM = "custom"


@dataclass
class RetryConfig:
    """Configuration for retry behavior"""
    max_attempts: int = 3
    base_delay: float = 1.0  # seconds
    max_delay: float = 30.0  # seconds
    backoff_multiplier: float = 2.0
    jitter: bool = True
    jitter_factor: float = 0.1  # 10% jitter
    strategy: RetryStrategy = RetryStrategy.EXPONENTIAL_BACKOFF
    retryable_categories: List[ErrorCategory] = None
    retryable_exceptions: List[Type[Exception]] = None
    custom_delay_func: Optional[Callable[[int, Exception], float]] = None
    
    def __post_init__(self):
        if self.retryable_categories is None:
            self.retryable_categories = [
                ErrorCategory.NETWORK_ERROR,
                ErrorCategory.RATE_LIMIT,
                ErrorCategory.EXTERNAL_SERVICE,
                ErrorCategory.DATABASE_ERROR,
                ErrorCategory.LLM_ERROR,
            ]
        
        if self.retryable_exceptions is None:
            self.retryable_exceptions = [
                ConnectionError,
                TimeoutError,
                OSError,
            ]


class RetryableError(Exception):
    """Exception that indicates an operation should be retried"""
    def __init__(self, message: str, retry_after: Optional[float] = None):
        super().__init__(message)
        self.retry_after = retry_after


class NonRetryableError(Exception):
    """Exception that indicates an operation should not be retried"""
    pass


class RetryService:
    """Service for handling retry logic"""
    
    def __init__(self, config: Optional[RetryConfig] = None):
        self.config = config or RetryConfig()
    
    def should_retry(self, error: Exception, attempt: int) -> bool:
        """Determine if an error should be retried"""
        
        # Check if we've exceeded max attempts
        if attempt >= self.config.max_attempts:
            return False
        
        # Check for explicit non-retryable errors
        if isinstance(error, NonRetryableError):
            return False
        
        # Check for explicit retryable errors
        if isinstance(error, RetryableError):
            return True
        
        # Check exception types
        if any(isinstance(error, exc_type) for exc_type in self.config.retryable_exceptions):
            return True
        
        # Classify error and check category
        classified_error = classify_error(error)
        
        # Don't retry critical errors
        if classified_error.severity == ErrorSeverity.CRITICAL:
            return False
        
        # Check if error category is retryable
        return classified_error.category in self.config.retryable_categories
    
    def calculate_delay(self, attempt: int, error: Optional[Exception] = None) -> float:
        """Calculate delay before next retry attempt"""
        
        # Check for explicit retry-after in error
        if isinstance(error, RetryableError) and error.retry_after:
            return min(error.retry_after, self.config.max_delay)
        
        # Check for rate limit retry-after
        if hasattr(error, 'retry_after') and error.retry_after:
            return min(error.retry_after, self.config.max_delay)
        
        # Use custom delay function if provided
        if self.config.custom_delay_func:
            delay = self.config.custom_delay_func(attempt, error)
            return min(delay, self.config.max_delay)
        
        # Calculate delay based on strategy
        if self.config.strategy == RetryStrategy.FIXED_DELAY:
            delay = self.config.base_delay
        elif self.config.strategy == RetryStrategy.LINEAR_BACKOFF:
            delay = self.config.base_delay * attempt
        elif self.config.strategy == RetryStrategy.EXPONENTIAL_BACKOFF:
            delay = self.config.base_delay * (self.config.backoff_multiplier ** (attempt - 1))
        else:
            delay = self.config.base_delay
        
        # Add jitter if enabled
        if self.config.jitter:
            jitter_amount = delay * self.config.jitter_factor
            jitter = random.uniform(-jitter_amount, jitter_amount)
            delay += jitter
        
        # Ensure delay is within bounds
        return max(0, min(delay, self.config.max_delay))
    
    async def execute_with_retry(
        self, 
        func: Callable[..., Any], 
        *args, 
        **kwargs
    ) -> Any:
        """Execute a function with retry logic"""
        
        last_error = None
        
        for attempt in range(1, self.config.max_attempts + 1):
            try:
                logger.debug(f"Executing function {func.__name__}, attempt {attempt}")
                
                if asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)
                
                if attempt > 1:
                    logger.info(f"Function {func.__name__} succeeded on attempt {attempt}")
                
                return result
                
            except Exception as error:
                last_error = error
                
                logger.warning(
                    f"Function {func.__name__} failed on attempt {attempt}: {error}"
                )
                
                if not self.should_retry(error, attempt):
                    logger.error(
                        f"Function {func.__name__} failed permanently after {attempt} attempts"
                    )
                    raise error
                
                if attempt < self.config.max_attempts:
                    delay = self.calculate_delay(attempt, error)
                    logger.info(
                        f"Retrying function {func.__name__} in {delay:.2f} seconds "
                        f"(attempt {attempt + 1}/{self.config.max_attempts})"
                    )
                    await asyncio.sleep(delay)
        
        # This should never be reached, but just in case
        raise last_error or Exception("Unknown error in retry logic")


# Decorator for automatic retry
def retry(config: Optional[RetryConfig] = None):
    """Decorator to add retry functionality to functions"""
    
    def decorator(func: Callable):
        retry_service = RetryService(config)
        
        if asyncio.iscoroutinefunction(func):
            @wraps(func)
            async def async_wrapper(*args, **kwargs):
                return await retry_service.execute_with_retry(func, *args, **kwargs)
            return async_wrapper
        else:
            @wraps(func)
            def sync_wrapper(*args, **kwargs):
                # Convert sync function to async for retry service
                async def async_func():
                    return func(*args, **kwargs)
                
                # Run in event loop
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                
                return loop.run_until_complete(
                    retry_service.execute_with_retry(async_func)
                )
            return sync_wrapper
    
    return decorator


# Specific retry configurations for common scenarios
class RetryConfigs:
    """Predefined retry configurations for common scenarios"""
    
    @staticmethod
    def network_operations() -> RetryConfig:
        """Configuration for network operations"""
        return RetryConfig(
            max_attempts=3,
            base_delay=1.0,
            max_delay=10.0,
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            retryable_categories=[
                ErrorCategory.NETWORK_ERROR,
                ErrorCategory.EXTERNAL_SERVICE,
            ]
        )
    
    @staticmethod
    def database_operations() -> RetryConfig:
        """Configuration for database operations"""
        return RetryConfig(
            max_attempts=3,
            base_delay=0.5,
            max_delay=5.0,
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            retryable_categories=[
                ErrorCategory.DATABASE_ERROR,
            ]
        )
    
    @staticmethod
    def file_operations() -> RetryConfig:
        """Configuration for file operations"""
        return RetryConfig(
            max_attempts=2,
            base_delay=1.0,
            max_delay=5.0,
            strategy=RetryStrategy.FIXED_DELAY,
            retryable_categories=[
                ErrorCategory.FILE_PROCESSING,
                ErrorCategory.SYSTEM_ERROR,
            ]
        )
    
    @staticmethod
    def llm_operations() -> RetryConfig:
        """Configuration for LLM operations"""
        return RetryConfig(
            max_attempts=3,
            base_delay=2.0,
            max_delay=60.0,
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            retryable_categories=[
                ErrorCategory.LLM_ERROR,
                ErrorCategory.RATE_LIMIT,
                ErrorCategory.NETWORK_ERROR,
            ]
        )
    
    @staticmethod
    def document_processing() -> RetryConfig:
        """Configuration for document processing operations"""
        return RetryConfig(
            max_attempts=2,
            base_delay=1.0,
            max_delay=10.0,
            strategy=RetryStrategy.LINEAR_BACKOFF,
            retryable_categories=[
                ErrorCategory.DOCUMENT_PROCESSING,
                ErrorCategory.FILE_PROCESSING,
            ]
        )


# Context manager for retry operations
class RetryContext:
    """Context manager for retry operations with progress tracking"""
    
    def __init__(self, config: Optional[RetryConfig] = None):
        self.retry_service = RetryService(config)
        self.attempt = 0
        self.start_time = None
        self.last_error = None
    
    async def __aenter__(self):
        self.start_time = time.time()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_val:
            self.last_error = exc_val
            total_time = time.time() - self.start_time
            logger.info(
                f"Retry context completed with error after {total_time:.2f}s, "
                f"{self.attempt} attempts"
            )
        return False
    
    async def execute(self, func: Callable[..., Any], *args, **kwargs) -> Any:
        """Execute function within retry context"""
        return await self.retry_service.execute_with_retry(func, *args, **kwargs)


# Utility functions
async def retry_on_failure(
    func: Callable[..., Any],
    *args,
    config: Optional[RetryConfig] = None,
    **kwargs
) -> Any:
    """Utility function to retry a function call"""
    retry_service = RetryService(config)
    return await retry_service.execute_with_retry(func, *args, **kwargs)


def create_retryable_error(message: str, retry_after: Optional[float] = None) -> RetryableError:
    """Create a retryable error"""
    return RetryableError(message, retry_after)


def create_non_retryable_error(message: str) -> NonRetryableError:
    """Create a non-retryable error"""
    return NonRetryableError(message)


# Global retry service instances for common scenarios
network_retry = RetryService(RetryConfigs.network_operations())
database_retry = RetryService(RetryConfigs.database_operations())
file_retry = RetryService(RetryConfigs.file_operations())
llm_retry = RetryService(RetryConfigs.llm_operations())
document_retry = RetryService(RetryConfigs.document_processing())