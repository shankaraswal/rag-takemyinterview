"""
SQLAlchemy ORM models for database tables
"""
from datetime import datetime
from typing import List, Optional
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Float, Boolean,
    ForeignKey, JSON, Enum as SQLEnum, Index
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from .config import Base
from models.candidate import (
    EducationLevel, ExperienceLevel, CompanySize, WorkMode,
    SkillLevel, LanguageProficiency, InterviewType, DifficultyLevel
)
from models.document import DocumentType, ProcessingStatus, EntityType
from models.question import QuestionCategory, QuestionType


class CandidateProfileORM(Base):
    """Candidate profile table"""
    __tablename__ = "candidate_profiles"

    id = Column(String(36), primary_key=True)
    
    # Personal Information (JSON field for flexibility)
    personal_info = Column(JSON, nullable=False)
    
    # Experience Information
    experience = Column(JSON, nullable=False)
    
    # Target Role Information
    target_role = Column(JSON, nullable=False)
    
    # Skills Information
    skills = Column(JSON, nullable=False)
    
    # Preferences Information
    preferences = Column(JSON, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    documents = relationship("DocumentORM", back_populates="profile", cascade="all, delete-orphan")
    question_sets = relationship("QuestionSetORM", back_populates="profile", cascade="all, delete-orphan")
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_profile_created_at', 'created_at'),
        Index('idx_profile_updated_at', 'updated_at'),
    )


class DocumentORM(Base):
    """Document table"""
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True)
    profile_id = Column(String(36), ForeignKey("candidate_profiles.id"), nullable=False)
    
    # Basic document info
    name = Column(String(255), nullable=False)
    type = Column(SQLEnum(DocumentType), nullable=False)
    size = Column(Integer, nullable=False)
    
    # Processing status
    status = Column(SQLEnum(ProcessingStatus), nullable=False, default=ProcessingStatus.PENDING)
    
    # Content (stored as JSON for flexibility)
    content = Column(JSON, nullable=True)
    document_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    processed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    profile = relationship("CandidateProfileORM", back_populates="documents")
    chunks = relationship("DocumentChunkORM", back_populates="document", cascade="all, delete-orphan")
    entities = relationship("ExtractedEntityORM", back_populates="document", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_document_profile_id', 'profile_id'),
        Index('idx_document_status', 'status'),
        Index('idx_document_type', 'type'),
        Index('idx_document_uploaded_at', 'uploaded_at'),
    )


class DocumentChunkORM(Base):
    """Document chunk table for vector storage"""
    __tablename__ = "document_chunks"

    id = Column(String(36), primary_key=True)
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False)
    
    # Chunk content
    content = Column(Text, nullable=False)
    start_index = Column(Integer, nullable=False)
    end_index = Column(Integer, nullable=False)
    
    # Metadata
    section = Column(String(200), nullable=True)
    page_number = Column(Integer, nullable=True)
    confidence = Column(Float, nullable=False)
    relevance_score = Column(Float, nullable=True)
    
    # Vector embedding (stored as JSON array)
    embedding = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    document = relationship("DocumentORM", back_populates="chunks")
    
    # Indexes
    __table_args__ = (
        Index('idx_chunk_document_id', 'document_id'),
        Index('idx_chunk_confidence', 'confidence'),
        Index('idx_chunk_relevance_score', 'relevance_score'),
    )


class ExtractedEntityORM(Base):
    """Extracted entity table"""
    __tablename__ = "extracted_entities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False)
    
    # Entity information
    type = Column(SQLEnum(EntityType), nullable=False)
    value = Column(String(500), nullable=False)
    confidence = Column(Float, nullable=False)
    start_index = Column(Integer, nullable=False)
    end_index = Column(Integer, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    document = relationship("DocumentORM", back_populates="entities")
    
    # Indexes
    __table_args__ = (
        Index('idx_entity_document_id', 'document_id'),
        Index('idx_entity_type', 'type'),
        Index('idx_entity_value', 'value'),
        Index('idx_entity_confidence', 'confidence'),
    )


class QuestionSetORM(Base):
    """Question set table"""
    __tablename__ = "question_sets"

    id = Column(String(36), primary_key=True)
    profile_id = Column(String(36), ForeignKey("candidate_profiles.id"), nullable=False)
    
    # Metadata (stored as JSON)
    question_set_metadata = Column(JSON, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    profile = relationship("CandidateProfileORM", back_populates="question_sets")
    questions = relationship("QuestionORM", back_populates="question_set", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_question_set_profile_id', 'profile_id'),
        Index('idx_question_set_created_at', 'created_at'),
    )


class QuestionORM(Base):
    """Question table"""
    __tablename__ = "questions"

    id = Column(String(36), primary_key=True)
    question_set_id = Column(String(36), ForeignKey("question_sets.id"), nullable=False)
    
    # Question details
    category = Column(SQLEnum(QuestionCategory), nullable=False)
    type = Column(SQLEnum(QuestionType), nullable=False)
    difficulty = Column(SQLEnum(DifficultyLevel), nullable=False)
    
    content = Column(Text, nullable=False)
    context = Column(Text, nullable=True)
    rationale = Column(Text, nullable=True)
    suggested_answer = Column(Text, nullable=True)
    
    time_allocation = Column(Integer, nullable=True)  # minutes
    tags = Column(JSON, nullable=True)  # Array of strings
    relevance_score = Column(Float, nullable=False)
    
    # Timestamps
    generated_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    question_set = relationship("QuestionSetORM", back_populates="questions")
    
    # Indexes
    __table_args__ = (
        Index('idx_question_set_id', 'question_set_id'),
        Index('idx_question_category', 'category'),
        Index('idx_question_difficulty', 'difficulty'),
        Index('idx_question_relevance_score', 'relevance_score'),
        Index('idx_question_generated_at', 'generated_at'),
    )


class ProfileSessionORM(Base):
    """Profile session table for partial saves"""
    __tablename__ = "profile_sessions"

    id = Column(String(36), primary_key=True)
    profile_id = Column(String(36), ForeignKey("candidate_profiles.id"), nullable=True)
    
    # Session data stored as JSON text
    data = Column(Text, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    
    # Relationships
    profile = relationship("CandidateProfileORM", foreign_keys=[profile_id])
    
    # Indexes
    __table_args__ = (
        Index('idx_session_profile_id', 'profile_id'),
        Index('idx_session_expires_at', 'expires_at'),
        Index('idx_session_created_at', 'created_at'),
    )


class SessionORM(Base):
    """General session table for user sessions"""
    __tablename__ = "sessions"

    id = Column(String(36), primary_key=True)
    
    # Session data stored as JSON text
    data = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_session_expires_at', 'expires_at'),
        Index('idx_session_created_at', 'created_at'),
    )


class ProcessingJobORM(Base):
    """Processing job tracking table"""
    __tablename__ = "processing_jobs"

    id = Column(String(36), primary_key=True)
    
    # Job details
    job_type = Column(String(50), nullable=False)  # 'document_processing', 'question_generation'
    status = Column(String(20), nullable=False)  # 'pending', 'processing', 'completed', 'failed'
    
    # Related entity IDs
    profile_id = Column(String(36), nullable=True)
    document_id = Column(String(36), nullable=True)
    question_set_id = Column(String(36), nullable=True)
    
    # Job metadata and results
    parameters = Column(JSON, nullable=True)
    result = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Progress tracking
    progress = Column(Float, default=0.0)  # 0.0 to 1.0
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Indexes
    __table_args__ = (
        Index('idx_job_type', 'job_type'),
        Index('idx_job_status', 'status'),
        Index('idx_job_profile_id', 'profile_id'),
        Index('idx_job_created_at', 'created_at'),
    )