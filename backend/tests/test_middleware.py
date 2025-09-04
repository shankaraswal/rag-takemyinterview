"""
Tests for FastAPI middleware
"""
import pytest
import json
import logging
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.middleware.error_handler import ErrorHandlerMiddleware, RequestLoggingMiddleware
from models.common import ErrorResponse


@pytest.fixture
def test_app():
    """Create a test FastAPI app with middleware"""
    app = FastAPI()
    app.add_middleware(ErrorHandlerMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    
    @app.get("/test")
    async def test_endpoint():
        return {"message": "test"}
    
    @app.get("/test-http-error")
    async def test_http_error():
        raise HTTPException(status_code=400, detail="Test HTTP error")
    
    @app.get("/test-validation-error")
    async def test_validation_error():
        # Simulate a validation error
        raise ValidationError([{
            "loc": ("field", "subfield"),
            "msg": "field required",
            "type": "value_error.missing"
        }], model=dict)
    
    @app.get("/test-generic-error")
    async def test_generic_error():
        raise Exception("Test generic error")
    
    return app


@pytest.fixture
def client(test_app):
    """Test client with middleware"""
    return TestClient(test_app)


class TestErrorHandlerMiddleware:
    """Test error handling middleware"""
    
    def test_successful_request_passthrough(self, client):
        """Test that successful requests pass through unchanged"""
        response = client.get("/test")
        assert response.status_code == 200
        assert response.json() == {"message": "test"}
    
    def test_http_exception_handling(self, client):
        """Test HTTP exception handling"""
        response = client.get("/test-http-error")
        assert response.status_code == 400
        
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "HTTP 400"
        assert data["message"] == "Test HTTP error"
        assert data["details"]["status_code"] == 400
    
    @patch('app.middleware.error_handler.logger')
    def test_http_exception_logging(self, mock_logger, client):
        """Test that HTTP exceptions are logged"""
        response = client.get("/test-http-error")
        assert response.status_code == 400
        
        # Verify warning was logged
        mock_logger.warning.assert_called_once()
        log_message = mock_logger.warning.call_args[0][0]
        assert "HTTP Exception: 400" in log_message
        assert "/test-http-error" in log_message
    
    def test_validation_error_handling(self, client):
        """Test validation error handling"""
        response = client.get("/test-validation-error")
        assert response.status_code == 422
        
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "Validation Error"
        assert data["message"] == "Request validation failed"
        assert "validation_errors" in data
        assert len(data["validation_errors"]) == 1
        
        validation_error = data["validation_errors"][0]
        assert validation_error["field"] == "field.subfield"
        assert validation_error["message"] == "field required"
        assert validation_error["code"] == "value_error.missing"
    
    @patch('app.middleware.error_handler.logger')
    def test_validation_error_logging(self, mock_logger, client):
        """Test that validation errors are logged"""
        response = client.get("/test-validation-error")
        assert response.status_code == 422
        
        # Verify warning was logged
        mock_logger.warning.assert_called_once()
        log_message = mock_logger.warning.call_args[0][0]
        assert "Validation Error" in log_message
        assert "/test-validation-error" in log_message
    
    @patch('app.core.config.settings.DEBUG', True)
    def test_generic_error_handling_debug_mode(self, client):
        """Test generic error handling in debug mode"""
        response = client.get("/test-generic-error")
        assert response.status_code == 500
        
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "Internal Server Error"
        assert data["message"] == "Test generic error"
        assert "details" in data
        assert data["details"]["exception_type"] == "Exception"
        assert "traceback" in data["details"]
    
    @patch('app.core.config.settings.DEBUG', False)
    def test_generic_error_handling_production_mode(self, client):
        """Test generic error handling in production mode"""
        response = client.get("/test-generic-error")
        assert response.status_code == 500
        
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "Internal Server Error"
        assert data["message"] == "An internal server error occurred"
        assert data["details"] is None
    
    @patch('app.middleware.error_handler.logger')
    def test_generic_error_logging(self, mock_logger, client):
        """Test that generic errors are logged"""
        response = client.get("/test-generic-error")
        assert response.status_code == 500
        
        # Verify error was logged with traceback
        mock_logger.error.assert_called_once()
        log_call = mock_logger.error.call_args
        log_message = log_call[0][0]
        assert "Unhandled Exception" in log_message
        assert "Exception: Test generic error" in log_message
        assert "/test-generic-error" in log_message
        
        # Verify exc_info=True was passed for traceback
        assert log_call[1]["exc_info"] is True


class TestRequestLoggingMiddleware:
    """Test request logging middleware"""
    
    @patch('app.middleware.error_handler.logger')
    def test_request_logging(self, mock_logger, client):
        """Test that requests are logged"""
        response = client.get("/test")
        assert response.status_code == 200
        
        # Verify info logging was called
        mock_logger.info.assert_called()
        
        # Get all log calls
        log_calls = [call[0][0] for call in mock_logger.info.call_args_list]
        
        # Should have incoming request log
        incoming_logs = [log for log in log_calls if "Incoming request" in log]
        assert len(incoming_logs) >= 1
        
        incoming_log = incoming_logs[0]
        assert "GET /test" in incoming_log
        assert "Client:" in incoming_log
        
        # Should have response log
        response_logs = [log for log in log_calls if "Response:" in log]
        assert len(response_logs) >= 1
        
        response_log = response_logs[0]
        assert "Response: 200" in response_log
        assert "/test" in response_log
        assert "GET" in response_log
    
    @patch('app.middleware.error_handler.logger')
    def test_error_request_logging(self, mock_logger, client):
        """Test logging for error requests"""
        response = client.get("/test-http-error")
        assert response.status_code == 400
        
        # Should still log both incoming request and response
        log_calls = [call[0][0] for call in mock_logger.info.call_args_list]
        
        incoming_logs = [log for log in log_calls if "Incoming request" in log]
        assert len(incoming_logs) >= 1
        
        response_logs = [log for log in log_calls if "Response: 400" in log]
        assert len(response_logs) >= 1
    
    @patch('app.middleware.error_handler.logger')
    def test_different_http_methods_logging(self, test_app, mock_logger):
        """Test logging for different HTTP methods"""
        # Add POST endpoint for testing
        @test_app.post("/test-post")
        async def test_post():
            return {"method": "POST"}
        
        client = TestClient(test_app)
        
        # Test GET
        client.get("/test")
        # Test POST
        client.post("/test-post")
        
        log_calls = [call[0][0] for call in mock_logger.info.call_args_list]
        
        # Should have logs for both methods
        get_logs = [log for log in log_calls if "GET /test" in log]
        post_logs = [log for log in log_calls if "POST /test-post" in log]
        
        assert len(get_logs) >= 1
        assert len(post_logs) >= 1


class TestMiddlewareIntegration:
    """Test middleware working together"""
    
    @patch('app.middleware.error_handler.logger')
    def test_both_middlewares_on_success(self, mock_logger, client):
        """Test both middlewares work together on successful request"""
        response = client.get("/test")
        assert response.status_code == 200
        assert response.json() == {"message": "test"}
        
        # Should have request logging
        mock_logger.info.assert_called()
        
        # Response should be unmodified
        data = response.json()
        assert "success" not in data  # No error response wrapper
    
    @patch('app.middleware.error_handler.logger')
    def test_both_middlewares_on_error(self, mock_logger, client):
        """Test both middlewares work together on error"""
        response = client.get("/test-http-error")
        assert response.status_code == 400
        
        # Should have request logging (info)
        mock_logger.info.assert_called()
        
        # Should have error logging (warning)
        mock_logger.warning.assert_called()
        
        # Response should be error formatted
        data = response.json()
        assert data["success"] is False
        assert "error" in data
    
    def test_middleware_order_matters(self):
        """Test that middleware order affects behavior"""
        # Create app with different middleware order
        app1 = FastAPI()
        app1.add_middleware(ErrorHandlerMiddleware)
        app1.add_middleware(RequestLoggingMiddleware)
        
        app2 = FastAPI()
        app2.add_middleware(RequestLoggingMiddleware)
        app2.add_middleware(ErrorHandlerMiddleware)
        
        @app1.get("/test")
        @app2.get("/test")
        async def test_endpoint():
            return {"message": "test"}
        
        # Both should work, but middleware execution order is different
        client1 = TestClient(app1)
        client2 = TestClient(app2)
        
        response1 = client1.get("/test")
        response2 = client2.get("/test")
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        assert response1.json() == response2.json()


class TestMiddlewareEdgeCases:
    """Test edge cases and error scenarios"""
    
    def test_middleware_with_empty_request_body(self, client):
        """Test middleware handles empty request body"""
        response = client.get("/test")
        assert response.status_code == 200
    
    def test_middleware_with_large_request(self, test_app):
        """Test middleware handles large requests"""
        @test_app.post("/test-large")
        async def test_large(request: Request):
            body = await request.body()
            return {"size": len(body)}
        
        client = TestClient(test_app)
        large_data = "x" * 10000  # 10KB of data
        
        response = client.post("/test-large", content=large_data)
        assert response.status_code == 200
        assert response.json()["size"] == 10000
    
    @patch('app.middleware.error_handler.logger')
    def test_logging_with_special_characters(self, mock_logger, test_app):
        """Test logging handles special characters in URLs"""
        @test_app.get("/test-special/{item}")
        async def test_special(item: str):
            return {"item": item}
        
        client = TestClient(test_app)
        
        # Test with special characters
        response = client.get("/test-special/item%20with%20spaces")
        assert response.status_code == 200
        
        # Should still log properly
        mock_logger.info.assert_called()
    
    def test_middleware_preserves_response_headers(self, test_app):
        """Test that middleware preserves custom response headers"""
        from fastapi import Response
        
        @test_app.get("/test-headers")
        async def test_headers(response: Response):
            response.headers["X-Custom-Header"] = "test-value"
            return {"message": "test"}
        
        client = TestClient(test_app)
        response = client.get("/test-headers")
        
        assert response.status_code == 200
        assert response.headers["X-Custom-Header"] == "test-value"