"""
WebSocket connection manager for real-time updates
"""
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone
from fastapi import WebSocket, WebSocketDisconnect
# from models.common import WebSocketMessage

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time communication
    """
    
    def __init__(self):
        # Store active connections by session ID
        self.active_connections: Dict[str, WebSocket] = {}
        # Store connection metadata
        self.connection_metadata: Dict[str, Dict[str, Any]] = {}
    
    async def connect(self, websocket: WebSocket, session_id: str, user_id: Optional[str] = None):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        self.active_connections[session_id] = websocket
        self.connection_metadata[session_id] = {
            "user_id": user_id,
            "connected_at": datetime.now(timezone.utc),
            "last_activity": datetime.now(timezone.utc)
        }
        
        logger.info(f"WebSocket connected: session_id={session_id}, user_id={user_id}")
        
        # Send connection confirmation
        await self.send_message(session_id, "connection", {
            "status": "connected",
            "session_id": session_id
        })
    
    def disconnect(self, session_id: str):
        """Remove a WebSocket connection"""
        if session_id in self.active_connections:
            del self.active_connections[session_id]
        if session_id in self.connection_metadata:
            del self.connection_metadata[session_id]
        
        logger.info(f"WebSocket disconnected: session_id={session_id}")
    
    async def send_message(self, session_id: str, message_type: str, data: Optional[Dict[str, Any]] = None):
        """Send a message to a specific session"""
        if session_id not in self.active_connections:
            logger.warning(f"Attempted to send message to non-existent session: {session_id}")
            return False
        
        websocket = self.active_connections[session_id]
        message = {
            "type": message_type,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "session_id": session_id
        }
        
        try:
            await websocket.send_text(json.dumps(message))
            # Update last activity
            if session_id in self.connection_metadata:
                self.connection_metadata[session_id]["last_activity"] = datetime.now(timezone.utc)
            return True
        except Exception as e:
            logger.error(f"Failed to send message to session {session_id}: {str(e)}")
            # Remove broken connection
            self.disconnect(session_id)
            return False
    
    async def broadcast(self, message_type: str, data: Optional[Dict[str, Any]] = None, exclude_sessions: Optional[List[str]] = None):
        """Broadcast a message to all connected sessions"""
        exclude_sessions = exclude_sessions or []
        
        message = {
            "type": message_type,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        disconnected_sessions = []
        
        for session_id, websocket in self.active_connections.items():
            if session_id in exclude_sessions:
                continue
            
            try:
                await websocket.send_text(json.dumps(message))
                # Update last activity
                if session_id in self.connection_metadata:
                    self.connection_metadata[session_id]["last_activity"] = datetime.now(timezone.utc)
            except Exception as e:
                logger.error(f"Failed to broadcast to session {session_id}: {str(e)}")
                disconnected_sessions.append(session_id)
        
        # Clean up broken connections
        for session_id in disconnected_sessions:
            self.disconnect(session_id)
        
        logger.info(f"Broadcasted message to {len(self.active_connections) - len(disconnected_sessions)} sessions")
    
    async def send_to_user(self, user_id: str, message_type: str, data: Optional[Dict[str, Any]] = None):
        """Send a message to all sessions of a specific user"""
        user_sessions = [
            session_id for session_id, metadata in self.connection_metadata.items()
            if metadata.get("user_id") == user_id
        ]
        
        for session_id in user_sessions:
            await self.send_message(session_id, message_type, data)
    
    def get_active_sessions(self) -> List[str]:
        """Get list of active session IDs"""
        return list(self.active_connections.keys())
    
    def get_session_count(self) -> int:
        """Get number of active connections"""
        return len(self.active_connections)
    
    def get_user_sessions(self, user_id: str) -> List[str]:
        """Get all session IDs for a specific user"""
        return [
            session_id for session_id, metadata in self.connection_metadata.items()
            if metadata.get("user_id") == user_id
        ]
    
    async def handle_message(self, session_id: str, message: str):
        """Handle incoming WebSocket message"""
        try:
            data = json.loads(message)
            message_type = data.get("type")
            message_data = data.get("data", {})
            
            logger.info(f"Received WebSocket message: session_id={session_id}, type={message_type}")
            
            # Handle different message types
            if message_type == "ping":
                await self.send_message(session_id, "pong", {"timestamp": datetime.now(timezone.utc).isoformat()})
            elif message_type == "subscribe":
                # Handle subscription to specific events
                await self._handle_subscription(session_id, message_data)
            elif message_type == "unsubscribe":
                # Handle unsubscription from events
                await self._handle_unsubscription(session_id, message_data)
            else:
                logger.warning(f"Unknown message type: {message_type}")
                await self.send_message(session_id, "error", {
                    "message": f"Unknown message type: {message_type}"
                })
        
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON message from session {session_id}: {message}")
            await self.send_message(session_id, "error", {
                "message": "Invalid JSON format"
            })
        except Exception as e:
            logger.error(f"Error handling message from session {session_id}: {str(e)}")
            await self.send_message(session_id, "error", {
                "message": "Internal server error"
            })
    
    async def _handle_subscription(self, session_id: str, data: Dict[str, Any]):
        """Handle subscription requests"""
        event_types = data.get("events", [])
        
        # Store subscription preferences in metadata
        if session_id in self.connection_metadata:
            if "subscriptions" not in self.connection_metadata[session_id]:
                self.connection_metadata[session_id]["subscriptions"] = set()
            
            self.connection_metadata[session_id]["subscriptions"].update(event_types)
        
        await self.send_message(session_id, "subscription_confirmed", {
            "events": event_types
        })
    
    async def _handle_unsubscription(self, session_id: str, data: Dict[str, Any]):
        """Handle unsubscription requests"""
        event_types = data.get("events", [])
        
        # Remove subscription preferences from metadata
        if session_id in self.connection_metadata and "subscriptions" in self.connection_metadata[session_id]:
            self.connection_metadata[session_id]["subscriptions"].difference_update(event_types)
        
        await self.send_message(session_id, "unsubscription_confirmed", {
            "events": event_types
        })
    
    async def send_event(self, event_type: str, data: Optional[Dict[str, Any]] = None, target_sessions: Optional[List[str]] = None):
        """Send an event to subscribed sessions"""
        if target_sessions is None:
            # Send to all sessions subscribed to this event type
            target_sessions = [
                session_id for session_id, metadata in self.connection_metadata.items()
                if "subscriptions" in metadata and event_type in metadata["subscriptions"]
            ]
        
        for session_id in target_sessions:
            if session_id in self.active_connections:
                await self.send_message(session_id, "event", {
                    "event_type": event_type,
                    "data": data
                })


# Global connection manager instance
connection_manager = ConnectionManager()