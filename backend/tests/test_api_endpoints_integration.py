"""
Integration tests for API endpoints
"""
import pytest
from fastapi.testclient import TestClient
from main import app


@pytest.fixture
def client():
    """Test client fixture"""
    return TestClient(app)


class TestAPIEndpointsIntegration:
    """Test API endpoints integration"""
    
    def test_profiles_endpoints_exist(self, client):
        """Test that profile endpoints are accessible"""
        # Test profiles list endpoint
        response = client.get("/api/v1/profiles/")
        assert response.status_code in [200, 422]  # 422 for missing dependencies
        
        # Test profile creation endpoint structure
        response = client.post("/api/v1/profiles/assessment", json={})
        assert response.status_code in [422, 500]  # Should fail validation or processing
    
    def test_documents_endpoints_exist(self, client):
        """Test that document endpoints are accessible"""
        # Test document upload endpoint structure
        response = client.post("/api/v1/documents/upload")
        assert response.status_code in [422, 400]  # Should fail validation
        
        # Test document processing endpoint
        response = client.post("/api/v1/documents/process", json={})
        assert response.status_code in [422, 500]  # Should fail validation or processing
    
    def test_questions_endpoints_exist(self, client):
        """Test that question endpoints are accessible"""
        # Test question generation endpoint
        response = client.post("/api/v1/questions/generate", json={})
        assert response.status_code in [422, 500]  # Should fail validation or processing
        
        # Test question filtering endpoint
        response = client.post("/api/v1/questions/filter", json={})
        assert response.status_code in [200, 422, 500]  # May succeed with empty filter or fail validation
    
    def test_websocket_endpoint_accessible(self, client):
        """Test that WebSocket endpoint is accessible"""
        # Test WebSocket connection with session_id
        with client.websocket_connect("/ws?session_id=test-integration") as websocket:
            # Should receive connection confirmation
            data = websocket.receive_json()
            assert data["type"] == "connection"
            assert data["data"]["status"] == "connected"
    
    def test_api_documentation_accessible(self, client):
        """Test that API documentation is accessible"""
        # Test OpenAPI schema
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        schema = response.json()
        assert "openapi" in schema
        assert "paths" in schema
        
        # Verify key endpoints are documented
        paths = schema["paths"]
        assert "/api/v1/profiles/assessment" in paths
        assert "/api/v1/documents/upload" in paths
        assert "/api/v1/questions/generate" in paths
    
    def test_error_handling_consistency(self, client):
        """Test that error handling is consistent across endpoints"""
        # Test 404 errors
        response = client.get("/api/v1/profiles/nonexistent-id")
        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert "message" in data
        
        # Test method not allowed
        response = client.patch("/")  # Root doesn't support PATCH
        assert response.status_code == 405
        data = response.json()
        assert "error" in data
        assert "message" in data