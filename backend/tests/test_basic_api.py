"""
Basic tests for FastAPI backend foundation - without complex models
"""
import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI
from app.middleware.error_handler import ErrorHandlerMiddleware, RequestLoggingMiddleware
from app.websocket.manager import ConnectionManager


def create_test_app():
    """Create a minimal test app with middleware"""
    app = FastAPI(title="Test API")
    app.add_middleware(ErrorHandlerMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    
    @app.get("/")
    async def root():
        return {"message": "test", "status": "ok"}
    
    @app.get("/health")
    async def health():
        return {"status": "healthy"}
    
    @app.get("/error")
    async def error():
        raise Exception("Test error")
    
    return app


@pytest.fixture
def app():
    """Test app fixture"""
    return create_test_app()


@pytest.fixture
def client(app):
    """Test client fixture"""
    return TestClient(app)


class TestBasicEndpoints:
    """Test basic API endpoints"""
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns correct response"""
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert data["message"] == "test"
        assert data["status"] == "ok"
    
    def test_health_endpoint(self, client):
        """Test health endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"


class TestErrorHandling:
    """Test error handling middleware"""
    
    def test_404_error(self, client):
        """Test 404 error handling"""
        response = client.get("/nonexistent")
        assert response.status_code == 404
        
        data = response.json()
        # FastAPI returns {"detail": "Not Found"} for 404s by default
        # Our middleware only handles exceptions that are raised, not HTTP 404s
        assert "detail" in data or "error" in data
    
    def test_generic_error_handling(self, client):
        """Test generic error handling"""
        response = client.get("/error")
        assert response.status_code == 500
        
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "Internal Server Error"


class TestWebSocketManager:
    """Test WebSocket connection manager"""
    
    def test_connection_manager_creation(self):
        """Test that connection manager can be created"""
        manager = ConnectionManager()
        assert manager is not None
        assert manager.get_session_count() == 0
        assert manager.get_active_sessions() == []
    
    def test_connection_manager_session_tracking(self):
        """Test session tracking functionality"""
        manager = ConnectionManager()
        
        # Initially no sessions
        assert manager.get_session_count() == 0
        
        # Simulate adding a connection (without actual WebSocket)
        session_id = "test-session"
        manager.connection_metadata[session_id] = {"user_id": "test-user"}
        
        # Test user session tracking
        user_sessions = manager.get_user_sessions("test-user")
        assert session_id in user_sessions
        
        # Test cleanup
        manager.disconnect(session_id)
        assert session_id not in manager.connection_metadata


class TestMiddlewareIntegration:
    """Test middleware integration"""
    
    def test_middleware_order(self, client):
        """Test that middleware is applied correctly"""
        response = client.get("/")
        assert response.status_code == 200
        
        # Response should be JSON
        assert response.headers["content-type"] == "application/json"
        
        # Should have proper response structure
        data = response.json()
        assert isinstance(data, dict)
    
    def test_error_middleware_integration(self, client):
        """Test error handling with middleware"""
        response = client.get("/error")
        assert response.status_code == 500
        
        # Should have error response structure
        data = response.json()
        assert "success" in data
        assert "error" in data
        assert data["success"] is False


class TestWebSocketEndpoints:
    """Test WebSocket functionality"""
    
    def test_websocket_connection_with_session_id(self, client):
        """Test WebSocket connection with session_id"""
        # Create a test app with WebSocket endpoint
        from fastapi import WebSocket
        from app.websocket.endpoints import websocket_endpoint
        
        app = create_test_app()
        
        @app.websocket("/ws")
        async def websocket_route(websocket: WebSocket, session_id: str, user_id: str = None):
            await websocket_endpoint(websocket, session_id, user_id)
        
        client = TestClient(app)
        
        with client.websocket_connect("/ws?session_id=test-session") as websocket:
            # Should receive connection confirmation
            data = websocket.receive_json()
            assert data["type"] == "connection"
            assert data["data"]["status"] == "connected"
            assert data["data"]["session_id"] == "test-session"
    
    def test_websocket_ping_pong(self, client):
        """Test WebSocket ping/pong functionality"""
        from fastapi import WebSocket
        from app.websocket.endpoints import websocket_endpoint
        
        app = create_test_app()
        
        @app.websocket("/ws")
        async def websocket_route(websocket: WebSocket, session_id: str, user_id: str = None):
            await websocket_endpoint(websocket, session_id, user_id)
        
        client = TestClient(app)
        
        with client.websocket_connect("/ws?session_id=test-session") as websocket:
            # Skip connection message
            websocket.receive_json()
            
            # Send ping
            websocket.send_json({"type": "ping"})
            
            # Should receive pong
            response = websocket.receive_json()
            assert response["type"] == "pong"
            assert "timestamp" in response["data"]


@pytest.mark.asyncio
class TestAsyncFunctionality:
    """Test async functionality"""
    
    async def test_connection_manager_async_methods(self):
        """Test async methods of connection manager"""
        from unittest.mock import AsyncMock
        
        manager = ConnectionManager()
        mock_websocket = AsyncMock()
        
        # Test connect method
        await manager.connect(mock_websocket, "test-session", "test-user")
        
        # Verify connection was established
        assert "test-session" in manager.active_connections
        assert manager.connection_metadata["test-session"]["user_id"] == "test-user"
        
        # Test send message
        result = await manager.send_message("test-session", "test", {"data": "value"})
        assert result is True
        # send_text should be called twice: once for connection confirmation, once for our message
        assert mock_websocket.send_text.call_count == 2
        
        # Test disconnect
        manager.disconnect("test-session")
        assert "test-session" not in manager.active_connections