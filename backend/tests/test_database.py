"""
Unit tests for database operations
"""
import pytest
import tempfile
import os
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.config import Base
from database.orm_models import (
    CandidateProfileORM, DocumentORM, DocumentChunkORM,
    ExtractedEntityORM, QuestionSetORM, QuestionORM
)
from database.repositories.candidate import CandidateProfileRepository
from database.repositories.document import (
    DocumentRepository, DocumentChunkRepository, ExtractedEntityRepository
)
from database.repositories.question import QuestionSetRepository, QuestionRepository
from models.candidate import (
    CandidateProfileCreate, PersonalInfo, ExperienceInfo,
    TargetRoleInfo, SkillsInfo, PreferencesInfo,
    EducationLevel, ExperienceLevel, WorkMode, InterviewType, DifficultyLevel
)
from models.document import DocumentCreate, DocumentType, ProcessingStatus, EntityType
from models.question import QuestionCreate, QuestionCategory, QuestionType


@pytest.fixture
def test_db():
    """Create a test database"""
    # Create temporary database file
    db_fd, db_path = tempfile.mkstemp()
    database_url = f"sqlite:///{db_path}"
    
    # Create engine and session
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Create session
    db = TestingSessionLocal()
    
    yield db
    
    # Cleanup
    db.close()
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def sample_candidate_profile():
    """Create a sample candidate profile for testing"""
    return CandidateProfileCreate(
        personal_info=PersonalInfo(
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            phone="+1-555-123-4567",
            location="San Francisco, CA"
        ),
        experience=ExperienceInfo(
            total_years=5,
            current_role="Software Engineer",
            current_company="Tech Corp",
            education_level=EducationLevel.BACHELOR,
            previous_roles=[],
            certifications=["AWS Certified"]
        ),
        target_role=TargetRoleInfo(
            title="Senior Software Engineer",
            level=ExperienceLevel.SENIOR,
            work_mode=WorkMode.REMOTE
        ),
        skills=SkillsInfo(
            technical=[],
            soft=["Leadership"],
            languages=[],
            frameworks=["Django"],
            tools=["Git"]
        ),
        preferences=PreferencesInfo(
            interview_types=[InterviewType.TECHNICAL],
            difficulty_level=DifficultyLevel.MEDIUM,
            question_count=20,
            focus_areas=["Python"]
        )
    )


class TestCandidateProfileRepository:
    """Test candidate profile repository operations"""
    
    def test_create_candidate_profile(self, test_db, sample_candidate_profile):
        """Test creating a candidate profile"""
        repo = CandidateProfileRepository()
        
        # Create profile
        profile = repo.create(test_db, sample_candidate_profile)
        
        assert profile.id is not None
        assert profile.personal_info['first_name'] == "John"
        assert profile.personal_info['email'] == "john.doe@example.com"
        assert profile.created_at is not None
        assert profile.updated_at is not None
    
    def test_get_candidate_profile(self, test_db, sample_candidate_profile):
        """Test retrieving a candidate profile"""
        repo = CandidateProfileRepository()
        
        # Create profile
        created_profile = repo.create(test_db, sample_candidate_profile)
        
        # Retrieve profile
        retrieved_profile = repo.get(test_db, created_profile.id)
        
        assert retrieved_profile is not None
        assert retrieved_profile.id == created_profile.id
        assert retrieved_profile.personal_info['first_name'] == "John"
    
    def test_get_profile_by_email(self, test_db, sample_candidate_profile):
        """Test retrieving profile by email"""
        repo = CandidateProfileRepository()
        
        # Create profile
        created_profile = repo.create(test_db, sample_candidate_profile)
        
        # Retrieve by email
        retrieved_profile = repo.get_by_email(test_db, "john.doe@example.com")
        
        assert retrieved_profile is not None
        assert retrieved_profile.id == created_profile.id
    
    def test_search_profiles(self, test_db, sample_candidate_profile):
        """Test searching profiles"""
        repo = CandidateProfileRepository()
        
        # Create profile
        repo.create(test_db, sample_candidate_profile)
        
        # Search by name
        results = repo.search_profiles(test_db, search_query="John")
        assert len(results) == 1
        assert results[0].personal_info['first_name'] == "John"
        
        # Search by experience level
        results = repo.search_profiles(test_db, experience_level="senior")
        assert len(results) == 1
    
    def test_update_candidate_profile(self, test_db, sample_candidate_profile):
        """Test updating a candidate profile"""
        repo = CandidateProfileRepository()
        
        # Create profile
        profile = repo.create(test_db, sample_candidate_profile)
        
        # Update preferences
        new_preferences = {
            "interview_types": ["technical", "behavioral"],
            "difficulty_level": "hard",
            "question_count": 30,
            "focus_areas": ["Python", "System Design"]
        }
        
        updated_profile = repo.update_preferences(test_db, profile.id, new_preferences)
        
        assert updated_profile is not None
        assert updated_profile.preferences['question_count'] == 30
        assert "System Design" in updated_profile.preferences['focus_areas']
    
    def test_delete_candidate_profile(self, test_db, sample_candidate_profile):
        """Test deleting a candidate profile"""
        repo = CandidateProfileRepository()
        
        # Create profile
        profile = repo.create(test_db, sample_candidate_profile)
        profile_id = profile.id
        
        # Delete profile
        deleted_profile = repo.delete(test_db, profile_id)
        
        assert deleted_profile is not None
        assert deleted_profile.id == profile_id
        
        # Verify deletion
        retrieved_profile = repo.get(test_db, profile_id)
        assert retrieved_profile is None


class TestDocumentRepository:
    """Test document repository operations"""
    
    def test_create_document(self, test_db, sample_candidate_profile):
        """Test creating a document"""
        profile_repo = CandidateProfileRepository()
        doc_repo = DocumentRepository()
        
        # Create profile first
        profile = profile_repo.create(test_db, sample_candidate_profile)
        
        # Create document
        doc_create = DocumentCreate(
            name="resume.pdf",
            type=DocumentType.RESUME,
            size=1024
        )
        
        document = doc_repo.create(test_db, doc_create, profile_id=profile.id)
        
        assert document.id is not None
        assert document.name == "resume.pdf"
        assert document.type == DocumentType.RESUME
        assert document.profile_id == profile.id
        assert document.status == ProcessingStatus.PENDING
    
    def test_get_documents_by_profile(self, test_db, sample_candidate_profile):
        """Test retrieving documents by profile"""
        profile_repo = CandidateProfileRepository()
        doc_repo = DocumentRepository()
        
        # Create profile
        profile = profile_repo.create(test_db, sample_candidate_profile)
        
        # Create multiple documents
        for i in range(3):
            doc_create = DocumentCreate(
                name=f"document_{i}.pdf",
                type=DocumentType.RESUME,
                size=1024
            )
            doc_repo.create(test_db, doc_create, profile_id=profile.id)
        
        # Retrieve documents
        documents = doc_repo.get_by_profile(test_db, profile.id)
        
        assert len(documents) == 3
        assert all(doc.profile_id == profile.id for doc in documents)
    
    def test_update_document_status(self, test_db, sample_candidate_profile):
        """Test updating document status"""
        profile_repo = CandidateProfileRepository()
        doc_repo = DocumentRepository()
        
        # Create profile and document
        profile = profile_repo.create(test_db, sample_candidate_profile)
        doc_create = DocumentCreate(
            name="resume.pdf",
            type=DocumentType.RESUME,
            size=1024
        )
        document = doc_repo.create(test_db, doc_create, profile_id=profile.id)
        
        # Update status
        updated_doc = doc_repo.update_status(test_db, document.id, ProcessingStatus.COMPLETED)
        
        assert updated_doc is not None
        assert updated_doc.status == ProcessingStatus.COMPLETED
        assert updated_doc.processed_at is not None


class TestDocumentChunkRepository:
    """Test document chunk repository operations"""
    
    def test_create_document_chunk(self, test_db, sample_candidate_profile):
        """Test creating a document chunk"""
        profile_repo = CandidateProfileRepository()
        doc_repo = DocumentRepository()
        chunk_repo = DocumentChunkRepository()
        
        # Create profile and document
        profile = profile_repo.create(test_db, sample_candidate_profile)
        doc_create = DocumentCreate(
            name="resume.pdf",
            type=DocumentType.RESUME,
            size=1024
        )
        document = doc_repo.create(test_db, doc_create, profile_id=profile.id)
        
        # Create chunk
        chunk = chunk_repo.create_chunk(
            test_db,
            document_id=document.id,
            content="Software Engineer with 5 years of experience",
            start_index=0,
            end_index=45,
            section="Experience",
            confidence=0.95
        )
        
        assert chunk.id is not None
        assert chunk.document_id == document.id
        assert chunk.content == "Software Engineer with 5 years of experience"
        assert chunk.confidence == 0.95
    
    def test_get_chunks_by_document(self, test_db, sample_candidate_profile):
        """Test retrieving chunks by document"""
        profile_repo = CandidateProfileRepository()
        doc_repo = DocumentRepository()
        chunk_repo = DocumentChunkRepository()
        
        # Create profile and document
        profile = profile_repo.create(test_db, sample_candidate_profile)
        doc_create = DocumentCreate(
            name="resume.pdf",
            type=DocumentType.RESUME,
            size=1024
        )
        document = doc_repo.create(test_db, doc_create, profile_id=profile.id)
        
        # Create multiple chunks
        for i in range(3):
            chunk_repo.create_chunk(
                test_db,
                document_id=document.id,
                content=f"Chunk content {i}",
                start_index=i * 10,
                end_index=(i + 1) * 10,
                confidence=0.9
            )
        
        # Retrieve chunks
        chunks = chunk_repo.get_by_document(test_db, document.id)
        
        assert len(chunks) == 3
        assert all(chunk.document_id == document.id for chunk in chunks)


class TestExtractedEntityRepository:
    """Test extracted entity repository operations"""
    
    def test_create_extracted_entity(self, test_db, sample_candidate_profile):
        """Test creating an extracted entity"""
        profile_repo = CandidateProfileRepository()
        doc_repo = DocumentRepository()
        entity_repo = ExtractedEntityRepository()
        
        # Create profile and document
        profile = profile_repo.create(test_db, sample_candidate_profile)
        doc_create = DocumentCreate(
            name="resume.pdf",
            type=DocumentType.RESUME,
            size=1024
        )
        document = doc_repo.create(test_db, doc_create, profile_id=profile.id)
        
        # Create entity
        entity = entity_repo.create_entity(
            test_db,
            document_id=document.id,
            entity_type=EntityType.ROLE,
            value="Software Engineer",
            confidence=0.95,
            start_index=0,
            end_index=17
        )
        
        assert entity.id is not None
        assert entity.document_id == document.id
        assert entity.type == EntityType.ROLE
        assert entity.value == "Software Engineer"
        assert entity.confidence == 0.95
    
    def test_get_entities_by_type(self, test_db, sample_candidate_profile):
        """Test retrieving entities by type"""
        profile_repo = CandidateProfileRepository()
        doc_repo = DocumentRepository()
        entity_repo = ExtractedEntityRepository()
        
        # Create profile and document
        profile = profile_repo.create(test_db, sample_candidate_profile)
        doc_create = DocumentCreate(
            name="resume.pdf",
            type=DocumentType.RESUME,
            size=1024
        )
        document = doc_repo.create(test_db, doc_create, profile_id=profile.id)
        
        # Create entities of different types
        entity_repo.create_entity(
            test_db, document.id, EntityType.ROLE, "Software Engineer", 0.95, 0, 17
        )
        entity_repo.create_entity(
            test_db, document.id, EntityType.COMPANY, "Tech Corp", 0.90, 20, 29
        )
        entity_repo.create_entity(
            test_db, document.id, EntityType.ROLE, "Senior Developer", 0.85, 30, 46
        )
        
        # Get entities by type
        role_entities = entity_repo.get_by_type(test_db, EntityType.ROLE)
        company_entities = entity_repo.get_by_type(test_db, EntityType.COMPANY)
        
        assert len(role_entities) == 2
        assert len(company_entities) == 1
        assert all(entity.type == EntityType.ROLE for entity in role_entities)


class TestQuestionRepository:
    """Test question repository operations"""
    
    def test_create_question_set_and_questions(self, test_db, sample_candidate_profile):
        """Test creating question set and questions"""
        profile_repo = CandidateProfileRepository()
        qset_repo = QuestionSetRepository()
        question_repo = QuestionRepository()
        
        # Create profile
        profile = profile_repo.create(test_db, sample_candidate_profile)
        
        # Create question set
        metadata = {
            "total_questions": 2,
            "category_counts": {"technical_knowledge": 2},
            "average_difficulty": 2.0,
            "estimated_duration": 30,
            "focus_areas": ["Python"]
        }
        
        question_set = qset_repo.create_question_set(test_db, profile.id, metadata)
        
        assert question_set.id is not None
        assert question_set.profile_id == profile.id
        assert question_set.metadata["total_questions"] == 2
        
        # Create questions
        question_create = QuestionCreate(
            category=QuestionCategory.TECHNICAL_KNOWLEDGE,
            type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.MEDIUM,
            content="What is the difference between list and tuple in Python?",
            context="Python data structures",
            rationale="Tests basic Python knowledge",
            tags=["python", "data-structures"],
            relevance_score=0.9
        )
        
        question = question_repo.create_question(test_db, question_set.id, question_create)
        
        assert question.id is not None
        assert question.question_set_id == question_set.id
        assert question.category == QuestionCategory.TECHNICAL_KNOWLEDGE
        assert "python" in question.tags
    
    def test_search_questions(self, test_db, sample_candidate_profile):
        """Test searching questions"""
        profile_repo = CandidateProfileRepository()
        qset_repo = QuestionSetRepository()
        question_repo = QuestionRepository()
        
        # Create profile and question set
        profile = profile_repo.create(test_db, sample_candidate_profile)
        question_set = qset_repo.create_question_set(test_db, profile.id, {})
        
        # Create questions with different categories
        questions_data = [
            {
                "category": QuestionCategory.TECHNICAL_KNOWLEDGE,
                "content": "Explain Python decorators",
                "tags": ["python", "decorators"]
            },
            {
                "category": QuestionCategory.BEHAVIORAL,
                "content": "Describe a challenging project",
                "tags": ["leadership", "project-management"]
            }
        ]
        
        for q_data in questions_data:
            question_create = QuestionCreate(
                category=q_data["category"],
                type=QuestionType.OPEN_ENDED,
                difficulty=DifficultyLevel.MEDIUM,
                content=q_data["content"],
                tags=q_data["tags"],
                relevance_score=0.8
            )
            question_repo.create_question(test_db, question_set.id, question_create)
        
        # Search by category
        tech_questions = question_repo.search_questions(
            test_db,
            categories=[QuestionCategory.TECHNICAL_KNOWLEDGE]
        )
        assert len(tech_questions) == 1
        assert tech_questions[0].category == QuestionCategory.TECHNICAL_KNOWLEDGE
        
        # Search by content
        python_questions = question_repo.search_questions(
            test_db,
            search_query="Python"
        )
        assert len(python_questions) == 1
        assert "Python" in python_questions[0].content