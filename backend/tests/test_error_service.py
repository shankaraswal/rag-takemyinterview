"""
Tests for error classification and handling service
"""
import pytest
from datetime import datetime
from unittest.mock import patch, MagicMock

from services.error_service import (
    ErrorClassifier,
    ErrorCategory,
    ErrorSeverity,
    ErrorContext,
    classify_error
)


class TestErrorClassifier:
    """Test error classification functionality"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.classifier = ErrorClassifier()
    
    def test_classify_validation_error(self):
        """Test classification of validation errors"""
        error = ValueError("Invalid input provided")
        classified = self.classifier.classify_error(error)
        
        assert classified.category == ErrorCategory.VALIDATION
        assert classified.severity == ErrorSeverity.LOW
        assert classified.code == "INVALID_VALUE"
        assert "not valid" in classified.user_message
    
    def test_classify_network_error(self):
        """Test classification of network errors"""
        error = ConnectionError("Failed to connect to server")
        classified = self.classifier.classify_error(error)
        
        assert classified.category == ErrorCategory.NETWORK_ERROR
        assert classified.severity == ErrorSeverity.MEDIUM
        assert classified.code == "CONNECTION_REFUSED"
        assert "connect to the service" in classified.user_message
    
    def test_classify_file_processing_error(self):
        """Test classification of file processing errors"""
        class UnsupportedFileType(Exception):
            pass
        
        error = UnsupportedFileType("File type not supported")
        classified = self.classifier.classify_error(error)
        
        assert classified.category == ErrorCategory.FILE_PROCESSING
        assert classified.severity == ErrorSeverity.LOW
        assert classified.code == "UNSUPPORTED_FILE_TYPE"
        assert "PDF, DOCX, or TXT" in classified.user_message
    
    def test_classify_rate_limit_error(self):
        """Test classification of rate limit errors"""
        class RateLimitError(Exception):
            def __init__(self, message, retry_after=None):
                super().__init__(message)
                self.retry_after = retry_after
        
        error = RateLimitError("Rate limit exceeded", retry_after=60)
        classified = self.classifier.classify_error(error)
        
        assert classified.category == ErrorCategory.RATE_LIMIT
        assert classified.severity == ErrorSeverity.MEDIUM
        assert classified.code == "RATE_LIMIT_EXCEEDED"
        assert classified.retry_after == 60
    
    def test_classify_memory_error(self):
        """Test classification of memory errors"""
        error = MemoryError("Out of memory")
        classified = self.classifier.classify_error(error)
        
        assert classified.category == ErrorCategory.SYSTEM_ERROR
        assert classified.severity == ErrorSeverity.CRITICAL
        assert classified.code == "OUT_OF_MEMORY"
    
    def test_classify_unknown_error(self):
        """Test classification of unknown errors"""
        class CustomError(Exception):
            pass
        
        error = CustomError("Unknown error type")
        classified = self.classifier.classify_error(error)
        
        assert classified.category == ErrorCategory.SYSTEM_ERROR
        assert classified.severity == ErrorSeverity.MEDIUM
        assert "unexpected error" in classified.user_message.lower()
    
    def test_message_based_classification(self):
        """Test classification based on error message patterns"""
        test_cases = [
            ("validation failed", ErrorCategory.VALIDATION),
            ("not found", ErrorCategory.NOT_FOUND),
            ("permission denied", ErrorCategory.AUTHORIZATION),
            ("timeout occurred", ErrorCategory.NETWORK_ERROR),
            ("connection refused", ErrorCategory.NETWORK_ERROR),
            ("out of memory", ErrorCategory.SYSTEM_ERROR),
        ]
        
        for message, expected_category in test_cases:
            error = Exception(message)
            classified = self.classifier.classify_error(error)
            assert classified.category == expected_category
    
    def test_recovery_suggestions(self):
        """Test that appropriate recovery suggestions are provided"""
        error = ValueError("File too large")
        classified = self.classifier.classify_error(error)
        
        assert classified.recovery_suggestions is not None
        assert len(classified.recovery_suggestions) > 0
        assert any("compress" in suggestion.lower() for suggestion in classified.recovery_suggestions)
    
    def test_context_inclusion(self):
        """Test that error context is properly included"""
        context = ErrorContext(
            user_id="test_user",
            session_id="test_session",
            endpoint="/api/test",
            method="POST"
        )
        
        error = ValueError("Test error")
        classified = self.classifier.classify_error(error, context)
        
        assert classified.context == context
        assert classified.context.user_id == "test_user"
    
    @patch.dict('os.environ', {'ENVIRONMENT': 'development'})
    def test_technical_details_in_development(self):
        """Test that technical details are included in development"""
        error = ValueError("Development error")
        classified = self.classifier.classify_error(error)
        
        assert classified.technical_details is not None
        assert "Traceback" in classified.technical_details
    
    @patch.dict('os.environ', {'ENVIRONMENT': 'production'})
    def test_no_technical_details_in_production(self):
        """Test that technical details are not included in production"""
        error = ValueError("Production error")
        classified = self.classifier.classify_error(error)
        
        assert classified.technical_details is None
    
    def test_retry_delay_calculation(self):
        """Test retry delay calculation for different error types"""
        # Rate limit error with custom retry_after
        class RateLimitError(Exception):
            def __init__(self, message, retry_after=None):
                super().__init__(message)
                self.retry_after = retry_after
        
        rate_limit_error = RateLimitError("Rate limited", retry_after=120)
        classified = self.classifier.classify_error(rate_limit_error)
        assert classified.retry_after == 120
        
        # Network error should have default retry delay
        network_error = ConnectionError("Network error")
        classified = self.classifier.classify_error(network_error)
        assert classified.retry_after == 30
        
        # Validation error should not have retry delay
        validation_error = ValueError("Validation error")
        classified = self.classifier.classify_error(validation_error)
        assert classified.retry_after is None
    
    def test_error_to_dict_conversion(self):
        """Test conversion of classified error to dictionary"""
        error = ValueError("Test error")
        context = ErrorContext(
            user_id="test_user",
            timestamp=datetime(2023, 1, 1, 12, 0, 0)
        )
        
        classified = self.classifier.classify_error(error, context)
        error_dict = classified.to_dict()
        
        assert error_dict['category'] == 'validation'
        assert error_dict['severity'] == 'low'
        assert error_dict['message'] == 'Test error'
        assert error_dict['context']['user_id'] == 'test_user'
        assert error_dict['context']['timestamp'] == '2023-01-01T12:00:00'


class TestErrorClassificationEdgeCases:
    """Test edge cases in error classification"""
    
    def setup_method(self):
        self.classifier = ErrorClassifier()
    
    def test_none_error(self):
        """Test handling of None as error"""
        try:
            raise TypeError("None error")
        except Exception as e:
            classified = self.classifier.classify_error(e)
            assert classified.category == ErrorCategory.VALIDATION
    
    def test_empty_message_error(self):
        """Test handling of error with empty message"""
        error = ValueError("")
        classified = self.classifier.classify_error(error)
        
        assert classified.category == ErrorCategory.VALIDATION
        assert classified.user_message is not None
        assert len(classified.user_message) > 0
    
    def test_unicode_error_message(self):
        """Test handling of unicode characters in error messages"""
        error = ValueError("Error with unicode: 测试错误 🚨")
        classified = self.classifier.classify_error(error)
        
        assert classified.message == "Error with unicode: 测试错误 🚨"
        assert classified.category == ErrorCategory.VALIDATION
    
    def test_very_long_error_message(self):
        """Test handling of very long error messages"""
        long_message = "Error: " + "x" * 10000
        error = ValueError(long_message)
        classified = self.classifier.classify_error(error)
        
        assert classified.message == long_message
        assert classified.user_message is not None
    
    def test_nested_exception_classification(self):
        """Test classification of nested exceptions"""
        try:
            try:
                raise ValueError("Inner error")
            except ValueError as inner:
                raise ConnectionError("Outer error") from inner
        except Exception as e:
            classified = self.classifier.classify_error(e)
            assert classified.category == ErrorCategory.NETWORK_ERROR


class TestConvenienceFunction:
    """Test the convenience classify_error function"""
    
    def test_classify_error_function(self):
        """Test the global classify_error function"""
        error = ValueError("Test error")
        context = ErrorContext(user_id="test_user")
        
        classified = classify_error(error, context)
        
        assert classified.category == ErrorCategory.VALIDATION
        assert classified.context.user_id == "test_user"
    
    def test_classify_error_without_context(self):
        """Test classify_error function without context"""
        error = ValueError("Test error")
        classified = classify_error(error)
        
        assert classified.category == ErrorCategory.VALIDATION
        assert classified.context is not None
        assert classified.context.timestamp is not None


class TestErrorCategoryMappings:
    """Test specific error category mappings"""
    
    def setup_method(self):
        self.classifier = ErrorClassifier()
    
    def test_authentication_errors(self):
        """Test authentication error classification"""
        class AuthenticationError(Exception):
            pass
        
        error = AuthenticationError("Authentication failed")
        classified = self.classifier.classify_error(error)
        
        assert classified.category == ErrorCategory.AUTHENTICATION
        assert "credentials" in classified.user_message
    
    def test_authorization_errors(self):
        """Test authorization error classification"""
        error = PermissionError("Access denied")
        classified = self.classifier.classify_error(error)
        
        assert classified.category == ErrorCategory.AUTHORIZATION
        assert "permission" in classified.user_message
    
    def test_database_errors(self):
        """Test database error classification"""
        class DatabaseError(Exception):
            pass
        
        error = DatabaseError("Database connection failed")
        classified = self.classifier.classify_error(error)
        
        assert classified.category == ErrorCategory.DATABASE_ERROR
        assert "database" in classified.user_message.lower()
    
    def test_llm_errors(self):
        """Test LLM error classification"""
        class LLMError(Exception):
            pass
        
        error = LLMError("Model unavailable")
        classified = self.classifier.classify_error(error)
        
        assert classified.category == ErrorCategory.LLM_ERROR
        assert "AI service" in classified.user_message


class TestRecoverySuggestions:
    """Test recovery suggestion generation"""
    
    def setup_method(self):
        self.classifier = ErrorClassifier()
    
    def test_file_processing_suggestions(self):
        """Test recovery suggestions for file processing errors"""
        class FileSizeError(Exception):
            pass
        
        error = FileSizeError("File too large")
        classified = self.classifier.classify_error(error)
        
        suggestions = classified.recovery_suggestions
        assert any("compress" in suggestion.lower() for suggestion in suggestions)
        assert any("smaller" in suggestion.lower() for suggestion in suggestions)
    
    def test_network_error_suggestions(self):
        """Test recovery suggestions for network errors"""
        error = ConnectionError("Network error")
        classified = self.classifier.classify_error(error)
        
        suggestions = classified.recovery_suggestions
        assert any("connection" in suggestion.lower() for suggestion in suggestions)
        assert any("try again" in suggestion.lower() for suggestion in suggestions)
    
    def test_validation_error_suggestions(self):
        """Test recovery suggestions for validation errors"""
        error = ValueError("Validation failed")
        classified = self.classifier.classify_error(error)
        
        suggestions = classified.recovery_suggestions
        assert any("required" in suggestion.lower() for suggestion in suggestions)
        assert any("check" in suggestion.lower() for suggestion in suggestions)
    
    def test_fallback_suggestions(self):
        """Test fallback suggestions for unknown error types"""
        class UnknownError(Exception):
            pass
        
        error = UnknownError("Unknown error")
        classified = self.classifier.classify_error(error)
        
        suggestions = classified.recovery_suggestions
        assert len(suggestions) > 0
        assert any("try again" in suggestion.lower() for suggestion in suggestions)


@pytest.fixture
def sample_errors():
    """Fixture providing sample errors for testing"""
    return [
        ValueError("Invalid input"),
        ConnectionError("Network failure"),
        FileNotFoundError("File not found"),
        MemoryError("Out of memory"),
        PermissionError("Access denied"),
    ]


def test_batch_error_classification(sample_errors):
    """Test classification of multiple errors"""
    classifier = ErrorClassifier()
    
    for error in sample_errors:
        classified = classifier.classify_error(error)
        
        # All errors should be classified
        assert classified.category is not None
        assert classified.severity is not None
        assert classified.code is not None
        assert classified.user_message is not None
        assert len(classified.recovery_suggestions) > 0


def test_error_classification_performance(sample_errors):
    """Test performance of error classification"""
    import time
    
    classifier = ErrorClassifier()
    start_time = time.time()
    
    # Classify errors multiple times
    for _ in range(100):
        for error in sample_errors:
            classifier.classify_error(error)
    
    end_time = time.time()
    total_time = end_time - start_time
    
    # Should be fast (less than 1 second for 500 classifications)
    assert total_time < 1.0


def test_thread_safety():
    """Test thread safety of error classification"""
    import threading
    import time
    
    classifier = ErrorClassifier()
    results = []
    errors = []
    
    def classify_errors():
        try:
            for i in range(10):
                error = ValueError(f"Error {i}")
                classified = classifier.classify_error(error)
                results.append(classified)
        except Exception as e:
            errors.append(e)
    
    # Run multiple threads
    threads = []
    for _ in range(5):
        thread = threading.Thread(target=classify_errors)
        threads.append(thread)
        thread.start()
    
    # Wait for all threads to complete
    for thread in threads:
        thread.join()
    
    # Should have no errors and correct number of results
    assert len(errors) == 0
    assert len(results) == 50  # 5 threads * 10 errors each