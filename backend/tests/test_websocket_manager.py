"""
Tests for WebSocket connection manager
"""
import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from app.websocket.manager import ConnectionManager, connection_manager
from models.common import WebSocketMessage


@pytest.fixture
def manager():
    """Create a fresh ConnectionManager instance for testing"""
    return ConnectionManager()


@pytest.fixture
def mock_websocket():
    """Create a mock WebSocket connection"""
    websocket = AsyncMock()
    websocket.send_text = AsyncMock()
    websocket.receive_text = AsyncMock()
    return websocket


class TestConnectionManager:
    """Test ConnectionManager functionality"""
    
    @pytest.mark.asyncio
    async def test_connect_new_session(self, manager, mock_websocket):
        """Test connecting a new WebSocket session"""
        session_id = "test-session-1"
        user_id = "user-123"
        
        await manager.connect(mock_websocket, session_id, user_id)
        
        # Verify connection is stored
        assert session_id in manager.active_connections
        assert manager.active_connections[session_id] == mock_websocket
        
        # Verify metadata is stored
        assert session_id in manager.connection_metadata
        metadata = manager.connection_metadata[session_id]
        assert metadata["user_id"] == user_id
        assert "connected_at" in metadata
        assert "last_activity" in metadata
        
        # Verify WebSocket was accepted and confirmation sent
        mock_websocket.accept.assert_called_once()
        mock_websocket.send_text.assert_called_once()
        
        # Verify confirmation message
        sent_message = mock_websocket.send_text.call_args[0][0]
        message_data = json.loads(sent_message)
        assert message_data["type"] == "connection"
        assert message_data["data"]["status"] == "connected"
        assert message_data["data"]["session_id"] == session_id
    
    def test_disconnect_session(self, manager, mock_websocket):
        """Test disconnecting a WebSocket session"""
        session_id = "test-session-1"
        
        # First connect
        manager.active_connections[session_id] = mock_websocket
        manager.connection_metadata[session_id] = {"user_id": "user-123"}
        
        # Then disconnect
        manager.disconnect(session_id)
        
        # Verify connection is removed
        assert session_id not in manager.active_connections
        assert session_id not in manager.connection_metadata
    
    @pytest.mark.asyncio
    async def test_send_message_success(self, manager, mock_websocket):
        """Test sending message to existing session"""
        session_id = "test-session-1"
        manager.active_connections[session_id] = mock_websocket
        manager.connection_metadata[session_id] = {"user_id": "user-123"}
        
        result = await manager.send_message(session_id, "test_type", {"key": "value"})
        
        assert result is True
        mock_websocket.send_text.assert_called_once()
        
        # Verify message format
        sent_message = mock_websocket.send_text.call_args[0][0]
        message_data = json.loads(sent_message)
        assert message_data["type"] == "test_type"
        assert message_data["data"]["key"] == "value"
        assert message_data["session_id"] == session_id
        assert "timestamp" in message_data
    
    @pytest.mark.asyncio
    async def test_send_message_nonexistent_session(self, manager):
        """Test sending message to non-existent session"""
        result = await manager.send_message("nonexistent", "test_type", {})
        assert result is False
    
    @pytest.mark.asyncio
    async def test_send_message_websocket_error(self, manager, mock_websocket):
        """Test handling WebSocket send error"""
        session_id = "test-session-1"
        manager.active_connections[session_id] = mock_websocket
        manager.connection_metadata[session_id] = {"user_id": "user-123"}
        
        # Make send_text raise an exception
        mock_websocket.send_text.side_effect = Exception("Connection broken")
        
        result = await manager.send_message(session_id, "test_type", {})
        
        assert result is False
        # Session should be removed after error
        assert session_id not in manager.active_connections
        assert session_id not in manager.connection_metadata
    
    @pytest.mark.asyncio
    async def test_broadcast_message(self, manager):
        """Test broadcasting message to all sessions"""
        # Set up multiple sessions
        sessions = {}
        for i in range(3):
            session_id = f"session-{i}"
            mock_ws = AsyncMock()
            sessions[session_id] = mock_ws
            manager.active_connections[session_id] = mock_ws
            manager.connection_metadata[session_id] = {"user_id": f"user-{i}"}
        
        await manager.broadcast("broadcast_type", {"message": "hello"})
        
        # Verify all sessions received the message
        for mock_ws in sessions.values():
            mock_ws.send_text.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_broadcast_with_exclusions(self, manager):
        """Test broadcasting with excluded sessions"""
        # Set up multiple sessions
        sessions = {}
        for i in range(3):
            session_id = f"session-{i}"
            mock_ws = AsyncMock()
            sessions[session_id] = mock_ws
            manager.active_connections[session_id] = mock_ws
            manager.connection_metadata[session_id] = {"user_id": f"user-{i}"}
        
        exclude_sessions = ["session-1"]
        await manager.broadcast("broadcast_type", {"message": "hello"}, exclude_sessions)
        
        # Verify excluded session didn't receive message
        sessions["session-1"].send_text.assert_not_called()
        
        # Verify other sessions received message
        sessions["session-0"].send_text.assert_called_once()
        sessions["session-2"].send_text.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_send_to_user(self, manager):
        """Test sending message to all sessions of a specific user"""
        user_id = "user-123"
        
        # Set up multiple sessions for the same user
        user_sessions = []
        for i in range(2):
            session_id = f"session-{i}"
            mock_ws = AsyncMock()
            user_sessions.append(mock_ws)
            manager.active_connections[session_id] = mock_ws
            manager.connection_metadata[session_id] = {"user_id": user_id}
        
        # Set up session for different user
        other_session_id = "other-session"
        other_mock_ws = AsyncMock()
        manager.active_connections[other_session_id] = other_mock_ws
        manager.connection_metadata[other_session_id] = {"user_id": "other-user"}
        
        await manager.send_to_user(user_id, "user_message", {"data": "test"})
        
        # Verify user sessions received message
        for mock_ws in user_sessions:
            mock_ws.send_text.assert_called_once()
        
        # Verify other user's session didn't receive message
        other_mock_ws.send_text.assert_not_called()
    
    def test_get_active_sessions(self, manager, mock_websocket):
        """Test getting list of active sessions"""
        sessions = ["session-1", "session-2", "session-3"]
        for session_id in sessions:
            manager.active_connections[session_id] = mock_websocket
        
        active_sessions = manager.get_active_sessions()
        assert set(active_sessions) == set(sessions)
    
    def test_get_session_count(self, manager, mock_websocket):
        """Test getting session count"""
        assert manager.get_session_count() == 0
        
        # Add sessions
        for i in range(5):
            manager.active_connections[f"session-{i}"] = mock_websocket
        
        assert manager.get_session_count() == 5
    
    def test_get_user_sessions(self, manager, mock_websocket):
        """Test getting sessions for a specific user"""
        user_id = "user-123"
        
        # Add sessions for the user
        user_sessions = ["session-1", "session-3"]
        for session_id in user_sessions:
            manager.active_connections[session_id] = mock_websocket
            manager.connection_metadata[session_id] = {"user_id": user_id}
        
        # Add session for different user
        manager.active_connections["session-2"] = mock_websocket
        manager.connection_metadata["session-2"] = {"user_id": "other-user"}
        
        result = manager.get_user_sessions(user_id)
        assert set(result) == set(user_sessions)
    
    @pytest.mark.asyncio
    async def test_handle_ping_message(self, manager, mock_websocket):
        """Test handling ping message"""
        session_id = "test-session"
        manager.active_connections[session_id] = mock_websocket
        
        message = json.dumps({"type": "ping"})
        await manager.handle_message(session_id, message)
        
        # Should send pong response
        mock_websocket.send_text.assert_called_once()
        sent_message = mock_websocket.send_text.call_args[0][0]
        response_data = json.loads(sent_message)
        assert response_data["type"] == "pong"
        assert "timestamp" in response_data["data"]
    
    @pytest.mark.asyncio
    async def test_handle_subscribe_message(self, manager, mock_websocket):
        """Test handling subscription message"""
        session_id = "test-session"
        manager.active_connections[session_id] = mock_websocket
        manager.connection_metadata[session_id] = {"user_id": "user-123"}
        
        message = json.dumps({
            "type": "subscribe",
            "data": {"events": ["document_processing", "question_generation"]}
        })
        await manager.handle_message(session_id, message)
        
        # Should send subscription confirmation
        mock_websocket.send_text.assert_called_once()
        sent_message = mock_websocket.send_text.call_args[0][0]
        response_data = json.loads(sent_message)
        assert response_data["type"] == "subscription_confirmed"
        assert "document_processing" in response_data["data"]["events"]
        
        # Should store subscription in metadata
        metadata = manager.connection_metadata[session_id]
        assert "subscriptions" in metadata
        assert "document_processing" in metadata["subscriptions"]
        assert "question_generation" in metadata["subscriptions"]
    
    @pytest.mark.asyncio
    async def test_handle_invalid_json(self, manager, mock_websocket):
        """Test handling invalid JSON message"""
        session_id = "test-session"
        manager.active_connections[session_id] = mock_websocket
        
        await manager.handle_message(session_id, "invalid json")
        
        # Should send error response
        mock_websocket.send_text.assert_called_once()
        sent_message = mock_websocket.send_text.call_args[0][0]
        response_data = json.loads(sent_message)
        assert response_data["type"] == "error"
        assert "Invalid JSON format" in response_data["data"]["message"]
    
    @pytest.mark.asyncio
    async def test_handle_unknown_message_type(self, manager, mock_websocket):
        """Test handling unknown message type"""
        session_id = "test-session"
        manager.active_connections[session_id] = mock_websocket
        
        message = json.dumps({"type": "unknown_type"})
        await manager.handle_message(session_id, message)
        
        # Should send error response
        mock_websocket.send_text.assert_called_once()
        sent_message = mock_websocket.send_text.call_args[0][0]
        response_data = json.loads(sent_message)
        assert response_data["type"] == "error"
        assert "Unknown message type" in response_data["data"]["message"]
    
    @pytest.mark.asyncio
    async def test_send_event_to_subscribed_sessions(self, manager):
        """Test sending events to subscribed sessions"""
        # Set up sessions with different subscriptions
        session1_ws = AsyncMock()
        session2_ws = AsyncMock()
        session3_ws = AsyncMock()
        
        manager.active_connections["session-1"] = session1_ws
        manager.active_connections["session-2"] = session2_ws
        manager.active_connections["session-3"] = session3_ws
        
        manager.connection_metadata["session-1"] = {
            "subscriptions": {"document_processing", "question_generation"}
        }
        manager.connection_metadata["session-2"] = {
            "subscriptions": {"document_processing"}
        }
        manager.connection_metadata["session-3"] = {
            "subscriptions": {"other_event"}
        }
        
        await manager.send_event("document_processing", {"status": "completed"})
        
        # Sessions 1 and 2 should receive the event
        session1_ws.send_text.assert_called_once()
        session2_ws.send_text.assert_called_once()
        
        # Session 3 should not receive the event
        session3_ws.send_text.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_send_event_to_specific_sessions(self, manager):
        """Test sending events to specific target sessions"""
        session1_ws = AsyncMock()
        session2_ws = AsyncMock()
        
        manager.active_connections["session-1"] = session1_ws
        manager.active_connections["session-2"] = session2_ws
        
        await manager.send_event("test_event", {"data": "test"}, ["session-1"])
        
        # Only session-1 should receive the event
        session1_ws.send_text.assert_called_once()
        session2_ws.send_text.assert_not_called()


class TestGlobalConnectionManager:
    """Test the global connection manager instance"""
    
    def test_global_instance_exists(self):
        """Test that global connection manager instance exists"""
        assert connection_manager is not None
        assert isinstance(connection_manager, ConnectionManager)
    
    def test_global_instance_is_singleton(self):
        """Test that we get the same instance"""
        from app.websocket.manager import connection_manager as cm2
        assert connection_manager is cm2