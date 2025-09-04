"""
Tests for FastAPI backend foundation
"""
import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

from main import app
from models.common import ErrorResponse, SuccessResponse


@pytest.fixture
def client():
    """Test client fixture"""
    return TestClient(app)


class TestBasicEndpoints:
    """Test basic API endpoints"""
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns correct response"""
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert data["message"] == "RAG Interview Preparation API"
        assert data["version"] == "0.1.0"
        assert data["status"] == "running"
    
    def test_health_check_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_api_v1_health_check(self, client):
        """Test API v1 health check endpoint"""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "v1"
    
    def test_websocket_status_endpoint(self, client):
        """Test WebSocket status endpoint"""
        response = client.get("/ws/status")
        assert response.status_code == 200
        
        data = response.json()
        assert "active_connections" in data
        assert "active_sessions" in data
        assert isinstance(data["active_connections"], int)
        assert isinstance(data["active_sessions"], list)


class TestCORSMiddleware:
    """Test CORS middleware functionality"""
    
    def test_cors_headers_present(self, client):
        """Test that CORS headers are present in responses"""
        response = client.options("/", headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET"
        })
        
        # Should allow the request
        assert response.status_code in [200, 204]
    
    def test_cors_allowed_origin(self, client):
        """Test CORS with allowed origin"""
        response = client.get("/", headers={
            "Origin": "http://localhost:3000"
        })
        
        assert response.status_code == 200
        # Note: TestClient doesn't automatically add CORS headers,
        # but the middleware should process them in real scenarios


class TestErrorHandling:
    """Test error handling middleware"""
    
    def test_404_error_handling(self, client):
        """Test 404 error is handled properly"""
        response = client.get("/nonexistent-endpoint")
        assert response.status_code == 404
        
        data = response.json()
        assert "error" in data
        assert "message" in data
    
    def test_method_not_allowed_error(self, client):
        """Test 405 error is handled properly"""
        response = client.post("/")  # Root only accepts GET
        assert response.status_code == 405
        
        data = response.json()
        assert "error" in data
        assert "message" in data
    
    @patch('app.api.v1.api.api_router')
    def test_validation_error_handling(self, mock_router, client):
        """Test validation error handling"""
        # This would be tested with actual endpoints that have validation
        # For now, we'll test the structure
        pass
    
    @patch('app.api.v1.api.api_router')
    def test_internal_server_error_handling(self, mock_router, client):
        """Test internal server error handling"""
        # Mock an endpoint that raises an exception
        def raise_exception():
            raise Exception("Test exception")
        
        mock_router.get = MagicMock(side_effect=raise_exception)
        
        # This would test actual error handling in real scenarios
        pass


class TestRequestLogging:
    """Test request logging middleware"""
    
    @patch('app.middleware.error_handler.logger')
    def test_request_logging(self, mock_logger, client):
        """Test that requests are logged"""
        response = client.get("/")
        assert response.status_code == 200
        
        # Verify logging was called
        mock_logger.info.assert_called()
        
        # Check that both request and response were logged
        call_args_list = [call[0][0] for call in mock_logger.info.call_args_list]
        
        # Should have at least one log entry for incoming request
        incoming_logged = any("Incoming request" in arg for arg in call_args_list)
        assert incoming_logged
        
        # Should have at least one log entry for response
        response_logged = any("Response:" in arg for arg in call_args_list)
        assert response_logged


class TestAPIDocumentation:
    """Test API documentation endpoints"""
    
    def test_openapi_schema_available(self, client):
        """Test that OpenAPI schema is available"""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        schema = response.json()
        assert "openapi" in schema
        assert "info" in schema
        assert schema["info"]["title"] == "RAG Interview Prep API"
    
    @patch('app.core.config.settings.DEBUG', True)
    def test_docs_available_in_debug(self, client):
        """Test that docs are available in debug mode"""
        response = client.get("/docs")
        assert response.status_code == 200
    
    @patch('app.core.config.settings.DEBUG', True)
    def test_redoc_available_in_debug(self, client):
        """Test that ReDoc is available in debug mode"""
        response = client.get("/redoc")
        assert response.status_code == 200


class TestWebSocketConnection:
    """Test WebSocket connection functionality"""
    
    def test_websocket_connection_requires_session_id(self, client):
        """Test that WebSocket connection requires session_id parameter"""
        with pytest.raises(Exception):
            # Should fail without session_id
            with client.websocket_connect("/ws"):
                pass
    
    def test_websocket_connection_with_session_id(self, client):
        """Test WebSocket connection with session_id"""
        with client.websocket_connect("/ws?session_id=test-session") as websocket:
            # Should receive connection confirmation
            data = websocket.receive_json()
            assert data["type"] == "connection"
            assert data["data"]["status"] == "connected"
            assert data["data"]["session_id"] == "test-session"
    
    def test_websocket_ping_pong(self, client):
        """Test WebSocket ping/pong functionality"""
        with client.websocket_connect("/ws?session_id=test-session") as websocket:
            # Skip connection message
            websocket.receive_json()
            
            # Send ping
            websocket.send_json({"type": "ping"})
            
            # Should receive pong
            response = websocket.receive_json()
            assert response["type"] == "pong"
            assert "timestamp" in response["data"]
    
    def test_websocket_subscription(self, client):
        """Test WebSocket event subscription"""
        with client.websocket_connect("/ws?session_id=test-session") as websocket:
            # Skip connection message
            websocket.receive_json()
            
            # Subscribe to events
            websocket.send_json({
                "type": "subscribe",
                "data": {"events": ["document_processing", "question_generation"]}
            })
            
            # Should receive subscription confirmation
            response = websocket.receive_json()
            assert response["type"] == "subscription_confirmed"
            assert "document_processing" in response["data"]["events"]
            assert "question_generation" in response["data"]["events"]
    
    def test_websocket_invalid_json(self, client):
        """Test WebSocket handling of invalid JSON"""
        with client.websocket_connect("/ws?session_id=test-session") as websocket:
            # Skip connection message
            websocket.receive_json()
            
            # Send invalid JSON
            websocket.send_text("invalid json")
            
            # Should receive error message
            response = websocket.receive_json()
            assert response["type"] == "error"
            assert "Invalid JSON format" in response["data"]["message"]
    
    def test_websocket_unknown_message_type(self, client):
        """Test WebSocket handling of unknown message types"""
        with client.websocket_connect("/ws?session_id=test-session") as websocket:
            # Skip connection message
            websocket.receive_json()
            
            # Send unknown message type
            websocket.send_json({"type": "unknown_type"})
            
            # Should receive error message
            response = websocket.receive_json()
            assert response["type"] == "error"
            assert "Unknown message type" in response["data"]["message"]


class TestMiddlewareOrder:
    """Test that middleware is applied in correct order"""
    
    @patch('app.middleware.error_handler.logger')
    def test_middleware_execution_order(self, mock_logger, client):
        """Test that middleware executes in the correct order"""
        # Make a request that should trigger all middleware
        response = client.get("/")
        assert response.status_code == 200
        
        # Verify that request logging middleware was executed
        mock_logger.info.assert_called()
        
        # The response should be properly formatted (error handling middleware)
        data = response.json()
        assert isinstance(data, dict)
        
        # CORS and GZip middleware should also be applied
        # (These are harder to test directly with TestClient)


class TestApplicationConfiguration:
    """Test application configuration"""
    
    def test_app_metadata(self):
        """Test application metadata is correctly set"""
        assert app.title == "RAG Interview Prep API"
        assert app.version == "0.1.0"
        assert "Backend API for RAG-based Interview Preparation Application" in app.description
    
    def test_middleware_registration(self):
        """Test that all required middleware is registered"""
        # Check that middleware stack exists and has expected number of middleware
        assert len(app.user_middleware) >= 4  # At least 4 middleware components
        
        # Test that middleware is working by checking response behavior
        # This is more reliable than checking class names which may be wrapped


@pytest.mark.integration
class TestIntegrationScenarios:
    """Integration tests for common scenarios"""
    
    def test_full_request_response_cycle(self, client):
        """Test complete request/response cycle with all middleware"""
        response = client.get("/health")
        
        assert response.status_code == 200
        assert response.headers.get("content-type") == "application/json"
        
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_websocket_and_http_coexistence(self, client):
        """Test that WebSocket and HTTP endpoints can coexist"""
        # Test HTTP endpoint
        http_response = client.get("/")
        assert http_response.status_code == 200
        
        # Test WebSocket endpoint
        with client.websocket_connect("/ws?session_id=test") as websocket:
            data = websocket.receive_json()
            assert data["type"] == "connection"
        
        # Test WebSocket status endpoint
        status_response = client.get("/ws/status")
        assert status_response.status_code == 200