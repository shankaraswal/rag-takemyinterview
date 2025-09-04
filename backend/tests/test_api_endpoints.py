"""
Tests for API endpoints
"""
import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

from main import app


@pytest.fixture
def client():
    """Test client fixture"""
    return TestClient(app)


class TestProfileEndpoints:
    """Test profile management endpoints"""
    
    def test_save_assessment_endpoint_exists(self, client):
        """Test that the save assessment endpoint exists"""
        # Test with invalid data to check endpoint exists
        response = client.post("/api/v1/profiles/assessment", json={})
        # Should return 422 for validation error, not 404
        assert response.status_code == 422
    
    def test_get_profile_endpoint_exists(self, client):
        """Test that the get profile endpoint exists"""
        response = client.get("/api/v1/profiles/test-id")
        # Should return 404 for not found, not 404 for missing endpoint
        assert response.status_code == 404
        data = response.json()
        assert "Profile with ID test-id not found" in data["detail"]
    
    def test_update_profile_endpoint_exists(self, client):
        """Test that the update profile endpoint exists"""
        response = client.put("/api/v1/profiles/test-id", json={})
        # Should return 404 for not found (our mock implementation)
        assert response.status_code == 404
    
    def test_delete_profile_endpoint_exists(self, client):
        """Test that the delete profile endpoint exists"""
        response = client.delete("/api/v1/profiles/test-id")
        # Should return 404 for not found (our mock implementation)
        assert response.status_code == 404


class TestDocumentEndpoints:
    """Test document management endpoints"""
    
    def test_upload_document_endpoint_exists(self, client):
        """Test that the upload document endpoint exists"""
        # Test with no file to check endpoint exists
        response = client.post("/api/v1/documents/upload")
        # Should return 422 for missing file, not 404
        assert response.status_code == 422
    
    def test_process_document_endpoint_exists(self, client):
        """Test that the process document endpoint exists"""
        response = client.post("/api/v1/documents/process", json={})
        # Should return 422 for validation error, not 404
        assert response.status_code == 422
    
    def test_get_document_endpoint_exists(self, client):
        """Test that the get document endpoint exists"""
        response = client.get("/api/v1/documents/test-id")
        # Should return 404 for not found (our mock implementation)
        assert response.status_code == 404
    
    def test_get_profile_documents_endpoint_exists(self, client):
        """Test that the get profile documents endpoint exists"""
        response = client.get("/api/v1/documents/profile/test-id")
        # Should return 200 with empty list (our mock implementation)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"] == []
    
    def test_search_documents_endpoint_exists(self, client):
        """Test that the search documents endpoint exists"""
        response = client.post("/api/v1/documents/search", json={})
        # Should return 422 for validation error, not 404
        assert response.status_code == 422
    
    def test_delete_document_endpoint_exists(self, client):
        """Test that the delete document endpoint exists"""
        response = client.delete("/api/v1/documents/test-id")
        # Should return 404 for not found (our mock implementation)
        assert response.status_code == 404


class TestQuestionEndpoints:
    """Test question generation and management endpoints"""
    
    def test_generate_questions_endpoint_exists(self, client):
        """Test that the generate questions endpoint exists"""
        response = client.post("/api/v1/questions/generate", json={})
        # Should return 422 for validation error, not 404
        assert response.status_code == 422
    
    def test_get_generation_status_endpoint_exists(self, client):
        """Test that the generation status endpoint exists"""
        response = client.get("/api/v1/questions/generation/test-id")
        # Should return 404 for not found (our mock implementation)
        assert response.status_code == 404
    
    def test_get_question_set_endpoint_exists(self, client):
        """Test that the get question set endpoint exists"""
        response = client.get("/api/v1/questions/set/test-id")
        # Should return 404 for not found (our mock implementation)
        assert response.status_code == 404
    
    def test_get_profile_question_sets_endpoint_exists(self, client):
        """Test that the get profile question sets endpoint exists"""
        response = client.get("/api/v1/questions/profile/test-id")
        # Should return 200 with empty list (our mock implementation)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"] == []
    
    def test_filter_questions_endpoint_exists(self, client):
        """Test that the filter questions endpoint exists"""
        response = client.post("/api/v1/questions/filter", json={})
        # Should return 200 with empty results (all fields are optional)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"] == []
    
    def test_regenerate_questions_endpoint_exists(self, client):
        """Test that the regenerate questions endpoint exists"""
        response = client.post("/api/v1/questions/regenerate/test-id")
        # Should return 200 with success message (our mock implementation)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
    
    def test_delete_question_set_endpoint_exists(self, client):
        """Test that the delete question set endpoint exists"""
        response = client.delete("/api/v1/questions/set/test-id")
        # Should return 404 for not found (our mock implementation)
        assert response.status_code == 404


class TestAPIDocumentation:
    """Test API documentation includes new endpoints"""
    
    def test_openapi_includes_new_endpoints(self, client):
        """Test that OpenAPI schema includes all new endpoints"""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        schema = response.json()
        paths = schema.get("paths", {})
        
        # Check that profile endpoints are included
        assert "/api/v1/profiles/assessment" in paths
        assert "/api/v1/profiles/{profile_id}" in paths
        
        # Check that document endpoints are included
        assert "/api/v1/documents/upload" in paths
        assert "/api/v1/documents/process" in paths
        assert "/api/v1/documents/{document_id}" in paths
        
        # Check that question endpoints are included
        assert "/api/v1/questions/generate" in paths
        assert "/api/v1/questions/set/{question_set_id}" in paths
    
    def test_api_tags_are_present(self, client):
        """Test that API tags are properly set"""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        
        schema = response.json()
        
        # Check that tags are defined
        tags = [tag["name"] for tag in schema.get("tags", [])]
        expected_tags = ["profiles", "documents", "questions"]
        
        for expected_tag in expected_tags:
            # Tags might be auto-generated, so check if they exist in paths
            found_in_paths = False
            for path_info in schema.get("paths", {}).values():
                for method_info in path_info.values():
                    if expected_tag in method_info.get("tags", []):
                        found_in_paths = True
                        break
                if found_in_paths:
                    break
            assert found_in_paths, f"Tag '{expected_tag}' not found in any endpoint"


class TestEndpointIntegration:
    """Test endpoint integration scenarios"""
    
    def test_all_endpoints_return_json(self, client):
        """Test that all endpoints return JSON responses"""
        endpoints_to_test = [
            ("GET", "/api/v1/profiles/test-id"),
            ("GET", "/api/v1/documents/test-id"),
            ("GET", "/api/v1/questions/set/test-id"),
            ("GET", "/api/v1/documents/profile/test-id"),
            ("GET", "/api/v1/questions/profile/test-id"),
        ]
        
        for method, endpoint in endpoints_to_test:
            if method == "GET":
                response = client.get(endpoint)
            
            # All should return JSON
            assert response.headers.get("content-type") == "application/json"
            
            # All should be parseable as JSON
            data = response.json()
            assert isinstance(data, dict)
    
    def test_error_responses_are_consistent(self, client):
        """Test that error responses follow consistent format"""
        # Test 404 responses
        not_found_endpoints = [
            "/api/v1/profiles/nonexistent",
            "/api/v1/documents/nonexistent",
            "/api/v1/questions/set/nonexistent",
        ]
        
        for endpoint in not_found_endpoints:
            response = client.get(endpoint)
            assert response.status_code == 404
            
            data = response.json()
            assert "detail" in data
            assert "not found" in data["detail"].lower()
    
    def test_validation_errors_are_consistent(self, client):
        """Test that validation errors follow consistent format"""
        # Test validation error responses
        validation_endpoints = [
            ("POST", "/api/v1/profiles/assessment", {}),
            ("POST", "/api/v1/documents/process", {}),
            ("POST", "/api/v1/questions/generate", {}),
        ]
        
        for method, endpoint, data in validation_endpoints:
            response = client.post(endpoint, json=data)
            assert response.status_code == 422
            
            response_data = response.json()
            assert "detail" in response_data
            # FastAPI validation errors have a specific structure
            assert isinstance(response_data["detail"], list)


class TestCORSAndMiddleware:
    """Test that CORS and middleware work with new endpoints"""
    
    def test_cors_headers_on_new_endpoints(self, client):
        """Test CORS headers are present on new endpoints"""
        response = client.options("/api/v1/profiles/assessment", headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST"
        })
        
        # Should allow the request
        assert response.status_code in [200, 204]
    
    def test_error_handling_on_new_endpoints(self, client):
        """Test error handling middleware works on new endpoints"""
        # This should trigger our error handling middleware
        response = client.get("/api/v1/profiles/test-error-handling")
        
        # Should return 404 with proper error format
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data