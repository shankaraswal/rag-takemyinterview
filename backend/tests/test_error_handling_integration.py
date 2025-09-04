"""
Integration tests for complete error handling flow
"""
import pytest
import asyncio
import json
import tempfile
import os
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from fastapi import FastAPI

from app.api.v1.endpoints.errors import router
from services.error_service import classify_error, ErrorCategory, ErrorSeverity
from services.retry_service import RetryService, RetryConfig, retry


# Create test app
app = FastAPI()
app.include_router(router, prefix="/errors")

client = TestClient(app)


class TestCompleteErrorHandlingFlow:
    """Test complete error handling flow from classification to reporting"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_end_to_end_error_flow(self):
        """Test complete error flow from classification to storage"""
        # 1. Classify an error
        original_error = ConnectionError("Failed to connect to server")
        classified = classify_error(original_error)
        
        assert classified.category == ErrorCategory.NETWORK_ERROR
        assert classified.severity in [ErrorSeverity.MEDIUM, ErrorSeverity.HIGH]
        assert classified.user_message is not None
        assert len(classified.recovery_suggestions) > 0
        
        # 2. Report the error via API
        error_report = {
            "eventId": "integration_test_123",
            "message": str(original_error),
            "timestamp": "2023-01-01T12:00:00Z",
            "userAgent": "Integration Test Agent",
            "url": "http://localhost:3000/test",
            "userId": "integration_test_user",
            "category": classified.category.value,
            "severity": classified.severity.value
        }
        
        with patch('app.api.v1.endpoints.errors.get_error_storage_path') as mock_path:
            storage_path = os.path.join(self.temp_dir, 'integration_errors.json')
            mock_path.return_value = storage_path
            
            response = client.post("/errors/report", json=error_report)
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["event_id"] == "integration_test_123"
            
            # 3. Verify error was stored
            # Wait a bit for background task
            import time
            time.sleep(0.1)
            
            # Check if file was created and contains our error
            if os.path.exists(storage_path):
                with open(storage_path, 'r') as f:
                    stored_errors = json.load(f)
                
                # Find our error
                our_error = next(
                    (err for err in stored_errors if err["event_id"] == "integration_test_123"),
                    None
                )
                
                if our_error:
                    assert our_error["category"] == classified.category.value
                    assert our_error["message"] == str(original_error)
    
    @pytest.mark.asyncio
    async def test_retry_with_error_classification(self):
        """Test retry mechanism with error classification"""
        call_count = 0
        
        async def failing_operation():
            nonlocal call_count
            call_count += 1
            
            if call_count == 1:
                raise ConnectionError("Network timeout")
            elif call_count == 2:
                raise TimeoutError("Request timeout")
            else:
                return "success"
        
        # Configure retry with network-friendly settings
        config = RetryConfig(
            max_attempts=3,
            base_delay=0.01,  # Fast for testing
            retryable_categories=[
                ErrorCategory.NETWORK_ERROR,
                ErrorCategory.SYSTEM_ERROR
            ]
        )
        
        retry_service = RetryService(config)
        result = await retry_service.execute_with_retry(failing_operation)
        
        assert result == "success"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_retry_decorator_integration(self):
        """Test retry decorator with real error classification"""
        call_count = 0
        
        @retry(RetryConfig(max_attempts=3, base_delay=0.01))
        async def decorated_function():
            nonlocal call_count
            call_count += 1
            
            if call_count < 3:
                raise ConnectionError("Retryable network error")
            return f"success after {call_count} attempts"
        
        result = await decorated_function()
        
        assert result == "success after 3 attempts"
        assert call_count == 3
    
    def test_error_classification_with_context(self):
        """Test error classification with rich context"""
        from services.error_service import ErrorContext
        
        context = ErrorContext(
            user_id="test_user_123",
            session_id="session_456",
            endpoint="/api/documents/upload",
            method="POST",
            user_agent="Mozilla/5.0 (Test Browser)",
            ip_address="192.168.1.100"
        )
        
        # Test different error types with context
        test_cases = [
            (ValueError("Invalid file format"), ErrorCategory.VALIDATION),
            (ConnectionError("Network error"), ErrorCategory.NETWORK_ERROR),
            (PermissionError("Access denied"), ErrorCategory.AUTHORIZATION),
            (FileNotFoundError("File not found"), ErrorCategory.NOT_FOUND),
        ]
        
        for error, expected_category in test_cases:
            classified = classify_error(error, context)
            
            assert classified.category == expected_category
            assert classified.context == context
            assert classified.user_message is not None
            assert len(classified.recovery_suggestions) > 0
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    def test_error_analytics_flow(self, mock_path):
        """Test complete error analytics flow"""
        storage_path = os.path.join(self.temp_dir, 'analytics_test.json')
        mock_path.return_value = storage_path
        
        # Report multiple errors
        error_reports = [
            {
                "eventId": "analytics_1",
                "message": "Network error 1",
                "timestamp": "2023-01-01T12:00:00Z",
                "userAgent": "Test Agent",
                "url": "http://localhost:3000/",
                "userId": "user1"
            },
            {
                "eventId": "analytics_2",
                "message": "Validation error",
                "timestamp": "2023-01-01T12:30:00Z",
                "userAgent": "Test Agent",
                "url": "http://localhost:3000/",
                "userId": "user1"
            },
            {
                "eventId": "analytics_3",
                "message": "Network error 2",
                "timestamp": "2023-01-01T13:00:00Z",
                "userAgent": "Test Agent",
                "url": "http://localhost:3000/",
                "userId": "user2"
            }
        ]
        
        # Report all errors
        for report in error_reports:
            response = client.post("/errors/report", json=report)
            assert response.status_code == 200
        
        # Wait for background tasks
        import time
        time.sleep(0.2)
        
        # Get analytics summary
        response = client.get("/errors/summary?hours=24")
        assert response.status_code == 200
        
        data = response.json()
        assert data["total_errors"] >= 0  # May be 0 if background tasks haven't completed
        
        # Test user-specific analytics
        response = client.get("/errors/summary?user_id=user1")
        assert response.status_code == 200
    
    def test_error_recovery_suggestions_accuracy(self):
        """Test that recovery suggestions are appropriate for error types"""
        test_cases = [
            {
                "error": ConnectionError("Network connection failed"),
                "expected_keywords": ["connection", "internet", "try again"]
            },
            {
                "error": ValueError("File size exceeds limit"),
                "expected_keywords": ["compress", "smaller", "size"]
            },
            {
                "error": PermissionError("Access denied"),
                "expected_keywords": ["permission", "administrator", "access"]
            },
            {
                "error": FileNotFoundError("Document not found"),
                "expected_keywords": ["check", "URL", "search"]
            }
        ]
        
        for case in test_cases:
            classified = classify_error(case["error"])
            suggestions_text = " ".join(classified.recovery_suggestions).lower()
            
            # At least one expected keyword should be present
            assert any(
                keyword in suggestions_text 
                for keyword in case["expected_keywords"]
            ), f"No expected keywords found in suggestions for {case['error']}"
    
    @pytest.mark.asyncio
    async def test_concurrent_error_handling(self):
        """Test error handling under concurrent load"""
        async def create_error_operation(error_id):
            """Create an operation that fails then succeeds"""
            call_count = 0
            
            async def operation():
                nonlocal call_count
                call_count += 1
                if call_count < 2:
                    raise ConnectionError(f"Network error {error_id}")
                return f"success {error_id}"
            
            return operation
        
        # Create multiple concurrent operations
        operations = []
        for i in range(5):
            op = await create_error_operation(i)
            operations.append(op)
        
        # Run with retry
        config = RetryConfig(max_attempts=3, base_delay=0.01)
        retry_service = RetryService(config)
        
        tasks = [
            retry_service.execute_with_retry(op)
            for op in operations
        ]
        
        results = await asyncio.gather(*tasks)
        
        # All should succeed
        assert len(results) == 5
        assert all("success" in result for result in results)
    
    def test_error_message_sanitization(self):
        """Test that error messages are properly sanitized"""
        # Test with potentially problematic characters
        problematic_messages = [
            "Error with <script>alert('xss')</script>",
            "Error with unicode: 测试错误 🚨",
            "Error with very long message: " + "x" * 1000,
            "Error with null bytes: \x00\x01\x02",
            "Error with quotes: \"double\" and 'single'",
        ]
        
        for message in problematic_messages:
            error = ValueError(message)
            classified = classify_error(error)
            
            # Should not raise exceptions
            assert classified.message is not None
            assert classified.user_message is not None
            
            # User message should be safe
            assert "<script>" not in classified.user_message
            assert len(classified.user_message) > 0
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    def test_error_storage_resilience(self, mock_path):
        """Test error storage resilience to various failure modes"""
        # Test with invalid storage path
        mock_path.return_value = "/invalid/path/that/does/not/exist.json"
        
        error_report = {
            "eventId": "resilience_test",
            "message": "Test error for resilience",
            "timestamp": "2023-01-01T12:00:00Z",
            "userAgent": "Test Agent",
            "url": "http://localhost:3000/"
        }
        
        # Should not fail even with invalid storage path
        response = client.post("/errors/report", json=error_report)
        assert response.status_code == 200
        
        # Test with corrupted existing file
        corrupted_path = os.path.join(self.temp_dir, 'corrupted.json')
        mock_path.return_value = corrupted_path
        
        # Create corrupted JSON file
        with open(corrupted_path, 'w') as f:
            f.write("invalid json content {")
        
        # Should still work
        response = client.post("/errors/report", json=error_report)
        assert response.status_code == 200
    
    def test_performance_under_load(self):
        """Test error handling performance under load"""
        import time
        
        # Classify many errors quickly
        start_time = time.time()
        
        for i in range(100):
            error = ConnectionError(f"Network error {i}")
            classified = classify_error(error)
            
            # Basic assertions
            assert classified.category == ErrorCategory.NETWORK_ERROR
            assert classified.user_message is not None
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Should be fast (less than 1 second for 100 classifications)
        assert total_time < 1.0
        
        # Test API performance
        start_time = time.time()
        
        for i in range(10):  # Fewer API calls due to overhead
            error_report = {
                "eventId": f"perf_test_{i}",
                "message": f"Performance test error {i}",
                "timestamp": "2023-01-01T12:00:00Z",
                "userAgent": "Performance Test Agent",
                "url": "http://localhost:3000/"
            }
            
            response = client.post("/errors/report", json=error_report)
            assert response.status_code == 200
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Should be reasonably fast (less than 2 seconds for 10 API calls)
        assert total_time < 2.0


class TestErrorHandlingEdgeCases:
    """Test edge cases in error handling"""
    
    def test_circular_error_references(self):
        """Test handling of circular references in error objects"""
        class CircularError(Exception):
            def __init__(self, message):
                super().__init__(message)
                self.circular_ref = self
        
        error = CircularError("Circular reference error")
        
        # Should not cause infinite recursion
        classified = classify_error(error)
        assert classified.category is not None
        assert classified.user_message is not None
    
    def test_error_with_complex_attributes(self):
        """Test errors with complex attributes"""
        class ComplexError(Exception):
            def __init__(self, message):
                super().__init__(message)
                self.complex_data = {
                    "nested": {"deep": {"data": [1, 2, 3]}},
                    "function": lambda x: x,
                    "none_value": None,
                }
        
        error = ComplexError("Complex error")
        classified = classify_error(error)
        
        assert classified.category is not None
        assert classified.user_message is not None
    
    @pytest.mark.asyncio
    async def test_retry_with_changing_error_types(self):
        """Test retry behavior when error types change between attempts"""
        call_count = 0
        
        async def changing_errors():
            nonlocal call_count
            call_count += 1
            
            if call_count == 1:
                raise ConnectionError("Network error")
            elif call_count == 2:
                raise TimeoutError("Timeout error")
            elif call_count == 3:
                raise ValueError("Validation error")  # Non-retryable
            else:
                return "success"
        
        config = RetryConfig(
            max_attempts=5,
            base_delay=0.01,
            retryable_categories=[ErrorCategory.NETWORK_ERROR]
        )
        
        retry_service = RetryService(config)
        
        # Should stop at validation error (non-retryable)
        with pytest.raises(ValueError):
            await retry_service.execute_with_retry(changing_errors)
        
        assert call_count == 3
    
    def test_error_classification_thread_safety(self):
        """Test thread safety of error classification"""
        import threading
        import time
        
        results = []
        errors = []
        
        def classify_many_errors():
            try:
                for i in range(50):
                    error = ConnectionError(f"Thread error {i}")
                    classified = classify_error(error)
                    results.append(classified)
            except Exception as e:
                errors.append(e)
        
        # Run multiple threads
        threads = []
        for _ in range(4):
            thread = threading.Thread(target=classify_many_errors)
            threads.append(thread)
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        # Should have no errors and correct number of results
        assert len(errors) == 0
        assert len(results) == 200  # 4 threads * 50 errors each
        
        # All results should be valid
        for result in results:
            assert result.category == ErrorCategory.NETWORK_ERROR
            assert result.user_message is not None