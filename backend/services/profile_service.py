"""
Profile service for managing candidate profiles and sessions
"""
import json
import uuid
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database.orm_models import CandidateProfileORM as DBProfile, ProfileSessionORM as ProfileSession
from models.candidate import (
    CandidateProfileCreate,
    CandidateProfileUpdate,
    CandidateProfileResponse,
    PersonalInfo,
    ExperienceInfo,
    TargetRoleInfo,
    SkillsInfo,
    PreferencesInfo
)

logger = logging.getLogger(__name__)


class ProfileService:
    """Service for managing candidate profiles and sessions"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def _is_session_expired(self, session_expires_at: datetime) -> bool:
        """Check if a session has expired, handling both naive and timezone-aware datetimes"""
        current_time = datetime.now(timezone.utc)
        
        # Handle both naive and timezone-aware datetimes
        if session_expires_at.tzinfo is None:
            # If stored datetime is naive, compare with naive current time
            current_time = current_time.replace(tzinfo=None)
        
        return session_expires_at < current_time
    
    async def create_profile(self, profile_data: CandidateProfileCreate) -> DBProfile:
        """Create a new candidate profile"""
        try:
            # Generate unique ID
            profile_id = str(uuid.uuid4())
            
            # Create database profile
            db_profile = DBProfile(
                id=profile_id,
                personal_info=profile_data.personal_info.model_dump(),
                experience=profile_data.experience.model_dump(),
                target_role=profile_data.target_role.model_dump(),
                skills=profile_data.skills.model_dump(),
                preferences=profile_data.preferences.model_dump(),
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            
            self.db.add(db_profile)
            self.db.commit()
            self.db.refresh(db_profile)
            
            logger.info(f"Created profile with ID: {profile_id}")
            return db_profile
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating profile: {str(e)}")
            raise
    
    async def get_profile(self, profile_id: str) -> Optional[DBProfile]:
        """Get a profile by ID"""
        try:
            profile = self.db.query(DBProfile).filter(DBProfile.id == profile_id).first()
            return profile
        except Exception as e:
            logger.error(f"Error getting profile {profile_id}: {str(e)}")
            raise
    
    async def update_profile(self, profile_id: str, profile_update: CandidateProfileUpdate) -> DBProfile:
        """Update an existing profile"""
        try:
            # Get existing profile
            db_profile = await self.get_profile(profile_id)
            if not db_profile:
                raise ValueError(f"Profile {profile_id} not found")
            
            # Update fields that are provided (partial updates)
            if profile_update.personal_info is not None:
                # Merge with existing personal_info
                existing_personal_info = db_profile.personal_info.copy()
                update_data = profile_update.personal_info.model_dump(exclude_unset=True)
                existing_personal_info.update(update_data)
                db_profile.personal_info = existing_personal_info
            
            if profile_update.experience is not None:
                # Merge with existing experience
                existing_experience = db_profile.experience.copy()
                update_data = profile_update.experience.model_dump(exclude_unset=True)
                existing_experience.update(update_data)
                db_profile.experience = existing_experience
            
            if profile_update.target_role is not None:
                # Merge with existing target_role
                existing_target_role = db_profile.target_role.copy()
                update_data = profile_update.target_role.model_dump(exclude_unset=True)
                existing_target_role.update(update_data)
                db_profile.target_role = existing_target_role
            
            if profile_update.skills is not None:
                # Merge with existing skills
                existing_skills = db_profile.skills.copy()
                update_data = profile_update.skills.model_dump(exclude_unset=True)
                existing_skills.update(update_data)
                db_profile.skills = existing_skills
            
            if profile_update.preferences is not None:
                # Merge with existing preferences
                existing_preferences = db_profile.preferences.copy()
                update_data = profile_update.preferences.model_dump(exclude_unset=True)
                existing_preferences.update(update_data)
                db_profile.preferences = existing_preferences
            
            # Update timestamp
            db_profile.updated_at = datetime.now(timezone.utc)
            
            self.db.commit()
            self.db.refresh(db_profile)
            
            logger.info(f"Updated profile: {profile_id}")
            return db_profile
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating profile {profile_id}: {str(e)}")
            raise
    
    async def delete_profile(self, profile_id: str) -> bool:
        """Delete a profile"""
        try:
            # Get existing profile
            db_profile = await self.get_profile(profile_id)
            if not db_profile:
                return False
            
            # Delete associated sessions first
            self.db.query(ProfileSession).filter(ProfileSession.profile_id == profile_id).delete()
            
            # Delete profile
            self.db.delete(db_profile)
            self.db.commit()
            
            logger.info(f"Deleted profile: {profile_id}")
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error deleting profile {profile_id}: {str(e)}")
            raise
    
    async def list_profiles(self, skip: int = 0, limit: int = 100) -> List[DBProfile]:
        """List profiles with pagination"""
        try:
            profiles = (
                self.db.query(DBProfile)
                .order_by(DBProfile.created_at.desc())
                .offset(skip)
                .limit(limit)
                .all()
            )
            return profiles
        except Exception as e:
            logger.error(f"Error listing profiles: {str(e)}")
            raise
    
    async def to_response_model(self, db_profile: DBProfile) -> CandidateProfileResponse:
        """Convert database profile to response model"""
        try:
            return CandidateProfileResponse(
                id=db_profile.id,
                personal_info=PersonalInfo(**db_profile.personal_info),
                experience=ExperienceInfo(**db_profile.experience),
                target_role=TargetRoleInfo(**db_profile.target_role),
                skills=SkillsInfo(**db_profile.skills),
                preferences=PreferencesInfo(**db_profile.preferences),
                created_at=db_profile.created_at,
                updated_at=db_profile.updated_at
            )
        except Exception as e:
            logger.error(f"Error converting profile to response model: {str(e)}")
            raise
    
    # Session management methods
    async def create_session(self, session_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new profile session for partial saves"""
        try:
            session_id = str(uuid.uuid4())
            
            db_session = ProfileSession(
                id=session_id,
                data=json.dumps(session_data),
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
                expires_at=datetime.now(timezone.utc).replace(hour=23, minute=59, second=59)  # Expire at end of day
            )
            
            self.db.add(db_session)
            self.db.commit()
            self.db.refresh(db_session)
            
            logger.info(f"Created session with ID: {session_id}")
            
            return {
                "id": session_id,
                "data": session_data,
                "created_at": db_session.created_at.isoformat(),
                "updated_at": db_session.updated_at.isoformat(),
                "expires_at": db_session.expires_at.isoformat()
            }
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating session: {str(e)}")
            raise
    
    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get a session by ID"""
        try:
            session = self.db.query(ProfileSession).filter(ProfileSession.id == session_id).first()
            
            if not session:
                return None
            
            # Check if session has expired
            if self._is_session_expired(session.expires_at):
                await self.delete_session(session_id)
                return None
            
            return {
                "id": session.id,
                "data": json.loads(session.data),
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat(),
                "expires_at": session.expires_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting session {session_id}: {str(e)}")
            raise
    
    async def update_session(self, session_id: str, session_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update a session with new data"""
        try:
            session = self.db.query(ProfileSession).filter(ProfileSession.id == session_id).first()
            
            if not session:
                return None
            
            # Check if session has expired
            if self._is_session_expired(session.expires_at):
                await self.delete_session(session_id)
                return None
            
            # Update session data
            session.data = json.dumps(session_data)
            session.updated_at = datetime.now(timezone.utc)
            
            self.db.commit()
            self.db.refresh(session)
            
            logger.info(f"Updated session: {session_id}")
            
            return {
                "id": session.id,
                "data": session_data,
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat(),
                "expires_at": session.expires_at.isoformat()
            }
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error updating session {session_id}: {str(e)}")
            raise
    
    async def delete_session(self, session_id: str) -> bool:
        """Delete a session"""
        try:
            session = self.db.query(ProfileSession).filter(ProfileSession.id == session_id).first()
            
            if not session:
                return False
            
            self.db.delete(session)
            self.db.commit()
            
            logger.info(f"Deleted session: {session_id}")
            return True
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error deleting session {session_id}: {str(e)}")
            raise
    
    async def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions"""
        try:
            # Get current time for comparison
            current_time = datetime.now(timezone.utc)
            
            # For SQLite, we need to handle the comparison differently
            # Get all sessions and filter in Python due to timezone handling complexity
            all_sessions = self.db.query(ProfileSession).all()
            expired_sessions = [
                session for session in all_sessions 
                if self._is_session_expired(session.expires_at)
            ]
            
            expired_count = 0
            for session in expired_sessions:
                self.db.delete(session)
                expired_count += 1
            
            self.db.commit()
            
            if expired_count > 0:
                logger.info(f"Cleaned up {expired_count} expired sessions")
            
            return expired_count
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error cleaning up expired sessions: {str(e)}")
            raise