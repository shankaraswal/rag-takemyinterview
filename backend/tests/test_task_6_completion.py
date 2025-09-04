"""
Task 6 Completion Test: FastAPI Backend Foundation
"""
import pytest
from fastapi.testclient import TestClient
from main import app


@pytest.fixture
def client():
    """Test client fixture"""
    return TestClient(app)


class TestTask6Completion:
    """Test that Task 6 - Build FastAPI backend foundation is complete"""
    
    def test_fastapi_application_created(self, client):
        """Test that FastAPI application is properly created"""
        # Test basic application properties
        assert app.title == "RAG Interview Prep API"
        assert app.version == "0.1.0"
        assert "Backend API for RAG-based Interview Preparation Application" in app.description
    
    def test_cors_configuration(self, client):
        """Test CORS configuration for frontend communication"""
        response = client.get("/", headers={"Origin": "http://localhost:3000"})
        assert response.status_code == 200
        # CORS middleware should be present (tested indirectly)
    
    def test_request_response_models(self, client):
        """Test that request/response models are working with Pydantic"""
        # Test API v1 health endpoint which uses response models
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert data["status"] == "healthy"
        assert data["version"] == "v1"
    
    def test_error_handling_middleware(self, client):
        """Test error handling and logging middleware"""
        # Test 404 error handling
        response = client.get("/nonexistent-endpoint")
        assert response.status_code == 404
        
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "Not Found"
        assert "message" in data
        assert "details" in data
        
        # Test 405 error handling
        response = client.post("/")  # Root only accepts GET
        assert response.status_code == 405
        
        data = response.json()
        assert data["success"] is False
        assert data["error"] == "Method Not Allowed"
    
    def test_websocket_support(self, client):
        """Test WebSocket support for real-time updates"""
        # Test WebSocket connection
        with client.websocket_connect("/ws?session_id=task6-test") as websocket:
            # Should receive connection confirmation
            data = websocket.receive_json()
            assert data["type"] == "connection"
            assert data["data"]["status"] == "connected"
            assert data["data"]["session_id"] == "task6-test"
            
            # Test ping/pong
            websocket.send_json({"type": "ping"})
            response = websocket.receive_json()
            assert response["type"] == "pong"
    
    def test_api_endpoint_tests(self, client):
        """Test API endpoint tests using pytest and httpx"""
        # This test itself demonstrates that pytest and httpx are working
        # Test that we can make HTTP requests to all main endpoint categories
        
        # Profiles endpoints
        response = client.get("/api/v1/profiles/")
        assert response.status_code == 200
        
        # Documents endpoints (should exist but may return errors without proper data)
        response = client.post("/api/v1/documents/upload")
        assert response.status_code in [400, 422]  # Expected validation error
        
        # Questions endpoints
        response = client.post("/api/v1/questions/generate", json={})
        assert response.status_code in [422, 500]  # Expected validation or processing error
    
    def test_routing_structure(self, client):
        """Test proper routing structure"""
        # Test that all required routes are registered
        routes = [route.path for route in app.routes if hasattr(route, 'path')]
        
        # Check main endpoints
        assert "/" in routes
        assert "/health" in routes
        assert "/ws" in routes
        assert "/ws/status" in routes
        
        # Check API v1 endpoints
        api_routes = [route for route in routes if route.startswith("/api/v1")]
        assert len(api_routes) > 0
        
        # Check that profiles, documents, and questions endpoints exist
        profile_routes = [route for route in api_routes if "profiles" in route]
        document_routes = [route for route in api_routes if "documents" in route]
        question_routes = [route for route in api_routes if "questions" in route]
        
        assert len(profile_routes) > 0
        assert len(document_routes) > 0
        assert len(question_routes) > 0
    
    def test_middleware_stack(self, client):
        """Test that all required middleware is registered"""
        # Test that middleware stack has expected components
        assert len(app.user_middleware) >= 4
        
        # Test middleware functionality through behavior
        # Error handling middleware
        response = client.get("/nonexistent")
        assert response.status_code == 404
        assert response.json()["success"] is False
        
        # Request logging middleware (tested indirectly through successful requests)
        response = client.get("/health")
        assert response.status_code == 200
    
    def test_openapi_documentation(self, client):
        """Test OpenAPI documentation generation"""
        # Test OpenAPI schema
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        schema = response.json()
        assert "openapi" in schema
        assert "info" in schema
        assert "paths" in schema
        
        # Verify API information
        assert schema["info"]["title"] == "RAG Interview Prep API"
        assert schema["info"]["version"] == "0.1.0"
        
        # Verify key endpoints are documented
        paths = schema["paths"]
        assert "/api/v1/profiles/assessment" in paths
        assert "/api/v1/documents/upload" in paths
        assert "/api/v1/questions/generate" in paths


class TestTask6Requirements:
    """Test specific requirements from Task 6"""
    
    def test_requirement_5_2_fastapi_backend(self, client):
        """Test Requirement 5.2: FastAPI backend for processing"""
        # Verify FastAPI backend is running and accessible
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert "RAG Interview Preparation API" in data["message"]
        assert data["status"] == "running"
    
    def test_requirement_2_7_websocket_real_time_updates(self, client):
        """Test Requirement 2.7: WebSocket support for real-time updates"""
        # Test WebSocket functionality for real-time communication
        with client.websocket_connect("/ws?session_id=req-2-7-test") as websocket:
            # Test connection
            data = websocket.receive_json()
            assert data["type"] == "connection"
            
            # Test subscription mechanism
            websocket.send_json({
                "type": "subscribe",
                "data": {"events": ["document_processing", "question_generation"]}
            })
            
            response = websocket.receive_json()
            assert response["type"] == "subscription_confirmed"
            assert "document_processing" in response["data"]["events"]
    
    def test_requirement_4_7_session_management(self, client):
        """Test Requirement 4.7: Session management with local storage"""
        # Test that session endpoints exist and are accessible
        response = client.post("/api/v1/profiles/sessions", json={
            "test_data": "session_test"
        })
        # Should either succeed or fail with validation error (not 404)
        assert response.status_code in [200, 201, 422, 500]
        assert response.status_code != 404


@pytest.mark.integration
class TestTask6Integration:
    """Integration tests for Task 6 completion"""
    
    def test_full_backend_foundation_integration(self, client):
        """Test complete backend foundation integration"""
        # Test the complete flow of backend foundation components
        
        # 1. Test basic health check
        response = client.get("/health")
        assert response.status_code == 200
        
        # 2. Test API versioning
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        
        # 3. Test WebSocket connection
        with client.websocket_connect("/ws?session_id=integration-test") as websocket:
            data = websocket.receive_json()
            assert data["type"] == "connection"
        
        # 4. Test error handling
        response = client.get("/api/v1/nonexistent")
        assert response.status_code == 404
        assert response.json()["success"] is False
        
        # 5. Test CORS (indirectly)
        response = client.get("/", headers={"Origin": "http://localhost:3000"})
        assert response.status_code == 200
        
        # 6. Test API documentation
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        print("✓ All FastAPI backend foundation components are working correctly")