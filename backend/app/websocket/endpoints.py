"""
WebSocket endpoints for real-time communication
"""
import logging
from fastapi import WebSocket, WebSocketDisconnect, Depends, Query
from typing import Optional
from .manager import connection_manager

logger = logging.getLogger(__name__)


async def websocket_endpoint(
    websocket: WebSocket,
    session_id: str = Query(..., description="Unique session identifier"),
    user_id: Optional[str] = Query(None, description="Optional user identifier")
):
    """
    Main WebSocket endpoint for real-time communication
    
    Handles:
    - Document processing status updates
    - Question generation progress
    - Real-time notifications
    - Connection management
    """
    await connection_manager.connect(websocket, session_id, user_id)
    
    try:
        while True:
            # Wait for messages from client
            message = await websocket.receive_text()
            await connection_manager.handle_message(session_id, message)
    
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected normally: session_id={session_id}")
        connection_manager.disconnect(session_id)
    except Exception as e:
        logger.error(f"WebSocket error for session {session_id}: {str(e)}")
        connection_manager.disconnect(session_id)


async def get_connection_status():
    """
    Get current WebSocket connection status
    """
    return {
        "active_connections": connection_manager.get_session_count(),
        "active_sessions": connection_manager.get_active_sessions()
    }