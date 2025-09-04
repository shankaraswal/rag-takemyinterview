"""
Database models for candidate profiles and sessions
"""
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

from database.connection import Base


class Profile(Base):
    """Candidate profile database model"""
    __tablename__ = "profiles"
    
    id = Column(String, primary_key=True, index=True)
    
    # Profile sections stored as JSON
    personal_info = Column(JSON, nullable=False)
    experience = Column(JSON, nullable=False)
    target_role = Column(JSON, nullable=False)
    skills = Column(JSON, nullable=False)
    preferences = Column(JSON, nullable=False)
    
    # Metadata
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    
    # Relationships will be added when needed
    # Note: Document and QuestionSet relationships will be added when those models are implemented


# ProfileSession is now defined in orm_models.py


# Note: Document and QuestionSet models will be imported when they are implemented