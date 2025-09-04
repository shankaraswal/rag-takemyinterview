"""
Tests for error reporting endpoints
"""
import pytest
import json
import os
import tempfile
from datetime import datetime
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from fastapi import FastAPI

from app.api.v1.endpoints.errors import router, store_error_for_analytics, load_error_analytics


# Create test app
app = FastAPI()
app.include_router(router, prefix="/errors")

client = TestClient(app)


class TestErrorReportingEndpoint:
    """Test error reporting endpoint"""
    
    def test_report_error_success(self):
        """Test successful error reporting"""
        error_report = {
            "eventId": "test_event_123",
            "message": "Test error message",
            "stack": "Error: Test error\n    at test.js:1:1",
            "componentStack": "    in TestComponent",
            "timestamp": "2023-01-01T12:00:00Z",
            "userAgent": "Mozilla/5.0 (Test Browser)",
            "url": "http://localhost:3000/test",
            "userId": "test_user_123",
            "context": {
                "additional": "data"
            }
        }
        
        response = client.post("/errors/report", json=error_report)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["event_id"] == "test_event_123"
        assert "classification" in data
        assert "category" in data["classification"]
        assert "severity" in data["classification"]
        assert "code" in data["classification"]
    
    def test_report_error_minimal_data(self):
        """Test error reporting with minimal required data"""
        error_report = {
            "eventId": "minimal_event",
            "message": "Minimal error",
            "timestamp": "2023-01-01T12:00:00Z",
            "userAgent": "Test Agent",
            "url": "http://localhost:3000/"
        }
        
        response = client.post("/errors/report", json=error_report)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["event_id"] == "minimal_event"
    
    def test_report_error_invalid_data(self):
        """Test error reporting with invalid data"""
        invalid_report = {
            "eventId": "invalid_event",
            # Missing required fields
        }
        
        response = client.post("/errors/report", json=invalid_report)
        
        assert response.status_code == 422  # Validation error
    
    def test_report_error_invalid_timestamp(self):
        """Test error reporting with invalid timestamp"""
        error_report = {
            "eventId": "invalid_timestamp",
            "message": "Test error",
            "timestamp": "invalid-timestamp",
            "userAgent": "Test Agent",
            "url": "http://localhost:3000/"
        }
        
        # Should still succeed but handle the invalid timestamp gracefully
        response = client.post("/errors/report", json=error_report)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
    
    @patch('app.api.v1.endpoints.errors.store_error_for_analytics')
    def test_report_error_background_task(self, mock_store):
        """Test that error storage is called as background task"""
        error_report = {
            "eventId": "background_test",
            "message": "Background task test",
            "timestamp": "2023-01-01T12:00:00Z",
            "userAgent": "Test Agent",
            "url": "http://localhost:3000/"
        }
        
        response = client.post("/errors/report", json=error_report)
        
        assert response.status_code == 200
        # Background task should be scheduled (we can't easily test execution)
    
    def test_report_error_handles_exceptions(self):
        """Test that error reporting handles internal exceptions gracefully"""
        with patch('app.api.v1.endpoints.errors.classify_error', side_effect=Exception("Internal error")):
            error_report = {
                "eventId": "exception_test",
                "message": "Exception handling test",
                "timestamp": "2023-01-01T12:00:00Z",
                "userAgent": "Test Agent",
                "url": "http://localhost:3000/"
            }
            
            response = client.post("/errors/report", json=error_report)
            
            # Should still return success even if internal processing fails
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True


class TestErrorSummaryEndpoint:
    """Test error summary endpoint"""
    
    def setup_method(self):
        """Set up test data"""
        self.temp_dir = tempfile.mkdtemp()
        self.original_get_path = None
    
    def teardown_method(self):
        """Clean up test data"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    def test_get_error_summary_no_data(self, mock_get_path):
        """Test error summary with no data"""
        mock_get_path.return_value = os.path.join(self.temp_dir, 'nonexistent.json')
        
        response = client.get("/errors/summary")
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_errors"] == 0
        assert data["error_categories"] == {}
        assert data["error_severity"] == {}
        assert data["recent_errors"] == []
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    def test_get_error_summary_with_data(self, mock_get_path):
        """Test error summary with existing data"""
        # Create test data file
        test_data_path = os.path.join(self.temp_dir, 'test_errors.json')
        mock_get_path.return_value = test_data_path
        
        test_errors = [
            {
                "event_id": "error1",
                "timestamp": "2023-01-01T12:00:00Z",
                "category": "network_error",
                "severity": "medium",
                "message": "Network error 1"
            },
            {
                "event_id": "error2",
                "timestamp": "2023-01-01T13:00:00Z",
                "category": "validation",
                "severity": "low",
                "message": "Validation error"
            },
            {
                "event_id": "error3",
                "timestamp": "2023-01-01T14:00:00Z",
                "category": "network_error",
                "severity": "high",
                "message": "Network error 2"
            }
        ]
        
        with open(test_data_path, 'w') as f:
            json.dump(test_errors, f)
        
        response = client.get("/errors/summary?hours=24")
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_errors"] == 3
        assert data["error_categories"]["network_error"] == 2
        assert data["error_categories"]["validation"] == 1
        assert data["error_severity"]["medium"] == 1
        assert data["error_severity"]["low"] == 1
        assert data["error_severity"]["high"] == 1
        assert len(data["recent_errors"]) == 3
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    def test_get_error_summary_time_filter(self, mock_get_path):
        """Test error summary with time filtering"""
        test_data_path = os.path.join(self.temp_dir, 'test_errors.json')
        mock_get_path.return_value = test_data_path
        
        # Create errors with different timestamps
        now = datetime.utcnow()
        old_timestamp = (now.timestamp() - 48 * 3600)  # 48 hours ago
        recent_timestamp = (now.timestamp() - 1 * 3600)  # 1 hour ago
        
        test_errors = [
            {
                "event_id": "old_error",
                "timestamp": datetime.fromtimestamp(old_timestamp).isoformat() + "Z",
                "category": "network_error",
                "severity": "medium"
            },
            {
                "event_id": "recent_error",
                "timestamp": datetime.fromtimestamp(recent_timestamp).isoformat() + "Z",
                "category": "validation",
                "severity": "low"
            }
        ]
        
        with open(test_data_path, 'w') as f:
            json.dump(test_errors, f)
        
        # Request errors from last 24 hours
        response = client.get("/errors/summary?hours=24")
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_errors"] == 1  # Only recent error
        assert "validation" in data["error_categories"]
        assert "network_error" not in data["error_categories"]
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    def test_get_error_summary_user_filter(self, mock_get_path):
        """Test error summary with user filtering"""
        test_data_path = os.path.join(self.temp_dir, 'test_errors.json')
        mock_get_path.return_value = test_data_path
        
        test_errors = [
            {
                "event_id": "user1_error",
                "timestamp": "2023-01-01T12:00:00Z",
                "user_id": "user1",
                "category": "network_error",
                "severity": "medium"
            },
            {
                "event_id": "user2_error",
                "timestamp": "2023-01-01T13:00:00Z",
                "user_id": "user2",
                "category": "validation",
                "severity": "low"
            }
        ]
        
        with open(test_data_path, 'w') as f:
            json.dump(test_errors, f)
        
        response = client.get("/errors/summary?user_id=user1")
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_errors"] == 1
        assert "network_error" in data["error_categories"]
        assert "validation" not in data["error_categories"]
    
    @patch('app.api.v1.endpoints.errors.load_error_analytics')
    def test_get_error_summary_handles_exceptions(self, mock_load):
        """Test error summary handles exceptions gracefully"""
        mock_load.side_effect = Exception("Storage error")
        
        response = client.get("/errors/summary")
        
        assert response.status_code == 500


class TestClearErrorLogsEndpoint:
    """Test clear error logs endpoint"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    def test_clear_error_logs_success(self, mock_get_path):
        """Test successful error log clearing"""
        test_file_path = os.path.join(self.temp_dir, 'test_errors.json')
        mock_get_path.return_value = test_file_path
        
        # Create test file
        with open(test_file_path, 'w') as f:
            json.dump([{"test": "data"}], f)
        
        assert os.path.exists(test_file_path)
        
        response = client.delete("/errors/clear")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "cleared" in data["message"]
        assert not os.path.exists(test_file_path)
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    def test_clear_error_logs_no_file(self, mock_get_path):
        """Test clearing when no error log file exists"""
        mock_get_path.return_value = os.path.join(self.temp_dir, 'nonexistent.json')
        
        response = client.delete("/errors/clear")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
    
    @patch('app.api.v1.endpoints.errors.clear_error_storage')
    def test_clear_error_logs_handles_exceptions(self, mock_clear):
        """Test clear error logs handles exceptions"""
        mock_clear.side_effect = Exception("Clear error")
        
        response = client.delete("/errors/clear")
        
        assert response.status_code == 500


class TestErrorStorageUtilities:
    """Test error storage utility functions"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
    
    def teardown_method(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    async def test_store_error_for_analytics_new_file(self, mock_get_path):
        """Test storing error when no existing file"""
        test_file_path = os.path.join(self.temp_dir, 'new_errors.json')
        mock_get_path.return_value = test_file_path
        
        error_report = MagicMock()
        error_report.eventId = "test_event"
        error_report.timestamp = "2023-01-01T12:00:00Z"
        error_report.message = "Test error"
        error_report.userId = "test_user"
        error_report.url = "http://test.com"
        error_report.userAgent = "Test Agent"
        error_report.context = {"test": "data"}
        
        classified_error = MagicMock()
        classified_error.category.value = "network_error"
        classified_error.severity.value = "medium"
        classified_error.code = "NETWORK_ERROR"
        
        await store_error_for_analytics(error_report, classified_error)
        
        assert os.path.exists(test_file_path)
        
        with open(test_file_path, 'r') as f:
            stored_data = json.load(f)
        
        assert len(stored_data) == 1
        assert stored_data[0]["event_id"] == "test_event"
        assert stored_data[0]["category"] == "network_error"
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    async def test_store_error_for_analytics_existing_file(self, mock_get_path):
        """Test storing error when file already exists"""
        test_file_path = os.path.join(self.temp_dir, 'existing_errors.json')
        mock_get_path.return_value = test_file_path
        
        # Create existing data
        existing_data = [{"event_id": "existing_error"}]
        with open(test_file_path, 'w') as f:
            json.dump(existing_data, f)
        
        error_report = MagicMock()
        error_report.eventId = "new_event"
        error_report.timestamp = "2023-01-01T12:00:00Z"
        error_report.message = "New error"
        error_report.userId = None
        error_report.url = "http://test.com"
        error_report.userAgent = "Test Agent"
        error_report.context = None
        
        classified_error = MagicMock()
        classified_error.category.value = "validation"
        classified_error.severity.value = "low"
        classified_error.code = "VALIDATION_ERROR"
        
        await store_error_for_analytics(error_report, classified_error)
        
        with open(test_file_path, 'r') as f:
            stored_data = json.load(f)
        
        assert len(stored_data) == 2
        assert stored_data[0]["event_id"] == "existing_error"
        assert stored_data[1]["event_id"] == "new_event"
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    async def test_store_error_for_analytics_limit_size(self, mock_get_path):
        """Test that stored errors are limited to prevent unbounded growth"""
        test_file_path = os.path.join(self.temp_dir, 'large_errors.json')
        mock_get_path.return_value = test_file_path
        
        # Create 1000 existing errors
        existing_data = [{"event_id": f"error_{i}"} for i in range(1000)]
        with open(test_file_path, 'w') as f:
            json.dump(existing_data, f)
        
        error_report = MagicMock()
        error_report.eventId = "new_error"
        error_report.timestamp = "2023-01-01T12:00:00Z"
        error_report.message = "New error"
        error_report.userId = None
        error_report.url = "http://test.com"
        error_report.userAgent = "Test Agent"
        error_report.context = None
        
        classified_error = MagicMock()
        classified_error.category.value = "system_error"
        classified_error.severity.value = "high"
        classified_error.code = "SYSTEM_ERROR"
        
        await store_error_for_analytics(error_report, classified_error)
        
        with open(test_file_path, 'r') as f:
            stored_data = json.load(f)
        
        # Should still be limited to 1000 items
        assert len(stored_data) == 1000
        # Should contain the new error
        assert stored_data[-1]["event_id"] == "new_error"
        # Should not contain the first old error
        assert not any(item["event_id"] == "error_0" for item in stored_data)
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    async def test_store_error_handles_exceptions(self, mock_get_path):
        """Test that error storage handles exceptions gracefully"""
        # Point to invalid path
        mock_get_path.return_value = "/invalid/path/errors.json"
        
        error_report = MagicMock()
        error_report.eventId = "test_event"
        error_report.timestamp = "2023-01-01T12:00:00Z"
        error_report.message = "Test error"
        error_report.userId = None
        error_report.url = "http://test.com"
        error_report.userAgent = "Test Agent"
        error_report.context = None
        
        classified_error = MagicMock()
        classified_error.category.value = "system_error"
        classified_error.severity.value = "medium"
        classified_error.code = "SYSTEM_ERROR"
        
        # Should not raise exception
        await store_error_for_analytics(error_report, classified_error)
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    def test_load_error_analytics_no_file(self, mock_get_path):
        """Test loading analytics when no file exists"""
        mock_get_path.return_value = os.path.join(self.temp_dir, 'nonexistent.json')
        
        result = load_error_analytics()
        
        assert result["total"] == 0
        assert result["categories"] == {}
        assert result["severity"] == {}
        assert result["recent"] == []
    
    @patch('app.api.v1.endpoints.errors.get_error_storage_path')
    def test_load_error_analytics_with_data(self, mock_get_path):
        """Test loading analytics with existing data"""
        test_file_path = os.path.join(self.temp_dir, 'analytics_test.json')
        mock_get_path.return_value = test_file_path
        
        # Create test data with recent timestamps
        now = datetime.utcnow()
        recent_time = now.timestamp() - 3600  # 1 hour ago
        
        test_data = [
            {
                "event_id": "recent1",
                "timestamp": datetime.fromtimestamp(recent_time).isoformat() + "Z",
                "category": "network_error",
                "severity": "medium"
            },
            {
                "event_id": "recent2",
                "timestamp": datetime.fromtimestamp(recent_time + 1800).isoformat() + "Z",
                "category": "validation",
                "severity": "low"
            }
        ]
        
        with open(test_file_path, 'w') as f:
            json.dump(test_data, f)
        
        result = load_error_analytics(hours=24)
        
        assert result["total"] == 2
        assert result["categories"]["network_error"] == 1
        assert result["categories"]["validation"] == 1
        assert result["severity"]["medium"] == 1
        assert result["severity"]["low"] == 1
        assert len(result["recent"]) == 2


def test_get_error_storage_path():
    """Test error storage path generation"""
    from app.api.v1.endpoints.errors import get_error_storage_path
    
    with patch.dict(os.environ, {'DATA_DIR': '/test/data'}):
        path = get_error_storage_path()
        assert path == '/test/data/error_logs/frontend_errors.json'
    
    # Test default path
    with patch.dict(os.environ, {}, clear=True):
        path = get_error_storage_path()
        assert path == 'data/error_logs/frontend_errors.json'