"""
Repository for candidate profile operations
"""
import uuid
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from .base import BaseRepository
from ..orm_models import CandidateProfileORM
from models.candidate import CandidateProfileCreate, CandidateProfileUpdate


class CandidateProfileRepository(BaseRepository[CandidateProfileORM, CandidateProfileCreate, CandidateProfileUpdate]):
    """Repository for candidate profile operations"""
    
    def __init__(self):
        super().__init__(CandidateProfileORM)
    
    def create(self, db: Session, obj_in: CandidateProfileCreate, **kwargs) -> CandidateProfileORM:
        """Create a new candidate profile with generated ID"""
        profile_id = str(uuid.uuid4())
        return super().create(db, obj_in, id=profile_id, **kwargs)
    
    def get_by_email(self, db: Session, email: str) -> Optional[CandidateProfileORM]:
        """Get candidate profile by email"""
        try:
            return db.query(self.model).filter(
                self.model.personal_info['email'].astext == email
            ).first()
        except Exception as e:
            db.rollback()
            raise e
    
    def search_profiles(
        self, 
        db: Session, 
        search_query: Optional[str] = None,
        experience_level: Optional[str] = None,
        target_role: Optional[str] = None,
        skills: Optional[List[str]] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[CandidateProfileORM]:
        """Search candidate profiles with various filters"""
        try:
            query = db.query(self.model)
            
            # Text search in name, email, or target role
            if search_query:
                search_filter = or_(
                    self.model.personal_info['first_name'].astext.ilike(f"%{search_query}%"),
                    self.model.personal_info['last_name'].astext.ilike(f"%{search_query}%"),
                    self.model.personal_info['email'].astext.ilike(f"%{search_query}%"),
                    self.model.target_role['title'].astext.ilike(f"%{search_query}%")
                )
                query = query.filter(search_filter)
            
            # Filter by experience level
            if experience_level:
                query = query.filter(
                    self.model.target_role['level'].astext == experience_level
                )
            
            # Filter by target role
            if target_role:
                query = query.filter(
                    self.model.target_role['title'].astext.ilike(f"%{target_role}%")
                )
            
            # Filter by skills (if any of the specified skills are present)
            if skills:
                # This is a simplified search - in practice, you might want more sophisticated skill matching
                skill_filters = []
                for skill in skills:
                    skill_filters.append(
                        self.model.skills.astext.ilike(f"%{skill}%")
                    )
                if skill_filters:
                    query = query.filter(or_(*skill_filters))
            
            return query.offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def get_profiles_by_creation_date(
        self, 
        db: Session, 
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[CandidateProfileORM]:
        """Get profiles created within a date range"""
        try:
            query = db.query(self.model)
            
            if start_date:
                query = query.filter(self.model.created_at >= start_date)
            
            if end_date:
                query = query.filter(self.model.created_at <= end_date)
            
            return query.order_by(self.model.created_at.desc()).offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def get_profiles_with_documents(self, db: Session, skip: int = 0, limit: int = 100) -> List[CandidateProfileORM]:
        """Get profiles that have uploaded documents"""
        try:
            return db.query(self.model).join(
                self.model.documents
            ).offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def get_profiles_with_questions(self, db: Session, skip: int = 0, limit: int = 100) -> List[CandidateProfileORM]:
        """Get profiles that have generated questions"""
        try:
            return db.query(self.model).join(
                self.model.question_sets
            ).offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def update_preferences(
        self, 
        db: Session, 
        profile_id: str, 
        preferences: Dict[str, Any]
    ) -> Optional[CandidateProfileORM]:
        """Update only the preferences section of a profile"""
        try:
            profile = self.get(db, profile_id)
            if profile:
                profile.preferences = preferences
                db.commit()
                db.refresh(profile)
            return profile
        except Exception as e:
            db.rollback()
            raise e
    
    def update_skills(
        self, 
        db: Session, 
        profile_id: str, 
        skills: Dict[str, Any]
    ) -> Optional[CandidateProfileORM]:
        """Update only the skills section of a profile"""
        try:
            profile = self.get(db, profile_id)
            if profile:
                profile.skills = skills
                db.commit()
                db.refresh(profile)
            return profile
        except Exception as e:
            db.rollback()
            raise e
    
    def get_statistics(self, db: Session) -> Dict[str, Any]:
        """Get statistics about candidate profiles"""
        try:
            total_profiles = db.query(self.model).count()
            
            # Count by experience level
            experience_levels = db.query(
                self.model.target_role['level'].astext,
                db.func.count(self.model.id)
            ).group_by(self.model.target_role['level'].astext).all()
            
            # Count by education level
            education_levels = db.query(
                self.model.experience['education_level'].astext,
                db.func.count(self.model.id)
            ).group_by(self.model.experience['education_level'].astext).all()
            
            return {
                'total_profiles': total_profiles,
                'by_experience_level': dict(experience_levels),
                'by_education_level': dict(education_levels)
            }
        except Exception as e:
            db.rollback()
            raise e


# Create repository instance
candidate_profile_repository = CandidateProfileRepository()