"""
Test server startup and basic functionality
"""
import pytest
from fastapi.testclient import TestClient
from main import app


def test_server_can_start():
    """Test that the FastAPI server can start successfully"""
    client = TestClient(app)
    
    # Test basic endpoints work
    response = client.get("/")
    assert response.status_code == 200
    
    response = client.get("/health")
    assert response.status_code == 200
    
    response = client.get("/api/v1/health")
    assert response.status_code == 200


def test_openapi_schema_generation():
    """Test that OpenAPI schema can be generated"""
    client = TestClient(app)
    
    response = client.get("/openapi.json")
    assert response.status_code == 200
    
    schema = response.json()
    assert "openapi" in schema
    assert "info" in schema
    assert schema["info"]["title"] == "RAG Interview Prep API"


def test_websocket_endpoint_available():
    """Test that WebSocket endpoint is available"""
    client = TestClient(app)
    
    # Test WebSocket status endpoint
    response = client.get("/ws/status")
    assert response.status_code == 200
    
    data = response.json()
    assert "active_connections" in data
    assert "active_sessions" in data


def test_all_api_endpoints_registered():
    """Test that all expected API endpoints are registered"""
    client = TestClient(app)
    
    response = client.get("/openapi.json")
    schema = response.json()
    paths = schema.get("paths", {})
    
    # Check core endpoints
    expected_paths = [
        "/",
        "/health",
        "/api/v1/health",
        "/ws/status",
        # Profile endpoints
        "/api/v1/profiles/assessment",
        "/api/v1/profiles/{profile_id}",
        # Document endpoints
        "/api/v1/documents/upload",
        "/api/v1/documents/process",
        "/api/v1/documents/{document_id}",
        "/api/v1/documents/profile/{profile_id}",
        "/api/v1/documents/search",
        # Question endpoints
        "/api/v1/questions/generate",
        "/api/v1/questions/generation/{request_id}",
        "/api/v1/questions/set/{question_set_id}",
        "/api/v1/questions/profile/{profile_id}",
        "/api/v1/questions/filter",
        "/api/v1/questions/regenerate/{question_set_id}",
    ]
    
    for path in expected_paths:
        assert path in paths, f"Expected path {path} not found in OpenAPI schema"


def test_cors_middleware_configured():
    """Test that CORS middleware is properly configured"""
    client = TestClient(app)
    
    # Test preflight request
    response = client.options("/api/v1/health", headers={
        "Origin": "http://localhost:3000",
        "Access-Control-Request-Method": "GET"
    })
    
    # Should not return 404 or 405
    assert response.status_code in [200, 204]


def test_error_handling_middleware_active():
    """Test that error handling middleware is active"""
    client = TestClient(app)
    
    # Test 404 handling
    response = client.get("/nonexistent-endpoint")
    assert response.status_code == 404
    
    data = response.json()
    # Should return JSON response (middleware processed it)
    assert isinstance(data, dict)
    assert "detail" in data


def test_request_logging_middleware_active():
    """Test that request logging middleware is active"""
    client = TestClient(app)
    
    # Make a request - should not raise any errors
    response = client.get("/health")
    assert response.status_code == 200
    
    # The middleware should process the request without issues
    assert response.headers.get("content-type") == "application/json"