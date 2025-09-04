"""
Unit tests for Pydantic models
"""
import pytest
from datetime import datetime
from pydantic import ValidationError

from models.candidate import (
    CandidateProfile, PersonalInfo, ExperienceInfo, TargetRoleInfo,
    SkillsInfo, PreferencesInfo, PreviousRole, TechnicalSkill,
    LanguageSkill, SalaryRange, EducationLevel, ExperienceLevel,
    CompanySize, WorkMode, SkillLevel, LanguageProficiency,
    InterviewType, DifficultyLevel
)
from models.document import (
    Document, DocumentContent, DocumentChunk, ExtractedEntity,
    DocumentMetadata, ChunkMetadata, DocumentType, ProcessingStatus,
    EntityType
)
from models.question import (
    Question, QuestionSet, QuestionSetMetadata, QuestionCategory,
    QuestionType
)


class TestPersonalInfo:
    def test_valid_personal_info(self):
        """Test creating valid personal info"""
        data = {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john.doe@example.com",
            "phone": "+1-555-123-4567",
            "location": "San Francisco, CA",
            "linkedin_url": "https://linkedin.com/in/johndoe",
            "github_url": "https://github.com/johndoe"
        }
        personal_info = PersonalInfo(**data)
        assert personal_info.first_name == "John"
        assert personal_info.email == "john.doe@example.com"

    def test_invalid_email(self):
        """Test invalid email validation"""
        with pytest.raises(ValidationError) as exc_info:
            PersonalInfo(
                first_name="John",
                last_name="Doe",
                email="invalid-email"
            )
        assert "email" in str(exc_info.value)

    def test_invalid_phone(self):
        """Test invalid phone validation"""
        with pytest.raises(ValidationError):
            PersonalInfo(
                first_name="John",
                last_name="Doe",
                email="john@example.com",
                phone="123"  # Too short
            )

    def test_invalid_linkedin_url(self):
        """Test invalid LinkedIn URL validation"""
        with pytest.raises(ValidationError):
            PersonalInfo(
                first_name="John",
                last_name="Doe",
                email="john@example.com",
                linkedin_url="https://facebook.com/johndoe"
            )


class TestExperienceInfo:
    def test_valid_experience_info(self):
        """Test creating valid experience info"""
        previous_role = PreviousRole(
            title="Software Engineer",
            company="Tech Corp",
            duration="2 years",
            description="Developed web applications",
            technologies=["Python", "React", "PostgreSQL"]
        )
        
        data = {
            "total_years": 5,
            "current_role": "Senior Software Engineer",
            "current_company": "Big Tech",
            "previous_roles": [previous_role],
            "education_level": EducationLevel.BACHELOR,
            "certifications": ["AWS Certified", "Scrum Master"]
        }
        
        experience = ExperienceInfo(**data)
        assert experience.total_years == 5
        assert len(experience.previous_roles) == 1
        assert experience.previous_roles[0].title == "Software Engineer"

    def test_invalid_total_years(self):
        """Test invalid total years validation"""
        with pytest.raises(ValidationError):
            ExperienceInfo(
                total_years=-1,  # Negative years
                education_level=EducationLevel.BACHELOR
            )

        with pytest.raises(ValidationError):
            ExperienceInfo(
                total_years=100,  # Too many years
                education_level=EducationLevel.BACHELOR
            )


class TestTargetRoleInfo:
    def test_valid_target_role(self):
        """Test creating valid target role info"""
        salary_range = SalaryRange(min=80000, max=120000, currency="USD")
        
        data = {
            "title": "Senior Software Engineer",
            "level": ExperienceLevel.SENIOR,
            "industry": "Technology",
            "company_size": CompanySize.LARGE,
            "work_mode": WorkMode.REMOTE,
            "expected_salary": salary_range
        }
        
        target_role = TargetRoleInfo(**data)
        assert target_role.title == "Senior Software Engineer"
        assert target_role.expected_salary.min == 80000

    def test_invalid_salary_range(self):
        """Test invalid salary range validation"""
        with pytest.raises(ValidationError):
            SalaryRange(min=120000, max=80000, currency="USD")  # Max < Min


class TestSkillsInfo:
    def test_valid_skills_info(self):
        """Test creating valid skills info"""
        technical_skill = TechnicalSkill(
            name="Python",
            level=SkillLevel.ADVANCED,
            years_of_experience=5
        )
        
        language_skill = LanguageSkill(
            name="English",
            proficiency=LanguageProficiency.NATIVE
        )
        
        data = {
            "technical": [technical_skill],
            "soft": ["Leadership", "Communication"],
            "languages": [language_skill],
            "frameworks": ["Django", "React"],
            "tools": ["Git", "Docker"]
        }
        
        skills = SkillsInfo(**data)
        assert len(skills.technical) == 1
        assert skills.technical[0].name == "Python"
        assert "Leadership" in skills.soft


class TestPreferencesInfo:
    def test_valid_preferences(self):
        """Test creating valid preferences info"""
        data = {
            "interview_types": [InterviewType.TECHNICAL, InterviewType.BEHAVIORAL],
            "focus_areas": ["Python", "System Design"],
            "difficulty_level": DifficultyLevel.MEDIUM,
            "question_count": 25,
            "time_allocation": 60
        }
        
        preferences = PreferencesInfo(**data)
        assert len(preferences.interview_types) == 2
        assert preferences.question_count == 25

    def test_invalid_question_count(self):
        """Test invalid question count validation"""
        with pytest.raises(ValidationError):
            PreferencesInfo(
                interview_types=[InterviewType.TECHNICAL],
                difficulty_level=DifficultyLevel.MEDIUM,
                question_count=200  # Too many questions
            )


class TestCandidateProfile:
    def test_complete_candidate_profile(self):
        """Test creating a complete candidate profile"""
        personal_info = PersonalInfo(
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com"
        )
        
        experience = ExperienceInfo(
            total_years=5,
            education_level=EducationLevel.BACHELOR
        )
        
        target_role = TargetRoleInfo(
            title="Senior Software Engineer",
            level=ExperienceLevel.SENIOR,
            work_mode=WorkMode.REMOTE
        )
        
        skills = SkillsInfo()
        
        preferences = PreferencesInfo(
            interview_types=[InterviewType.TECHNICAL],
            difficulty_level=DifficultyLevel.MEDIUM,
            question_count=20
        )
        
        profile = CandidateProfile(
            personal_info=personal_info,
            experience=experience,
            target_role=target_role,
            skills=skills,
            preferences=preferences
        )
        
        assert profile.personal_info.first_name == "John"
        assert profile.experience.total_years == 5
        assert profile.target_role.title == "Senior Software Engineer"


class TestDocument:
    def test_valid_document(self):
        """Test creating valid document"""
        metadata = DocumentMetadata(
            author="John Doe",
            page_count=2,
            word_count=500
        )
        
        chunk_metadata = ChunkMetadata(
            section="Experience",
            page_number=1,
            confidence=0.95
        )
        
        chunk = DocumentChunk(
            id="chunk_1",
            content="Software Engineer with 5 years experience",
            start_index=0,
            end_index=45,
            metadata=chunk_metadata
        )
        
        entity = ExtractedEntity(
            type=EntityType.ROLE,
            value="Software Engineer",
            confidence=0.9,
            start_index=0,
            end_index=17
        )
        
        content = DocumentContent(
            raw_text="Software Engineer with 5 years experience in Python development",
            extracted_entities=[entity],
            chunks=[chunk]
        )
        
        document = Document(
            id="doc_1",
            name="resume.pdf",
            type=DocumentType.RESUME,
            size=1024,
            uploaded_at=datetime.now(),
            status=ProcessingStatus.COMPLETED,
            content=content,
            metadata=metadata
        )
        
        assert document.name == "resume.pdf"
        assert document.type == DocumentType.RESUME
        assert len(document.content.chunks) == 1

    def test_invalid_document_name(self):
        """Test invalid document name validation"""
        with pytest.raises(ValidationError):
            Document(
                id="doc_1",
                name="resume<>.pdf",  # Invalid characters
                type=DocumentType.RESUME,
                size=1024,
                uploaded_at=datetime.now(),
                status=ProcessingStatus.PENDING
            )

    def test_invalid_chunk_indices(self):
        """Test invalid chunk indices validation"""
        with pytest.raises(ValidationError):
            DocumentChunk(
                id="chunk_1",
                content="Test content",
                start_index=10,
                end_index=5,  # End before start
                metadata=ChunkMetadata(confidence=0.9)
            )


class TestQuestion:
    def test_valid_question(self):
        """Test creating valid question"""
        question = Question(
            id="q_1",
            category=QuestionCategory.TECHNICAL_KNOWLEDGE,
            type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.MEDIUM,
            content="Explain the difference between list and tuple in Python",
            context="Python data structures",
            rationale="Tests understanding of basic Python concepts",
            suggested_answer="Lists are mutable, tuples are immutable...",
            time_allocation=10,
            tags=["python", "data-structures"],
            relevance_score=0.9,
            generated_at=datetime.now()
        )
        
        assert question.category == QuestionCategory.TECHNICAL_KNOWLEDGE
        assert question.content.startswith("Explain the difference")
        assert "python" in question.tags

    def test_invalid_question_content(self):
        """Test invalid question content validation"""
        with pytest.raises(ValidationError):
            Question(
                id="q_1",
                category=QuestionCategory.TECHNICAL_KNOWLEDGE,
                type=QuestionType.OPEN_ENDED,
                difficulty=DifficultyLevel.MEDIUM,
                content="Short",  # Too short
                relevance_score=0.9,
                generated_at=datetime.now()
            )

    def test_question_set_metadata_validation(self):
        """Test question set metadata validation"""
        # Valid metadata
        metadata = QuestionSetMetadata(
            total_questions=5,
            category_counts={
                QuestionCategory.TECHNICAL_KNOWLEDGE: 3,
                QuestionCategory.BEHAVIORAL: 2
            },
            average_difficulty=2.0,
            estimated_duration=60,
            focus_areas=["Python", "Leadership"]
        )
        
        assert metadata.total_questions == 5
        assert sum(metadata.category_counts.values()) == 5

        # Invalid metadata - counts don't match total
        with pytest.raises(ValidationError):
            QuestionSetMetadata(
                total_questions=5,
                category_counts={
                    QuestionCategory.TECHNICAL_KNOWLEDGE: 2,
                    QuestionCategory.BEHAVIORAL: 2  # Sum = 4, not 5
                },
                average_difficulty=2.0,
                estimated_duration=60
            )