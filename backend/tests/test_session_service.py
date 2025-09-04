"""
Tests for session service functionality
"""
import pytest
import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

from sqlalchemy.orm import Session
from services.session_service import SessionService, OfflineStorageService
from database.orm_models import SessionORM


@pytest.fixture
def mock_db_session():
    """Create a mock database session"""
    return Mock(spec=Session)


@pytest.fixture
def session_service(mock_db_session):
    """Create a SessionService instance with mock database"""
    return SessionService(mock_db_session)


@pytest.fixture
def temp_storage_path():
    """Create a temporary directory for offline storage testing"""
    with tempfile.TemporaryDirectory() as temp_dir:
        yield Path(temp_dir)


@pytest.fixture
def offline_service(temp_storage_path):
    """Create an OfflineStorageService instance with temporary storage"""
    return OfflineStorageService(temp_storage_path)


class TestSessionService:
    """Test cases for SessionService"""
    
    @pytest.mark.asyncio
    async def test_create_session(self, session_service, mock_db_session):
        """Test session creation"""
        # Mock database operations
        mock_session_orm = Mock(spec=SessionORM)
        mock_session_orm.id = "test-session-123"
        mock_session_orm.created_at = datetime.utcnow()
        mock_session_orm.updated_at = datetime.utcnow()
        mock_session_orm.expires_at = datetime.utcnow() + timedelta(hours=24)
        
        mock_db_session.add.return_value = None
        mock_db_session.commit.return_value = None
        
        # Test data
        session_data = {
            "profile_step": "personal_info",
            "form_data": {
                "first_name": "John",
                "last_name": "Doe"
            }
        }
        
        # Create session
        result = await session_service.create_session(session_data)
        
        # Verify result
        assert result["data"] == session_data
        assert "id" in result
        assert "expires_at" in result
        assert "created_at" in result
        
        # Verify database operations
        mock_db_session.add.assert_called_once()
        mock_db_session.commit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_session_success(self, session_service, mock_db_session):
        """Test successful session retrieval"""
        # Mock database query
        session_data = {"test": "data"}
        mock_session_orm = Mock(spec=SessionORM)
        mock_session_orm.id = "test-session-123"
        mock_session_orm.data = json.dumps(session_data)
        mock_session_orm.expires_at = datetime.utcnow() + timedelta(hours=1)
        mock_session_orm.created_at = datetime.utcnow()
        mock_session_orm.updated_at = datetime.utcnow()
        
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_session_orm
        mock_db_session.query.return_value = mock_query
        
        # Get session
        result = await session_service.get_session("test-session-123")
        
        # Verify result
        assert result is not None
        assert result["id"] == "test-session-123"
        assert result["data"] == session_data
        
        # Verify database query
        mock_db_session.query.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_get_session_not_found(self, session_service, mock_db_session):
        """Test session retrieval when session doesn't exist"""
        # Mock database query returning None
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = None
        mock_db_session.query.return_value = mock_query
        
        # Get session
        result = await session_service.get_session("nonexistent-session")
        
        # Verify result
        assert result is None
    
    @pytest.mark.asyncio
    async def test_get_session_expired(self, session_service, mock_db_session):
        """Test session retrieval when session is expired"""
        # Mock expired session
        mock_session_orm = Mock(spec=SessionORM)
        mock_session_orm.id = "expired-session"
        mock_session_orm.expires_at = datetime.utcnow() - timedelta(hours=1)  # Expired
        
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_session_orm
        mock_db_session.query.return_value = mock_query
        
        # Mock delete operations
        mock_db_session.delete.return_value = None
        mock_db_session.commit.return_value = None
        
        # Get session
        result = await session_service.get_session("expired-session")
        
        # Verify result
        assert result is None
        
        # Verify session was deleted
        mock_db_session.delete.assert_called_once_with(mock_session_orm)
        mock_db_session.commit.assert_called()
    
    @pytest.mark.asyncio
    async def test_update_session(self, session_service, mock_db_session):
        """Test session update"""
        # Mock existing session
        mock_session_orm = Mock(spec=SessionORM)
        mock_session_orm.id = "test-session-123"
        mock_session_orm.expires_at = datetime.utcnow() + timedelta(hours=1)
        
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_session_orm
        mock_db_session.query.return_value = mock_query
        mock_db_session.commit.return_value = None
        
        # Update data
        new_data = {"updated": "data"}
        
        # Update session
        result = await session_service.update_session("test-session-123", new_data)
        
        # Verify result
        assert result is not None
        assert result["data"] == new_data
        
        # Verify database operations
        assert mock_session_orm.data == json.dumps(new_data)
        mock_db_session.commit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_delete_session(self, session_service, mock_db_session):
        """Test session deletion"""
        # Mock existing session
        mock_session_orm = Mock(spec=SessionORM)
        mock_session_orm.id = "test-session-123"
        
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_session_orm
        mock_db_session.query.return_value = mock_query
        mock_db_session.delete.return_value = None
        mock_db_session.commit.return_value = None
        
        # Delete session
        result = await session_service.delete_session("test-session-123")
        
        # Verify result
        assert result is True
        
        # Verify database operations
        mock_db_session.delete.assert_called_once_with(mock_session_orm)
        mock_db_session.commit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_cleanup_expired_sessions(self, session_service, mock_db_session):
        """Test cleanup of expired sessions"""
        # Mock expired sessions
        expired_session1 = Mock(spec=SessionORM)
        expired_session2 = Mock(spec=SessionORM)
        expired_sessions = [expired_session1, expired_session2]
        
        mock_query = Mock()
        mock_query.filter.return_value.all.return_value = expired_sessions
        mock_db_session.query.return_value = mock_query
        mock_db_session.delete.return_value = None
        mock_db_session.commit.return_value = None
        
        # Cleanup expired sessions
        result = await session_service.cleanup_expired_sessions()
        
        # Verify result
        assert result == 2
        
        # Verify database operations
        assert mock_db_session.delete.call_count == 2
        mock_db_session.commit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_extend_session(self, session_service, mock_db_session):
        """Test session expiry extension"""
        # Mock existing session
        mock_session_orm = Mock(spec=SessionORM)
        mock_session_orm.id = "test-session-123"
        mock_session_orm.data = json.dumps({"test": "data"})
        
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_session_orm
        mock_db_session.query.return_value = mock_query
        mock_db_session.commit.return_value = None
        
        # Extend session
        result = await session_service.extend_session("test-session-123", 48)
        
        # Verify result
        assert result is not None
        assert result["id"] == "test-session-123"
        
        # Verify expiry was updated (should be 48 hours from now)
        expected_expiry = datetime.utcnow() + timedelta(hours=48)
        actual_expiry = mock_session_orm.expires_at
        
        # Allow for small time differences in test execution
        time_diff = abs((actual_expiry - expected_expiry).total_seconds())
        assert time_diff < 60  # Within 1 minute
        
        mock_db_session.commit.assert_called_once()


class TestOfflineStorageService:
    """Test cases for OfflineStorageService"""
    
    @pytest.mark.asyncio
    async def test_save_offline_data(self, offline_service, temp_storage_path):
        """Test saving data for offline use"""
        user_id = "test-user-123"
        data_type = "profile"
        test_data = {
            "name": "John Doe",
            "email": "john@example.com"
        }
        
        # Save offline data
        file_path = await offline_service.save_offline_data(user_id, data_type, test_data)
        
        # Verify file was created
        assert file_path is not None
        file_path_obj = Path(file_path)
        assert file_path_obj.exists()
        assert file_path_obj.parent.name == user_id
        assert data_type in file_path_obj.name
        
        # Verify file content
        with open(file_path_obj, 'r') as f:
            saved_data = json.load(f)
        
        assert saved_data["data"] == test_data
        assert saved_data["metadata"]["user_id"] == user_id
        assert saved_data["metadata"]["data_type"] == data_type
    
    @pytest.mark.asyncio
    async def test_load_offline_data(self, offline_service, temp_storage_path):
        """Test loading offline data"""
        user_id = "test-user-123"
        data_type = "profile"
        test_data = {"name": "John Doe"}
        
        # Save data first
        await offline_service.save_offline_data(user_id, data_type, test_data)
        
        # Load data
        loaded_data = await offline_service.load_offline_data(user_id, data_type)
        
        # Verify loaded data
        assert loaded_data == test_data
    
    @pytest.mark.asyncio
    async def test_load_offline_data_not_found(self, offline_service):
        """Test loading offline data when no data exists"""
        result = await offline_service.load_offline_data("nonexistent-user", "profile")
        assert result is None
    
    @pytest.mark.asyncio
    async def test_list_offline_data(self, offline_service, temp_storage_path):
        """Test listing offline data files"""
        user_id = "test-user-123"
        
        # Save multiple files
        await offline_service.save_offline_data(user_id, "profile", {"name": "John"})
        await offline_service.save_offline_data(user_id, "questions", {"q1": "What is Python?"})
        
        # List files
        files = await offline_service.list_offline_data(user_id)
        
        # Verify results
        assert len(files) == 2
        
        # Check file information
        file_types = [f["data_type"] for f in files]
        assert "profile" in file_types
        assert "questions" in file_types
        
        # Verify file metadata
        for file_info in files:
            assert "filename" in file_info
            assert "saved_at" in file_info
            assert "size" in file_info
            assert file_info["size"] > 0
    
    @pytest.mark.asyncio
    async def test_cleanup_old_offline_data(self, offline_service, temp_storage_path):
        """Test cleanup of old offline data files"""
        user_id = "test-user-123"
        
        # Create user directory and files
        user_dir = temp_storage_path / user_id
        user_dir.mkdir(exist_ok=True)
        
        # Create old file (simulate by setting modification time)
        old_file = user_dir / "old_profile_20240101_120000.json"
        old_file.write_text(json.dumps({"data": {"old": "data"}}))
        
        # Set file modification time to 31 days ago
        old_time = datetime.now().timestamp() - (31 * 24 * 60 * 60)
        old_file.touch(times=(old_time, old_time))
        
        # Create recent file
        await offline_service.save_offline_data(user_id, "profile", {"recent": "data"})
        
        # Cleanup old files (keep 30 days)
        cleaned_count = await offline_service.cleanup_old_offline_data(user_id, keep_days=30)
        
        # Verify cleanup
        assert cleaned_count == 1
        assert not old_file.exists()
        
        # Verify recent file still exists
        remaining_files = await offline_service.list_offline_data(user_id)
        assert len(remaining_files) == 1
        assert remaining_files[0]["data_type"] == "profile"


@pytest.mark.asyncio
async def test_session_service_integration():
    """Integration test for session service with real database operations"""
    # This would require a real database connection
    # For now, we'll test the service logic with mocks
    
    mock_db = Mock(spec=Session)
    service = SessionService(mock_db)
    
    # Test the complete workflow
    session_data = {"step": 1, "data": {"name": "Test"}}
    
    # Mock successful creation
    mock_db.add.return_value = None
    mock_db.commit.return_value = None
    
    result = await service.create_session(session_data)
    
    assert result["data"] == session_data
    assert "id" in result
    
    # Verify database interactions
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()