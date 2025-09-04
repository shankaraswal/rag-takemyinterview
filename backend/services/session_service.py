"""
Session management service for handling user sessions and offline mode
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from uuid import uuid4
import asyncio
from pathlib import Path

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from database.connection import get_db
from database.orm_models import SessionORM
from models.common import ApiResponse

logger = logging.getLogger(__name__)


class SessionService:
    """Service for managing user sessions and offline functionality"""
    
    def __init__(self, db: Session):
        self.db = db
        self.session_timeout = timedelta(hours=24)  # 24 hour session timeout
        self.cleanup_interval = timedelta(hours=1)  # Cleanup expired sessions every hour
        
    async def create_session(self, session_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create a new session for storing partial data
        
        Args:
            session_data: Initial session data
            
        Returns:
            Dict containing session information
        """
        try:
            session_id = str(uuid4())
            expires_at = datetime.utcnow() + self.session_timeout
            
            # Create session record
            db_session = SessionORM(
                id=session_id,
                data=json.dumps(session_data),
                expires_at=expires_at,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db.add(db_session)
            self.db.commit()
            
            logger.info(f"Created session {session_id}")
            
            return {
                "id": session_id,
                "data": session_data,
                "expires_at": expires_at.isoformat(),
                "created_at": db_session.created_at.isoformat()
            }
            
        except SQLAlchemyError as e:
            logger.error(f"Database error creating session: {str(e)}")
            self.db.rollback()
            raise
        except Exception as e:
            logger.error(f"Error creating session: {str(e)}")
            raise

    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve session data by ID
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session data or None if not found/expired
        """
        try:
            db_session = self.db.query(SessionORM).filter(
                SessionORM.id == session_id
            ).first()
            
            if not db_session:
                logger.warning(f"Session {session_id} not found")
                return None
            
            # Check if session is expired
            if db_session.expires_at < datetime.utcnow():
                logger.info(f"Session {session_id} expired, removing")
                await self.delete_session(session_id)
                return None
            
            session_data = json.loads(db_session.data) if db_session.data else {}
            
            return {
                "id": session_id,
                "data": session_data,
                "expires_at": db_session.expires_at.isoformat(),
                "created_at": db_session.created_at.isoformat(),
                "updated_at": db_session.updated_at.isoformat()
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding session data for {session_id}: {str(e)}")
            return None
        except SQLAlchemyError as e:
            logger.error(f"Database error retrieving session {session_id}: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error retrieving session {session_id}: {str(e)}")
            raise

    async def update_session(
        self, 
        session_id: str, 
        session_data: Dict[str, Any],
        extend_expiry: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        Update session data
        
        Args:
            session_id: Session identifier
            session_data: New session data
            extend_expiry: Whether to extend session expiry time
            
        Returns:
            Updated session data or None if not found
        """
        try:
            db_session = self.db.query(SessionORM).filter(
                SessionORM.id == session_id
            ).first()
            
            if not db_session:
                logger.warning(f"Session {session_id} not found for update")
                return None
            
            # Check if session is expired
            if db_session.expires_at < datetime.utcnow():
                logger.info(f"Session {session_id} expired, cannot update")
                await self.delete_session(session_id)
                return None
            
            # Update session data
            db_session.data = json.dumps(session_data)
            db_session.updated_at = datetime.utcnow()
            
            if extend_expiry:
                db_session.expires_at = datetime.utcnow() + self.session_timeout
            
            self.db.commit()
            
            logger.info(f"Updated session {session_id}")
            
            return {
                "id": session_id,
                "data": session_data,
                "expires_at": db_session.expires_at.isoformat(),
                "created_at": db_session.created_at.isoformat(),
                "updated_at": db_session.updated_at.isoformat()
            }
            
        except SQLAlchemyError as e:
            logger.error(f"Database error updating session {session_id}: {str(e)}")
            self.db.rollback()
            raise
        except Exception as e:
            logger.error(f"Error updating session {session_id}: {str(e)}")
            raise

    async def delete_session(self, session_id: str) -> bool:
        """
        Delete a session
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if deleted, False if not found
        """
        try:
            db_session = self.db.query(SessionORM).filter(
                SessionORM.id == session_id
            ).first()
            
            if not db_session:
                logger.warning(f"Session {session_id} not found for deletion")
                return False
            
            self.db.delete(db_session)
            self.db.commit()
            
            logger.info(f"Deleted session {session_id}")
            return True
            
        except SQLAlchemyError as e:
            logger.error(f"Database error deleting session {session_id}: {str(e)}")
            self.db.rollback()
            raise
        except Exception as e:
            logger.error(f"Error deleting session {session_id}: {str(e)}")
            raise

    async def list_sessions(
        self, 
        include_expired: bool = False,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        List all sessions
        
        Args:
            include_expired: Whether to include expired sessions
            limit: Maximum number of sessions to return
            
        Returns:
            List of session information
        """
        try:
            query = self.db.query(SessionORM)
            
            if not include_expired:
                query = query.filter(SessionORM.expires_at > datetime.utcnow())
            
            sessions = query.order_by(SessionORM.updated_at.desc()).limit(limit).all()
            
            result = []
            for session in sessions:
                try:
                    session_data = json.loads(session.data) if session.data else {}
                    result.append({
                        "id": session.id,
                        "data": session_data,
                        "expires_at": session.expires_at.isoformat(),
                        "created_at": session.created_at.isoformat(),
                        "updated_at": session.updated_at.isoformat(),
                        "is_expired": session.expires_at < datetime.utcnow()
                    })
                except json.JSONDecodeError:
                    logger.warning(f"Skipping session {session.id} with invalid data")
                    continue
            
            return result
            
        except SQLAlchemyError as e:
            logger.error(f"Database error listing sessions: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error listing sessions: {str(e)}")
            raise

    async def cleanup_expired_sessions(self) -> int:
        """
        Clean up expired sessions
        
        Returns:
            Number of sessions cleaned up
        """
        try:
            expired_sessions = self.db.query(SessionORM).filter(
                SessionORM.expires_at < datetime.utcnow()
            ).all()
            
            count = len(expired_sessions)
            
            for session in expired_sessions:
                self.db.delete(session)
            
            self.db.commit()
            
            if count > 0:
                logger.info(f"Cleaned up {count} expired sessions")
            
            return count
            
        except SQLAlchemyError as e:
            logger.error(f"Database error cleaning up sessions: {str(e)}")
            self.db.rollback()
            raise
        except Exception as e:
            logger.error(f"Error cleaning up sessions: {str(e)}")
            raise

    async def extend_session(self, session_id: str, hours: int = 24) -> Optional[Dict[str, Any]]:
        """
        Extend session expiry time
        
        Args:
            session_id: Session identifier
            hours: Number of hours to extend
            
        Returns:
            Updated session data or None if not found
        """
        try:
            db_session = self.db.query(SessionORM).filter(
                SessionORM.id == session_id
            ).first()
            
            if not db_session:
                logger.warning(f"Session {session_id} not found for extension")
                return None
            
            # Extend expiry time
            db_session.expires_at = datetime.utcnow() + timedelta(hours=hours)
            db_session.updated_at = datetime.utcnow()
            
            self.db.commit()
            
            logger.info(f"Extended session {session_id} by {hours} hours")
            
            session_data = json.loads(db_session.data) if db_session.data else {}
            
            return {
                "id": session_id,
                "data": session_data,
                "expires_at": db_session.expires_at.isoformat(),
                "created_at": db_session.created_at.isoformat(),
                "updated_at": db_session.updated_at.isoformat()
            }
            
        except SQLAlchemyError as e:
            logger.error(f"Database error extending session {session_id}: {str(e)}")
            self.db.rollback()
            raise
        except Exception as e:
            logger.error(f"Error extending session {session_id}: {str(e)}")
            raise

    async def get_session_statistics(self) -> Dict[str, Any]:
        """
        Get session statistics
        
        Returns:
            Dictionary with session statistics
        """
        try:
            total_sessions = self.db.query(SessionORM).count()
            active_sessions = self.db.query(SessionORM).filter(
                SessionORM.expires_at > datetime.utcnow()
            ).count()
            expired_sessions = total_sessions - active_sessions
            
            # Get oldest and newest sessions
            oldest_session = self.db.query(SessionORM).order_by(
                SessionORM.created_at.asc()
            ).first()
            newest_session = self.db.query(SessionORM).order_by(
                SessionORM.created_at.desc()
            ).first()
            
            return {
                "total_sessions": total_sessions,
                "active_sessions": active_sessions,
                "expired_sessions": expired_sessions,
                "oldest_session_date": oldest_session.created_at.isoformat() if oldest_session else None,
                "newest_session_date": newest_session.created_at.isoformat() if newest_session else None
            }
            
        except SQLAlchemyError as e:
            logger.error(f"Database error getting session statistics: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error getting session statistics: {str(e)}")
            raise


class OfflineStorageService:
    """Service for handling offline data storage and synchronization"""
    
    def __init__(self, storage_path: Optional[Path] = None):
        self.storage_path = storage_path or Path("data/offline_storage")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
    async def save_offline_data(
        self, 
        user_id: str, 
        data_type: str, 
        data: Dict[str, Any]
    ) -> str:
        """
        Save data for offline use
        
        Args:
            user_id: User identifier
            data_type: Type of data (profile, questions, etc.)
            data: Data to save
            
        Returns:
            File path where data was saved
        """
        try:
            user_dir = self.storage_path / user_id
            user_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"{data_type}_{timestamp}.json"
            file_path = user_dir / filename
            
            # Add metadata
            offline_data = {
                "metadata": {
                    "user_id": user_id,
                    "data_type": data_type,
                    "saved_at": datetime.utcnow().isoformat(),
                    "version": "1.0"
                },
                "data": data
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(offline_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved offline data for user {user_id}: {filename}")
            return str(file_path)
            
        except Exception as e:
            logger.error(f"Error saving offline data: {str(e)}")
            raise

    async def load_offline_data(
        self, 
        user_id: str, 
        data_type: str
    ) -> Optional[Dict[str, Any]]:
        """
        Load the most recent offline data for a user
        
        Args:
            user_id: User identifier
            data_type: Type of data to load
            
        Returns:
            Loaded data or None if not found
        """
        try:
            user_dir = self.storage_path / user_id
            
            if not user_dir.exists():
                return None
            
            # Find the most recent file for this data type
            pattern = f"{data_type}_*.json"
            files = list(user_dir.glob(pattern))
            
            if not files:
                return None
            
            # Sort by modification time, newest first
            files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
            latest_file = files[0]
            
            with open(latest_file, 'r', encoding='utf-8') as f:
                offline_data = json.load(f)
            
            logger.info(f"Loaded offline data for user {user_id}: {latest_file.name}")
            return offline_data.get("data")
            
        except Exception as e:
            logger.error(f"Error loading offline data: {str(e)}")
            return None

    async def list_offline_data(self, user_id: str) -> List[Dict[str, Any]]:
        """
        List all offline data files for a user
        
        Args:
            user_id: User identifier
            
        Returns:
            List of file information
        """
        try:
            user_dir = self.storage_path / user_id
            
            if not user_dir.exists():
                return []
            
            files = []
            for file_path in user_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    metadata = data.get("metadata", {})
                    files.append({
                        "filename": file_path.name,
                        "data_type": metadata.get("data_type"),
                        "saved_at": metadata.get("saved_at"),
                        "size": file_path.stat().st_size,
                        "path": str(file_path)
                    })
                except Exception as e:
                    logger.warning(f"Error reading file {file_path}: {str(e)}")
                    continue
            
            # Sort by saved_at, newest first
            files.sort(key=lambda f: f.get("saved_at", ""), reverse=True)
            return files
            
        except Exception as e:
            logger.error(f"Error listing offline data: {str(e)}")
            return []

    async def cleanup_old_offline_data(
        self, 
        user_id: str, 
        keep_days: int = 30
    ) -> int:
        """
        Clean up old offline data files
        
        Args:
            user_id: User identifier
            keep_days: Number of days to keep files
            
        Returns:
            Number of files cleaned up
        """
        try:
            user_dir = self.storage_path / user_id
            
            if not user_dir.exists():
                return 0
            
            cutoff_time = datetime.utcnow() - timedelta(days=keep_days)
            cleaned_count = 0
            
            for file_path in user_dir.glob("*.json"):
                file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                
                if file_time < cutoff_time:
                    file_path.unlink()
                    cleaned_count += 1
                    logger.info(f"Cleaned up old offline file: {file_path.name}")
            
            return cleaned_count
            
        except Exception as e:
            logger.error(f"Error cleaning up offline data: {str(e)}")
            return 0