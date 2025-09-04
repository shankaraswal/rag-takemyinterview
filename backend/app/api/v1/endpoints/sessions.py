"""
Session management API endpoints
"""
import logging
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, status, Query
from sqlalchemy.orm import Session

from database.connection import get_db
from services.session_service import SessionService, OfflineStorageService
from models.common import ApiResponse, SuccessResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/", response_model=ApiResponse[dict])
async def create_session(
    session_data: Dict[str, Any],
    db: Session = Depends(get_db)
):
    """
    Create a new session for storing partial data
    
    This endpoint allows saving incomplete profile data during the assessment process
    or storing temporary application state for offline mode.
    """
    try:
        logger.info("Creating new session")
        
        session_service = SessionService(db)
        session = await session_service.create_session(session_data)
        
        return ApiResponse(
            success=True,
            data=session,
            message="Session created successfully"
        )
        
    except Exception as e:
        logger.error(f"Error creating session: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create session"
        )


@router.get("/{session_id}", response_model=ApiResponse[dict])
async def get_session(
    session_id: str,
    db: Session = Depends(get_db)
):
    """
    Retrieve session data by ID
    
    Returns the saved session data for continuing the assessment or restoring application state.
    """
    try:
        logger.info(f"Retrieving session {session_id}")
        
        session_service = SessionService(db)
        session = await session_service.get_session(session_id)
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session with ID {session_id} not found or expired"
            )
        
        return ApiResponse(
            success=True,
            data=session,
            message="Session retrieved successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving session {session_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve session"
        )


@router.put("/{session_id}", response_model=ApiResponse[dict])
async def update_session(
    session_id: str,
    session_data: Dict[str, Any],
    extend_expiry: bool = Query(True, description="Extend session expiry time"),
    db: Session = Depends(get_db)
):
    """
    Update session data
    
    Allows incremental saving of assessment progress or application state updates.
    """
    try:
        logger.info(f"Updating session {session_id}")
        
        session_service = SessionService(db)
        updated_session = await session_service.update_session(
            session_id, 
            session_data, 
            extend_expiry
        )
        
        if not updated_session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session with ID {session_id} not found or expired"
            )
        
        return ApiResponse(
            success=True,
            data=updated_session,
            message="Session updated successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating session {session_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update session"
        )


@router.delete("/{session_id}", response_model=SuccessResponse)
async def delete_session(
    session_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete a session
    
    Removes the session data when no longer needed.
    """
    try:
        logger.info(f"Deleting session {session_id}")
        
        session_service = SessionService(db)
        deleted = await session_service.delete_session(session_id)
        
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session with ID {session_id} not found"
            )
        
        return SuccessResponse(
            message="Session deleted successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting session {session_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete session"
        )


@router.get("/", response_model=ApiResponse[List[dict]])
async def list_sessions(
    include_expired: bool = Query(False, description="Include expired sessions"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of sessions to return"),
    db: Session = Depends(get_db)
):
    """
    List all sessions with pagination
    
    Returns a list of sessions with basic information for management purposes.
    """
    try:
        logger.info(f"Listing sessions (include_expired={include_expired}, limit={limit})")
        
        session_service = SessionService(db)
        sessions = await session_service.list_sessions(include_expired, limit)
        
        return ApiResponse(
            success=True,
            data=sessions,
            message=f"Retrieved {len(sessions)} sessions"
        )
        
    except Exception as e:
        logger.error(f"Error listing sessions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list sessions"
        )


@router.post("/{session_id}/extend", response_model=ApiResponse[dict])
async def extend_session(
    session_id: str,
    hours: int = Query(24, ge=1, le=168, description="Number of hours to extend"),
    db: Session = Depends(get_db)
):
    """
    Extend session expiry time
    
    Extends the session lifetime to prevent automatic cleanup.
    """
    try:
        logger.info(f"Extending session {session_id} by {hours} hours")
        
        session_service = SessionService(db)
        extended_session = await session_service.extend_session(session_id, hours)
        
        if not extended_session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session with ID {session_id} not found"
            )
        
        return ApiResponse(
            success=True,
            data=extended_session,
            message=f"Session extended by {hours} hours"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error extending session {session_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to extend session"
        )


@router.post("/cleanup", response_model=ApiResponse[dict])
async def cleanup_expired_sessions(
    db: Session = Depends(get_db)
):
    """
    Clean up expired sessions
    
    Removes all expired sessions from the database to free up storage.
    """
    try:
        logger.info("Cleaning up expired sessions")
        
        session_service = SessionService(db)
        cleaned_count = await session_service.cleanup_expired_sessions()
        
        return ApiResponse(
            success=True,
            data={"cleaned_sessions": cleaned_count},
            message=f"Cleaned up {cleaned_count} expired sessions"
        )
        
    except Exception as e:
        logger.error(f"Error cleaning up sessions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clean up expired sessions"
        )


@router.get("/statistics", response_model=ApiResponse[dict])
async def get_session_statistics(
    db: Session = Depends(get_db)
):
    """
    Get session statistics
    
    Returns statistics about session usage for monitoring and management.
    """
    try:
        logger.info("Getting session statistics")
        
        session_service = SessionService(db)
        stats = await session_service.get_session_statistics()
        
        return ApiResponse(
            success=True,
            data=stats,
            message="Session statistics retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error getting session statistics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get session statistics"
        )


# Offline storage endpoints
@router.post("/offline/{user_id}/{data_type}", response_model=ApiResponse[dict])
async def save_offline_data(
    user_id: str,
    data_type: str,
    data: Dict[str, Any]
):
    """
    Save data for offline use
    
    Stores data locally for offline access and synchronization.
    """
    try:
        logger.info(f"Saving offline data for user {user_id}, type {data_type}")
        
        offline_service = OfflineStorageService()
        file_path = await offline_service.save_offline_data(user_id, data_type, data)
        
        return ApiResponse(
            success=True,
            data={"file_path": file_path, "user_id": user_id, "data_type": data_type},
            message="Data saved for offline use"
        )
        
    except Exception as e:
        logger.error(f"Error saving offline data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save offline data"
        )


@router.get("/offline/{user_id}/{data_type}", response_model=ApiResponse[dict])
async def load_offline_data(
    user_id: str,
    data_type: str
):
    """
    Load offline data for a user
    
    Retrieves the most recent offline data for the specified type.
    """
    try:
        logger.info(f"Loading offline data for user {user_id}, type {data_type}")
        
        offline_service = OfflineStorageService()
        data = await offline_service.load_offline_data(user_id, data_type)
        
        if not data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No offline data found for user {user_id}, type {data_type}"
            )
        
        return ApiResponse(
            success=True,
            data=data,
            message="Offline data loaded successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error loading offline data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load offline data"
        )


@router.get("/offline/{user_id}", response_model=ApiResponse[List[dict]])
async def list_offline_data(
    user_id: str
):
    """
    List all offline data files for a user
    
    Returns information about all stored offline data files.
    """
    try:
        logger.info(f"Listing offline data for user {user_id}")
        
        offline_service = OfflineStorageService()
        files = await offline_service.list_offline_data(user_id)
        
        return ApiResponse(
            success=True,
            data=files,
            message=f"Found {len(files)} offline data files"
        )
        
    except Exception as e:
        logger.error(f"Error listing offline data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list offline data"
        )


@router.post("/offline/{user_id}/cleanup", response_model=ApiResponse[dict])
async def cleanup_offline_data(
    user_id: str,
    keep_days: int = Query(30, ge=1, le=365, description="Number of days to keep files")
):
    """
    Clean up old offline data files
    
    Removes offline data files older than the specified number of days.
    """
    try:
        logger.info(f"Cleaning up offline data for user {user_id}, keeping {keep_days} days")
        
        offline_service = OfflineStorageService()
        cleaned_count = await offline_service.cleanup_old_offline_data(user_id, keep_days)
        
        return ApiResponse(
            success=True,
            data={"cleaned_files": cleaned_count, "keep_days": keep_days},
            message=f"Cleaned up {cleaned_count} old offline data files"
        )
        
    except Exception as e:
        logger.error(f"Error cleaning up offline data: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clean up offline data"
        )