"""
Tests for retry service functionality
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from services.retry_service import (
    RetryService,
    RetryConfig,
    RetryStrategy,
    RetryableError,
    NonRetryableError,
    RetryConfigs,
    retry,
    retry_on_failure,
    network_retry,
    database_retry,
    llm_retry
)
from services.error_service import ErrorCategory, ErrorSeverity


class TestRetryConfig:
    """Test retry configuration"""
    
    def test_default_config(self):
        """Test default retry configuration"""
        config = RetryConfig()
        
        assert config.max_attempts == 3
        assert config.base_delay == 1.0
        assert config.max_delay == 30.0
        assert config.backoff_multiplier == 2.0
        assert config.jitter is True
        assert config.strategy == RetryStrategy.EXPONENTIAL_BACKOFF
        assert ErrorCategory.NETWORK_ERROR in config.retryable_categories
        assert ConnectionError in config.retryable_exceptions
    
    def test_custom_config(self):
        """Test custom retry configuration"""
        config = RetryConfig(
            max_attempts=5,
            base_delay=2.0,
            strategy=RetryStrategy.FIXED_DELAY,
            retryable_categories=[ErrorCategory.VALIDATION]
        )
        
        assert config.max_attempts == 5
        assert config.base_delay == 2.0
        assert config.strategy == RetryStrategy.FIXED_DELAY
        assert config.retryable_categories == [ErrorCategory.VALIDATION]


class TestRetryService:
    """Test retry service functionality"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.config = RetryConfig(max_attempts=3, base_delay=0.1, jitter=False)
        self.retry_service = RetryService(self.config)
    
    def test_should_retry_retryable_error(self):
        """Test that retryable errors are identified correctly"""
        error = ConnectionError("Network error")
        assert self.retry_service.should_retry(error, 1) is True
        assert self.retry_service.should_retry(error, 2) is True
        assert self.retry_service.should_retry(error, 3) is False  # Max attempts reached
    
    def test_should_retry_non_retryable_error(self):
        """Test that non-retryable errors are identified correctly"""
        error = NonRetryableError("Do not retry")
        assert self.retry_service.should_retry(error, 1) is False
    
    def test_should_retry_explicit_retryable_error(self):
        """Test explicit retryable errors"""
        error = RetryableError("Please retry")
        assert self.retry_service.should_retry(error, 1) is True
    
    def test_should_retry_critical_error(self):
        """Test that critical errors are not retried"""
        with patch('services.retry_service.classify_error') as mock_classify:
            mock_classify.return_value.severity = ErrorSeverity.CRITICAL
            mock_classify.return_value.category = ErrorCategory.NETWORK_ERROR
            
            error = Exception("Critical error")
            assert self.retry_service.should_retry(error, 1) is False
    
    def test_calculate_delay_fixed(self):
        """Test fixed delay calculation"""
        config = RetryConfig(strategy=RetryStrategy.FIXED_DELAY, base_delay=2.0, jitter=False)
        service = RetryService(config)
        
        assert service.calculate_delay(1) == 2.0
        assert service.calculate_delay(2) == 2.0
        assert service.calculate_delay(3) == 2.0
    
    def test_calculate_delay_linear(self):
        """Test linear backoff delay calculation"""
        config = RetryConfig(strategy=RetryStrategy.LINEAR_BACKOFF, base_delay=1.0, jitter=False)
        service = RetryService(config)
        
        assert service.calculate_delay(1) == 1.0
        assert service.calculate_delay(2) == 2.0
        assert service.calculate_delay(3) == 3.0
    
    def test_calculate_delay_exponential(self):
        """Test exponential backoff delay calculation"""
        config = RetryConfig(
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            base_delay=1.0,
            backoff_multiplier=2.0,
            jitter=False
        )
        service = RetryService(config)
        
        assert service.calculate_delay(1) == 1.0
        assert service.calculate_delay(2) == 2.0
        assert service.calculate_delay(3) == 4.0
    
    def test_calculate_delay_with_max_delay(self):
        """Test delay calculation with maximum delay limit"""
        config = RetryConfig(
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            base_delay=10.0,
            max_delay=15.0,
            jitter=False
        )
        service = RetryService(config)
        
        assert service.calculate_delay(1) == 10.0
        assert service.calculate_delay(2) == 15.0  # Capped at max_delay
        assert service.calculate_delay(3) == 15.0  # Still capped
    
    def test_calculate_delay_with_retry_after(self):
        """Test delay calculation with retry-after from error"""
        error = RetryableError("Rate limited", retry_after=5.0)
        delay = self.retry_service.calculate_delay(1, error)
        assert delay == 5.0
    
    def test_calculate_delay_with_jitter(self):
        """Test delay calculation with jitter"""
        config = RetryConfig(base_delay=1.0, jitter=True, jitter_factor=0.1)
        service = RetryService(config)
        
        delays = [service.calculate_delay(1) for _ in range(10)]
        
        # All delays should be close to 1.0 but slightly different due to jitter
        assert all(0.9 <= delay <= 1.1 for delay in delays)
        assert len(set(delays)) > 1  # Should have some variation
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_success_first_attempt(self):
        """Test successful execution on first attempt"""
        async def success_func():
            return "success"
        
        result = await self.retry_service.execute_with_retry(success_func)
        assert result == "success"
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_success_after_retries(self):
        """Test successful execution after retries"""
        call_count = 0
        
        async def retry_then_success():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ConnectionError("Network error")
            return "success"
        
        result = await self.retry_service.execute_with_retry(retry_then_success)
        assert result == "success"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_max_attempts_exceeded(self):
        """Test failure when max attempts are exceeded"""
        async def always_fail():
            raise ConnectionError("Network error")
        
        with pytest.raises(ConnectionError):
            await self.retry_service.execute_with_retry(always_fail)
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_non_retryable_error(self):
        """Test immediate failure for non-retryable errors"""
        async def non_retryable_error():
            raise NonRetryableError("Do not retry")
        
        with pytest.raises(NonRetryableError):
            await self.retry_service.execute_with_retry(non_retryable_error)
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_sync_function(self):
        """Test retry with synchronous function"""
        call_count = 0
        
        def retry_then_success():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Network error")
            return "success"
        
        result = await self.retry_service.execute_with_retry(retry_then_success)
        assert result == "success"
        assert call_count == 2


class TestRetryDecorator:
    """Test retry decorator functionality"""
    
    @pytest.mark.asyncio
    async def test_retry_decorator_async(self):
        """Test retry decorator with async function"""
        call_count = 0
        
        @retry(RetryConfig(max_attempts=3, base_delay=0.01, jitter=False))
        async def async_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Network error")
            return "success"
        
        result = await async_function()
        assert result == "success"
        assert call_count == 2
    
    def test_retry_decorator_sync(self):
        """Test retry decorator with sync function"""
        call_count = 0
        
        @retry(RetryConfig(max_attempts=3, base_delay=0.01, jitter=False))
        def sync_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Network error")
            return "success"
        
        result = sync_function()
        assert result == "success"
        assert call_count == 2


class TestRetryConfigs:
    """Test predefined retry configurations"""
    
    def test_network_operations_config(self):
        """Test network operations retry configuration"""
        config = RetryConfigs.network_operations()
        
        assert config.max_attempts == 3
        assert ErrorCategory.NETWORK_ERROR in config.retryable_categories
        assert ErrorCategory.EXTERNAL_SERVICE in config.retryable_categories
    
    def test_database_operations_config(self):
        """Test database operations retry configuration"""
        config = RetryConfigs.database_operations()
        
        assert config.max_attempts == 3
        assert ErrorCategory.DATABASE_ERROR in config.retryable_categories
        assert config.base_delay == 0.5
        assert config.max_delay == 5.0
    
    def test_file_operations_config(self):
        """Test file operations retry configuration"""
        config = RetryConfigs.file_operations()
        
        assert config.max_attempts == 2
        assert ErrorCategory.FILE_PROCESSING in config.retryable_categories
        assert config.strategy == RetryStrategy.FIXED_DELAY
    
    def test_llm_operations_config(self):
        """Test LLM operations retry configuration"""
        config = RetryConfigs.llm_operations()
        
        assert config.max_attempts == 3
        assert ErrorCategory.LLM_ERROR in config.retryable_categories
        assert ErrorCategory.RATE_LIMIT in config.retryable_categories
        assert config.max_delay == 60.0
    
    def test_document_processing_config(self):
        """Test document processing retry configuration"""
        config = RetryConfigs.document_processing()
        
        assert config.max_attempts == 2
        assert ErrorCategory.DOCUMENT_PROCESSING in config.retryable_categories
        assert config.strategy == RetryStrategy.LINEAR_BACKOFF


class TestRetryContext:
    """Test retry context manager"""
    
    @pytest.mark.asyncio
    async def test_retry_context_success(self):
        """Test retry context with successful execution"""
        from services.retry_service import RetryContext
        
        config = RetryConfig(max_attempts=3, base_delay=0.01)
        
        async with RetryContext(config) as ctx:
            result = await ctx.execute(lambda: "success")
            assert result == "success"
    
    @pytest.mark.asyncio
    async def test_retry_context_with_retries(self):
        """Test retry context with retries"""
        from services.retry_service import RetryContext
        
        config = RetryConfig(max_attempts=3, base_delay=0.01)
        call_count = 0
        
        async def retry_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Network error")
            return "success"
        
        async with RetryContext(config) as ctx:
            result = await ctx.execute(retry_function)
            assert result == "success"
            assert call_count == 2


class TestUtilityFunctions:
    """Test utility functions"""
    
    @pytest.mark.asyncio
    async def test_retry_on_failure(self):
        """Test retry_on_failure utility function"""
        call_count = 0
        
        async def test_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Network error")
            return "success"
        
        config = RetryConfig(max_attempts=3, base_delay=0.01)
        result = await retry_on_failure(test_function, config=config)
        
        assert result == "success"
        assert call_count == 2
    
    def test_create_retryable_error(self):
        """Test creating retryable errors"""
        from services.retry_service import create_retryable_error
        
        error = create_retryable_error("Retry this", retry_after=30)
        
        assert isinstance(error, RetryableError)
        assert str(error) == "Retry this"
        assert error.retry_after == 30
    
    def test_create_non_retryable_error(self):
        """Test creating non-retryable errors"""
        from services.retry_service import create_non_retryable_error
        
        error = create_non_retryable_error("Do not retry")
        
        assert isinstance(error, NonRetryableError)
        assert str(error) == "Do not retry"


class TestGlobalRetryServices:
    """Test global retry service instances"""
    
    @pytest.mark.asyncio
    async def test_network_retry_service(self):
        """Test global network retry service"""
        call_count = 0
        
        async def network_operation():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Network error")
            return "success"
        
        result = await network_retry.execute_with_retry(network_operation)
        assert result == "success"
        assert call_count == 2
    
    @pytest.mark.asyncio
    async def test_database_retry_service(self):
        """Test global database retry service"""
        call_count = 0
        
        async def database_operation():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise Exception("Database error")  # Will be classified as database error
            return "success"
        
        # Mock the classification to return database error
        with patch('services.retry_service.classify_error') as mock_classify:
            mock_classify.return_value.category = ErrorCategory.DATABASE_ERROR
            mock_classify.return_value.severity = ErrorSeverity.MEDIUM
            
            result = await database_retry.execute_with_retry(database_operation)
            assert result == "success"
            assert call_count == 2
    
    @pytest.mark.asyncio
    async def test_llm_retry_service(self):
        """Test global LLM retry service"""
        call_count = 0
        
        async def llm_operation():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise Exception("LLM error")
            return "success"
        
        # Mock the classification to return LLM error
        with patch('services.retry_service.classify_error') as mock_classify:
            mock_classify.return_value.category = ErrorCategory.LLM_ERROR
            mock_classify.return_value.severity = ErrorSeverity.MEDIUM
            
            result = await llm_retry.execute_with_retry(llm_operation)
            assert result == "success"
            assert call_count == 2


class TestRetryEdgeCases:
    """Test edge cases in retry functionality"""
    
    def setup_method(self):
        self.retry_service = RetryService(RetryConfig(max_attempts=3, base_delay=0.01))
    
    @pytest.mark.asyncio
    async def test_retry_with_none_result(self):
        """Test retry with function returning None"""
        async def return_none():
            return None
        
        result = await self.retry_service.execute_with_retry(return_none)
        assert result is None
    
    @pytest.mark.asyncio
    async def test_retry_with_exception_in_delay_calculation(self):
        """Test retry behavior when delay calculation fails"""
        config = RetryConfig(custom_delay_func=lambda attempt, error: 1/0)  # Will raise ZeroDivisionError
        service = RetryService(config)
        
        call_count = 0
        
        async def test_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ConnectionError("Network error")
            return "success"
        
        # Should still work with fallback delay calculation
        result = await service.execute_with_retry(test_function)
        assert result == "success"
    
    @pytest.mark.asyncio
    async def test_retry_with_very_large_delay(self):
        """Test retry with very large calculated delay"""
        config = RetryConfig(
            base_delay=1000.0,
            max_delay=0.01,  # Max delay smaller than base delay
            jitter=False
        )
        service = RetryService(config)
        
        delay = service.calculate_delay(1)
        assert delay == 0.01  # Should be capped at max_delay
    
    def test_retry_service_with_invalid_config(self):
        """Test retry service with invalid configuration"""
        # Negative max attempts should be handled gracefully
        config = RetryConfig(max_attempts=-1)
        service = RetryService(config)
        
        # Should not retry with negative max attempts
        error = ConnectionError("Network error")
        assert service.should_retry(error, 1) is False


@pytest.mark.asyncio
async def test_concurrent_retries():
    """Test concurrent retry operations"""
    config = RetryConfig(max_attempts=3, base_delay=0.01)
    service = RetryService(config)
    
    call_counts = [0, 0, 0]
    
    async def create_test_function(index):
        async def test_function():
            call_counts[index] += 1
            if call_counts[index] < 2:
                raise ConnectionError(f"Network error {index}")
            return f"success {index}"
        return test_function
    
    # Run multiple retry operations concurrently
    tasks = []
    for i in range(3):
        func = await create_test_function(i)
        task = asyncio.create_task(service.execute_with_retry(func))
        tasks.append(task)
    
    results = await asyncio.gather(*tasks)
    
    assert results == ["success 0", "success 1", "success 2"]
    assert all(count == 2 for count in call_counts)


def test_retry_service_memory_usage():
    """Test that retry service doesn't leak memory"""
    import gc
    import sys
    
    config = RetryConfig(max_attempts=2, base_delay=0.001)
    
    # Create many retry services and let them be garbage collected
    initial_objects = len(gc.get_objects())
    
    for _ in range(100):
        service = RetryService(config)
        # Use the service briefly
        service.should_retry(Exception("test"), 1)
    
    # Force garbage collection
    gc.collect()
    
    final_objects = len(gc.get_objects())
    
    # Should not have significantly more objects
    # Allow some tolerance for test framework overhead
    assert final_objects - initial_objects < 50