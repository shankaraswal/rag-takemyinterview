"""
Error classification and handling service
"""
import logging
import traceback
from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, asdict
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class ErrorCategory(Enum):
    """Error categories for classification"""
    VALIDATION = "validation"
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    NOT_FOUND = "not_found"
    RATE_LIMIT = "rate_limit"
    FILE_PROCESSING = "file_processing"
    DOCUMENT_PROCESSING = "document_processing"
    LLM_ERROR = "llm_error"
    DATABASE_ERROR = "database_error"
    NETWORK_ERROR = "network_error"
    SYSTEM_ERROR = "system_error"
    BUSINESS_LOGIC = "business_logic"
    EXTERNAL_SERVICE = "external_service"


class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ErrorContext:
    """Context information for errors"""
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    request_id: Optional[str] = None
    endpoint: Optional[str] = None
    method: Optional[str] = None
    user_agent: Optional[str] = None
    ip_address: Optional[str] = None
    timestamp: Optional[datetime] = None
    additional_data: Optional[Dict[str, Any]] = None


@dataclass
class ClassifiedError:
    """Classified error with metadata"""
    category: ErrorCategory
    severity: ErrorSeverity
    code: str
    message: str
    user_message: str
    technical_details: Optional[str] = None
    recovery_suggestions: List[str] = None
    retry_after: Optional[int] = None
    context: Optional[ErrorContext] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        result = asdict(self)
        result['category'] = self.category.value
        result['severity'] = self.severity.value
        if self.context and self.context.timestamp:
            result['context']['timestamp'] = self.context.timestamp.isoformat()
        return result


class ErrorClassifier:
    """Service for classifying and handling errors"""
    
    def __init__(self):
        self.error_mappings = self._initialize_error_mappings()
        self.user_messages = self._initialize_user_messages()
        self.recovery_suggestions = self._initialize_recovery_suggestions()
    
    def classify_error(
        self, 
        error: Exception, 
        context: Optional[ErrorContext] = None
    ) -> ClassifiedError:
        """Classify an error and return structured error information"""
        
        error_type = type(error).__name__
        error_message = str(error)
        
        # Get error classification
        category, severity, code = self._get_error_classification(error_type, error_message)
        
        # Get user-friendly message
        user_message = self._get_user_message(category, code, error_message)
        
        # Get recovery suggestions
        recovery_suggestions = self._get_recovery_suggestions(category, code)
        
        # Get retry delay if applicable
        retry_after = self._get_retry_delay(category, error)
        
        # Get technical details (only in development)
        technical_details = self._get_technical_details(error)
        
        return ClassifiedError(
            category=category,
            severity=severity,
            code=code,
            message=error_message,
            user_message=user_message,
            technical_details=technical_details,
            recovery_suggestions=recovery_suggestions,
            retry_after=retry_after,
            context=context or ErrorContext(timestamp=datetime.utcnow())
        )
    
    def _initialize_error_mappings(self) -> Dict[str, tuple]:
        """Initialize error type to category/severity/code mappings"""
        return {
            # Validation errors
            'ValidationError': (ErrorCategory.VALIDATION, ErrorSeverity.LOW, 'VALIDATION_FAILED'),
            'ValueError': (ErrorCategory.VALIDATION, ErrorSeverity.LOW, 'INVALID_VALUE'),
            'TypeError': (ErrorCategory.VALIDATION, ErrorSeverity.MEDIUM, 'TYPE_ERROR'),
            
            # Authentication/Authorization
            'AuthenticationError': (ErrorCategory.AUTHENTICATION, ErrorSeverity.MEDIUM, 'AUTH_FAILED'),
            'PermissionError': (ErrorCategory.AUTHORIZATION, ErrorSeverity.MEDIUM, 'PERMISSION_DENIED'),
            'Unauthorized': (ErrorCategory.AUTHENTICATION, ErrorSeverity.MEDIUM, 'UNAUTHORIZED'),
            'Forbidden': (ErrorCategory.AUTHORIZATION, ErrorSeverity.MEDIUM, 'FORBIDDEN'),
            
            # Not found
            'FileNotFoundError': (ErrorCategory.NOT_FOUND, ErrorSeverity.LOW, 'FILE_NOT_FOUND'),
            'NotFound': (ErrorCategory.NOT_FOUND, ErrorSeverity.LOW, 'RESOURCE_NOT_FOUND'),
            
            # File processing
            'UnsupportedFileType': (ErrorCategory.FILE_PROCESSING, ErrorSeverity.LOW, 'UNSUPPORTED_FILE_TYPE'),
            'FileSizeError': (ErrorCategory.FILE_PROCESSING, ErrorSeverity.LOW, 'FILE_TOO_LARGE'),
            'FileCorruptedError': (ErrorCategory.FILE_PROCESSING, ErrorSeverity.MEDIUM, 'FILE_CORRUPTED'),
            
            # Document processing
            'DocumentProcessingError': (ErrorCategory.DOCUMENT_PROCESSING, ErrorSeverity.MEDIUM, 'DOCUMENT_PROCESSING_FAILED'),
            'ExtractionError': (ErrorCategory.DOCUMENT_PROCESSING, ErrorSeverity.MEDIUM, 'TEXT_EXTRACTION_FAILED'),
            'ChunkingError': (ErrorCategory.DOCUMENT_PROCESSING, ErrorSeverity.MEDIUM, 'CHUNKING_FAILED'),
            
            # LLM errors
            'LLMError': (ErrorCategory.LLM_ERROR, ErrorSeverity.HIGH, 'LLM_ERROR'),
            'RateLimitError': (ErrorCategory.RATE_LIMIT, ErrorSeverity.MEDIUM, 'RATE_LIMIT_EXCEEDED'),
            'ContextLengthError': (ErrorCategory.LLM_ERROR, ErrorSeverity.MEDIUM, 'CONTEXT_TOO_LONG'),
            'ModelNotAvailable': (ErrorCategory.LLM_ERROR, ErrorSeverity.HIGH, 'MODEL_UNAVAILABLE'),
            
            # Database errors
            'DatabaseError': (ErrorCategory.DATABASE_ERROR, ErrorSeverity.HIGH, 'DATABASE_ERROR'),
            'IntegrityError': (ErrorCategory.DATABASE_ERROR, ErrorSeverity.MEDIUM, 'DATA_INTEGRITY_ERROR'),
            
            # Network errors
            'RequestException': (ErrorCategory.NETWORK_ERROR, ErrorSeverity.MEDIUM, 'NETWORK_ERROR'),
            'ConnectionError': (ErrorCategory.NETWORK_ERROR, ErrorSeverity.MEDIUM, 'NETWORK_ERROR'),
            'TimeoutError': (ErrorCategory.NETWORK_ERROR, ErrorSeverity.MEDIUM, 'REQUEST_TIMEOUT'),
            'ConnectionRefusedError': (ErrorCategory.NETWORK_ERROR, ErrorSeverity.HIGH, 'CONNECTION_REFUSED'),
            
            # System errors
            'MemoryError': (ErrorCategory.SYSTEM_ERROR, ErrorSeverity.CRITICAL, 'OUT_OF_MEMORY'),
            'DiskSpaceError': (ErrorCategory.SYSTEM_ERROR, ErrorSeverity.HIGH, 'DISK_SPACE_FULL'),
            'SystemError': (ErrorCategory.SYSTEM_ERROR, ErrorSeverity.HIGH, 'SYSTEM_ERROR'),
        }
    
    def _initialize_user_messages(self) -> Dict[str, str]:
        """Initialize user-friendly error messages"""
        return {
            'VALIDATION_FAILED': 'Please check your input and try again.',
            'INVALID_VALUE': 'The provided value is not valid.',
            'TYPE_ERROR': 'Invalid data format provided.',
            
            'AUTH_FAILED': 'Authentication failed. Please check your credentials.',
            'PERMISSION_DENIED': 'You do not have permission to perform this action.',
            'UNAUTHORIZED': 'Please log in to continue.',
            'FORBIDDEN': 'Access to this resource is forbidden.',
            
            'FILE_NOT_FOUND': 'The requested file could not be found.',
            'RESOURCE_NOT_FOUND': 'The requested resource was not found.',
            
            'UNSUPPORTED_FILE_TYPE': 'This file type is not supported. Please upload a PDF, DOCX, or TXT file.',
            'FILE_TOO_LARGE': 'The file is too large. Please upload a file smaller than 10MB.',
            'FILE_CORRUPTED': 'The file appears to be corrupted. Please try uploading a different file.',
            
            'DOCUMENT_PROCESSING_FAILED': 'Unable to process the document. Please try again or upload a different file.',
            'TEXT_EXTRACTION_FAILED': 'Could not extract text from the document. The file may be corrupted or password-protected.',
            'CHUNKING_FAILED': 'Error processing document content. Please try again.',
            
            'LLM_ERROR': 'AI service is temporarily unavailable. Please try again in a few moments.',
            'RATE_LIMIT_EXCEEDED': 'Too many requests. Please wait a moment before trying again.',
            'CONTEXT_TOO_LONG': 'The document is too long to process. Please try with a shorter document.',
            'MODEL_UNAVAILABLE': 'AI service is currently unavailable. Please try again later.',
            
            'DATABASE_ERROR': 'A database error occurred. Please try again.',
            'DB_CONNECTION_FAILED': 'Unable to connect to the database. Please try again later.',
            'DATA_INTEGRITY_ERROR': 'Data validation failed. Please check your input.',
            
            'NETWORK_ERROR': 'Network error occurred. Please check your connection and try again.',
            'REQUEST_TIMEOUT': 'The request timed out. Please try again.',
            'CONNECTION_REFUSED': 'Unable to connect to the service. Please try again later.',
            
            'OUT_OF_MEMORY': 'System is running low on memory. Please try with a smaller file.',
            'DISK_SPACE_FULL': 'Insufficient storage space. Please try again later.',
            'SYSTEM_ERROR': 'A system error occurred. Please try again later.',
        }
    
    def _initialize_recovery_suggestions(self) -> Dict[str, List[str]]:
        """Initialize recovery suggestions for each error code"""
        return {
            'VALIDATION_FAILED': [
                'Check that all required fields are filled',
                'Ensure data formats match the expected patterns',
                'Review any validation messages displayed'
            ],
            'UNSUPPORTED_FILE_TYPE': [
                'Convert your file to PDF, DOCX, or TXT format',
                'Check that the file extension matches the actual file type',
                'Try uploading a different file'
            ],
            'FILE_TOO_LARGE': [
                'Compress your file or split it into smaller parts',
                'Remove unnecessary images or formatting',
                'Try uploading a text-only version'
            ],
            'FILE_CORRUPTED': [
                'Try opening the file in its native application first',
                'Re-save or re-export the file',
                'Upload a different version of the document'
            ],
            'DOCUMENT_PROCESSING_FAILED': [
                'Ensure the document is not password-protected',
                'Try converting to a different format',
                'Check that the document contains readable text'
            ],
            'RATE_LIMIT_EXCEEDED': [
                'Wait a few minutes before trying again',
                'Reduce the frequency of your requests',
                'Try processing fewer items at once'
            ],
            'CONTEXT_TOO_LONG': [
                'Split your document into smaller sections',
                'Remove unnecessary content',
                'Focus on the most relevant parts of your document'
            ],
            'NETWORK_ERROR': [
                'Check your internet connection',
                'Try refreshing the page',
                'Wait a moment and try again'
            ],
            'OUT_OF_MEMORY': [
                'Try uploading a smaller file',
                'Close other browser tabs or applications',
                'Restart your browser and try again'
            ]
        }
    
    def _get_error_classification(self, error_type: str, error_message: str) -> tuple:
        """Get error category, severity, and code"""
        
        # Check direct mapping first
        if error_type in self.error_mappings:
            return self.error_mappings[error_type]
        
        # Check message-based patterns
        message_lower = error_message.lower()
        
        if 'validation' in message_lower or 'invalid' in message_lower:
            return ErrorCategory.VALIDATION, ErrorSeverity.LOW, 'VALIDATION_FAILED'
        elif 'not found' in message_lower:
            return ErrorCategory.NOT_FOUND, ErrorSeverity.LOW, 'RESOURCE_NOT_FOUND'
        elif 'permission' in message_lower or 'forbidden' in message_lower:
            return ErrorCategory.AUTHORIZATION, ErrorSeverity.MEDIUM, 'PERMISSION_DENIED'
        elif 'timeout' in message_lower:
            return ErrorCategory.NETWORK_ERROR, ErrorSeverity.MEDIUM, 'REQUEST_TIMEOUT'
        elif 'connection' in message_lower:
            return ErrorCategory.NETWORK_ERROR, ErrorSeverity.HIGH, 'CONNECTION_REFUSED'
        elif 'memory' in message_lower:
            return ErrorCategory.SYSTEM_ERROR, ErrorSeverity.CRITICAL, 'OUT_OF_MEMORY'
        
        # Default classification
        return ErrorCategory.SYSTEM_ERROR, ErrorSeverity.MEDIUM, 'UNKNOWN_ERROR'
    
    def _get_user_message(self, category: ErrorCategory, code: str, original_message: str) -> str:
        """Get user-friendly error message"""
        user_message = self.user_messages.get(code)
        if user_message:
            return user_message
        
        # Fallback messages by category
        category_messages = {
            ErrorCategory.VALIDATION: 'Please check your input and try again.',
            ErrorCategory.FILE_PROCESSING: 'There was an issue processing your file. Please try again.',
            ErrorCategory.DOCUMENT_PROCESSING: 'Unable to process the document. Please try again.',
            ErrorCategory.LLM_ERROR: 'AI service is temporarily unavailable. Please try again.',
            ErrorCategory.DATABASE_ERROR: 'A database error occurred. Please try again.',
            ErrorCategory.NETWORK_ERROR: 'Network error. Please check your connection.',
            ErrorCategory.SYSTEM_ERROR: 'A system error occurred. Please try again later.',
        }
        
        return category_messages.get(category, 'An unexpected error occurred. Please try again.')
    
    def _get_recovery_suggestions(self, category: ErrorCategory, code: str) -> List[str]:
        """Get recovery suggestions for the error"""
        suggestions = self.recovery_suggestions.get(code, [])
        
        if not suggestions:
            # Default suggestions by category
            category_suggestions = {
                ErrorCategory.VALIDATION: ['Check your input and try again'],
                ErrorCategory.FILE_PROCESSING: ['Try uploading a different file'],
                ErrorCategory.NETWORK_ERROR: ['Check your internet connection', 'Try again in a few moments'],
                ErrorCategory.SYSTEM_ERROR: ['Try again later', 'Contact support if the problem persists'],
            }
            suggestions = category_suggestions.get(category, ['Try again later'])
        
        return suggestions
    
    def _get_retry_delay(self, category: ErrorCategory, error: Exception) -> Optional[int]:
        """Get suggested retry delay in seconds"""
        if category == ErrorCategory.RATE_LIMIT:
            # Extract retry delay from rate limit errors
            if hasattr(error, 'retry_after'):
                return error.retry_after
            return 60  # Default 1 minute
        
        if category in [ErrorCategory.NETWORK_ERROR, ErrorCategory.EXTERNAL_SERVICE]:
            return 30  # 30 seconds for network issues
        
        if category == ErrorCategory.LLM_ERROR:
            return 120  # 2 minutes for LLM issues
        
        return None
    
    def _get_technical_details(self, error: Exception) -> Optional[str]:
        """Get technical error details (only in development)"""
        import os
        if os.getenv('ENVIRONMENT') == 'development':
            return traceback.format_exc()
        return None


# Global error classifier instance
error_classifier = ErrorClassifier()


def classify_error(error: Exception, context: Optional[ErrorContext] = None) -> ClassifiedError:
    """Convenience function to classify errors"""
    return error_classifier.classify_error(error, context)