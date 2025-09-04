"""
Profile management API endpoints
"""
import logging
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.connection import get_db
from database.orm_models import CandidateProfileORM as DBProfile
from models.candidate import (
    CandidateProfile,
    CandidateProfileCreate,
    CandidateProfileUpdate,
    CandidateProfileResponse
)
from models.common import ApiResponse, SuccessResponse
from services.profile_service import ProfileService

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/assessment", response_model=ApiResponse[CandidateProfileResponse])
async def create_profile_assessment(
    profile_data: CandidateProfileCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new candidate profile from assessment data
    
    This endpoint saves a complete profile after assessment completion.
    """
    try:
        logger.info("Creating new profile assessment")
        
        profile_service = ProfileService(db)
        
        # Create the profile
        db_profile = await profile_service.create_profile(profile_data)
        
        # Convert to response model
        response_data = CandidateProfileResponse(
            id=db_profile.id,
            personal_info=profile_data.personal_info,
            experience=profile_data.experience,
            target_role=profile_data.target_role,
            skills=profile_data.skills,
            preferences=profile_data.preferences,
            created_at=db_profile.created_at,
            updated_at=db_profile.updated_at
        )
        
        logger.info(f"Profile created successfully with ID: {db_profile.id}")
        
        return ApiResponse(
            success=True,
            data=response_data,
            message="Profile assessment created successfully"
        )
        
    except IntegrityError as e:
        logger.error(f"Database integrity error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile data conflicts with existing records"
        )
    except Exception as e:
        logger.error(f"Error creating profile assessment: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create profile assessment"
        )


@router.get("/{profile_id}", response_model=ApiResponse[CandidateProfileResponse])
async def get_profile(
    profile_id: str,
    db: Session = Depends(get_db)
):
    """
    Retrieve a candidate profile by ID
    
    Returns the complete profile data including all sections.
    """
    try:
        logger.info(f"Retrieving profile with ID: {profile_id}")
        
        profile_service = ProfileService(db)
        
        # Get the profile
        db_profile = await profile_service.get_profile(profile_id)
        
        if not db_profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {profile_id} not found"
            )
        
        # Convert to response model
        response_data = await profile_service.to_response_model(db_profile)
        
        logger.info(f"Profile retrieved successfully: {profile_id}")
        
        return ApiResponse(
            success=True,
            data=response_data,
            message="Profile retrieved successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving profile {profile_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve profile"
        )


@router.put("/{profile_id}", response_model=ApiResponse[CandidateProfileResponse])
async def update_profile(
    profile_id: str,
    profile_update: CandidateProfileUpdate,
    db: Session = Depends(get_db)
):
    """
    Update an existing candidate profile
    
    Supports partial updates - only provided fields will be updated.
    """
    try:
        logger.info(f"Updating profile with ID: {profile_id}")
        
        profile_service = ProfileService(db)
        
        # Check if profile exists
        existing_profile = await profile_service.get_profile(profile_id)
        if not existing_profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {profile_id} not found"
            )
        
        # Update the profile
        updated_profile = await profile_service.update_profile(profile_id, profile_update)
        
        # Convert to response model
        response_data = await profile_service.to_response_model(updated_profile)
        
        logger.info(f"Profile updated successfully: {profile_id}")
        
        return ApiResponse(
            success=True,
            data=response_data,
            message="Profile updated successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating profile {profile_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile"
        )


@router.delete("/{profile_id}", response_model=SuccessResponse)
async def delete_profile(
    profile_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete a candidate profile
    
    This will permanently remove the profile and all associated data.
    """
    try:
        logger.info(f"Deleting profile with ID: {profile_id}")
        
        profile_service = ProfileService(db)
        
        # Check if profile exists
        existing_profile = await profile_service.get_profile(profile_id)
        if not existing_profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {profile_id} not found"
            )
        
        # Delete the profile
        await profile_service.delete_profile(profile_id)
        
        logger.info(f"Profile deleted successfully: {profile_id}")
        
        return SuccessResponse(
            message="Profile deleted successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting profile {profile_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete profile"
        )


@router.get("/", response_model=ApiResponse[List[CandidateProfileResponse]])
async def list_profiles(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    List all candidate profiles with pagination
    
    Returns a paginated list of profiles with basic information.
    """
    try:
        logger.info(f"Listing profiles with skip={skip}, limit={limit}")
        
        profile_service = ProfileService(db)
        
        # Get profiles with pagination
        profiles = await profile_service.list_profiles(skip=skip, limit=limit)
        
        # Convert to response models
        response_data = []
        for profile in profiles:
            response_profile = await profile_service.to_response_model(profile)
            response_data.append(response_profile)
        
        logger.info(f"Retrieved {len(response_data)} profiles")
        
        return ApiResponse(
            success=True,
            data=response_data,
            message=f"Retrieved {len(response_data)} profiles"
        )
        
    except Exception as e:
        logger.error(f"Error listing profiles: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list profiles"
        )


# Session management endpoints for partial saves
@router.post("/sessions", response_model=ApiResponse[dict])
async def create_profile_session(
    session_data: dict,
    db: Session = Depends(get_db)
):
    """
    Create a new profile session for partial saves
    
    This allows saving incomplete profile data during the assessment process.
    """
    try:
        logger.info("Creating new profile session")
        
        profile_service = ProfileService(db)
        
        # Create session
        session = await profile_service.create_session(session_data)
        
        logger.info(f"Profile session created with ID: {session['id']}")
        
        return ApiResponse(
            success=True,
            data=session,
            message="Profile session created successfully"
        )
        
    except Exception as e:
        logger.error(f"Error creating profile session: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create profile session"
        )


@router.get("/sessions/{session_id}", response_model=ApiResponse[dict])
async def get_profile_session(
    session_id: str,
    db: Session = Depends(get_db)
):
    """
    Retrieve a profile session by ID
    
    Returns the saved session data for continuing the assessment.
    """
    try:
        logger.info(f"Retrieving profile session with ID: {session_id}")
        
        profile_service = ProfileService(db)
        
        # Get session
        session = await profile_service.get_session(session_id)
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile session with ID {session_id} not found"
            )
        
        logger.info(f"Profile session retrieved successfully: {session_id}")
        
        return ApiResponse(
            success=True,
            data=session,
            message="Profile session retrieved successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving profile session {session_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve profile session"
        )


@router.put("/sessions/{session_id}", response_model=ApiResponse[dict])
async def update_profile_session(
    session_id: str,
    session_data: dict,
    db: Session = Depends(get_db)
):
    """
    Update a profile session with new data
    
    Allows incremental saving of assessment progress.
    """
    try:
        logger.info(f"Updating profile session with ID: {session_id}")
        
        profile_service = ProfileService(db)
        
        # Update session
        updated_session = await profile_service.update_session(session_id, session_data)
        
        if not updated_session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile session with ID {session_id} not found"
            )
        
        logger.info(f"Profile session updated successfully: {session_id}")
        
        return ApiResponse(
            success=True,
            data=updated_session,
            message="Profile session updated successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating profile session {session_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update profile session"
        )


@router.delete("/sessions/{session_id}", response_model=SuccessResponse)
async def delete_profile_session(
    session_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete a profile session
    
    Removes the session data when no longer needed.
    """
    try:
        logger.info(f"Deleting profile session with ID: {session_id}")
        
        profile_service = ProfileService(db)
        
        # Delete session
        deleted = await profile_service.delete_session(session_id)
        
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile session with ID {session_id} not found"
            )
        
        logger.info(f"Profile session deleted successfully: {session_id}")
        
        return SuccessResponse(
            message="Profile session deleted successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting profile session {session_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete profile session"
        )