"""
Tests for export service functionality
"""
import pytest
from datetime import datetime
from io import BytesIO
from unittest.mock import Mock, patch

from services.export_service import ExportService
from models.question import (
    Question, QuestionSet, QuestionSetMetadata, 
    QuestionCategory, QuestionType, DifficultyLevel
)
from models.candidate import (
    CandidateProfile, PersonalInfo, ExperienceInfo, TargetRoleInfo,
    SkillsInfo, PreferencesInfo, EducationLevel, ExperienceLevel,
    WorkMode, InterviewType
)


@pytest.fixture
def sample_profile():
    """Create a sample candidate profile for testing"""
    return CandidateProfile(
        id="test-profile-123",
        personal_info=PersonalInfo(
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            location="San Francisco, CA"
        ),
        experience=ExperienceInfo(
            total_years=5,
            current_role="Software Engineer",
            current_company="Tech Corp",
            previous_roles=[],
            education_level=EducationLevel.BACHELOR,
            certifications=[]
        ),
        target_role=TargetRoleInfo(
            title="Senior Software Engineer",
            level=ExperienceLevel.SENIOR,
            industry="Technology",
            work_mode=WorkMode.REMOTE
        ),
        skills=SkillsInfo(
            technical=[],
            soft=[],
            languages=[],
            frameworks=[],
            tools=[]
        ),
        preferences=PreferencesInfo(
            interview_types=[InterviewType.TECHNICAL, InterviewType.BEHAVIORAL],
            focus_areas=["Python", "System Design"],
            difficulty_level=DifficultyLevel.MEDIUM,
            question_count=20
        ),
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )


@pytest.fixture
def sample_question_set(sample_profile):
    """Create a sample question set for testing"""
    questions = [
        Question(
            id="q1",
            category=QuestionCategory.TECHNICAL_KNOWLEDGE,
            type=QuestionType.OPEN_ENDED,
            difficulty=DifficultyLevel.MEDIUM,
            content="Explain the difference between a list and a tuple in Python.",
            context="Python data structures",
            rationale="Tests understanding of basic Python data types",
            suggested_answer="Lists are mutable, tuples are immutable...",
            time_allocation=5,
            tags=["python", "data-structures"],
            relevance_score=0.9,
            generated_at=datetime.utcnow()
        ),
        Question(
            id="q2",
            category=QuestionCategory.BEHAVIORAL,
            type=QuestionType.SCENARIO,
            difficulty=DifficultyLevel.MEDIUM,
            content="Tell me about a time when you had to work with a difficult team member.",
            context="Team collaboration",
            rationale="Assesses interpersonal skills and conflict resolution",
            suggested_answer="Use STAR method to structure response...",
            time_allocation=10,
            tags=["teamwork", "conflict-resolution"],
            relevance_score=0.8,
            generated_at=datetime.utcnow()
        )
    ]
    
    metadata = QuestionSetMetadata(
        total_questions=2,
        category_counts={
            QuestionCategory.TECHNICAL_KNOWLEDGE: 1,
            QuestionCategory.BEHAVIORAL: 1
        },
        average_difficulty=2.0,
        estimated_duration=15,
        focus_areas=["Python", "Teamwork"]
    )
    
    return QuestionSet(
        id="test-question-set-123",
        profile_id=sample_profile.id,
        questions=questions,
        metadata=metadata,
        created_at=datetime.utcnow()
    )


class TestExportService:
    """Test cases for ExportService"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.export_service = ExportService()
    
    @pytest.mark.asyncio
    async def test_export_to_pdf(self, sample_question_set, sample_profile):
        """Test PDF export functionality"""
        # Test PDF export
        pdf_buffer = await self.export_service.export_to_pdf(
            question_set=sample_question_set,
            profile=sample_profile,
            include_answers=True,
            include_rationale=True
        )
        
        # Verify PDF was generated
        assert isinstance(pdf_buffer, BytesIO)
        assert pdf_buffer.getvalue()  # Should have content
        
        # Verify PDF starts with PDF header
        pdf_content = pdf_buffer.getvalue()
        assert pdf_content.startswith(b'%PDF-')
    
    @pytest.mark.asyncio
    async def test_export_to_docx(self, sample_question_set, sample_profile):
        """Test DOCX export functionality"""
        # Test DOCX export
        docx_buffer = await self.export_service.export_to_docx(
            question_set=sample_question_set,
            profile=sample_profile,
            include_answers=False,
            include_rationale=True
        )
        
        # Verify DOCX was generated
        assert isinstance(docx_buffer, BytesIO)
        assert docx_buffer.getvalue()  # Should have content
        
        # Verify DOCX has correct header (ZIP file signature)
        docx_content = docx_buffer.getvalue()
        assert docx_content.startswith(b'PK')  # ZIP file signature
    
    @pytest.mark.asyncio
    async def test_export_to_json(self, sample_question_set, sample_profile):
        """Test JSON export functionality"""
        # Test JSON export
        json_data = await self.export_service.export_to_json(
            question_set=sample_question_set,
            profile=sample_profile,
            include_metadata=True
        )
        
        # Verify JSON structure
        assert isinstance(json_data, dict)
        assert 'export_info' in json_data
        assert 'profile' in json_data
        assert 'question_set' in json_data
        assert 'statistics' in json_data
        
        # Verify export info
        export_info = json_data['export_info']
        assert export_info['format'] == 'json'
        assert export_info['version'] == '1.0'
        assert 'exported_at' in export_info
        
        # Verify profile data
        profile_data = json_data['profile']
        assert profile_data['id'] == sample_profile.id
        assert profile_data['personal_info']['name'] == "John Doe"
        assert profile_data['target_role']['title'] == "Senior Software Engineer"
        
        # Verify question set data
        question_set_data = json_data['question_set']
        assert question_set_data['id'] == sample_question_set.id
        assert len(question_set_data['questions']) == 2
        assert question_set_data['metadata']['total_questions'] == 2
        
        # Verify statistics
        stats = json_data['statistics']
        assert 'difficulty_distribution' in stats
        assert 'type_distribution' in stats
        assert 'relevance_statistics' in stats
    
    @pytest.mark.asyncio
    async def test_export_without_optional_content(self, sample_question_set, sample_profile):
        """Test export without optional content like answers and rationale"""
        # Test PDF without answers and rationale
        pdf_buffer = await self.export_service.export_to_pdf(
            question_set=sample_question_set,
            profile=sample_profile,
            include_answers=False,
            include_rationale=False
        )
        
        assert isinstance(pdf_buffer, BytesIO)
        assert pdf_buffer.getvalue()
        
        # Test JSON without metadata
        json_data = await self.export_service.export_to_json(
            question_set=sample_question_set,
            profile=sample_profile,
            include_metadata=False
        )
        
        assert isinstance(json_data, dict)
        assert 'statistics' not in json_data
    
    def test_calculate_export_statistics(self, sample_question_set):
        """Test export statistics calculation"""
        stats = self.export_service._calculate_export_statistics(sample_question_set)
        
        # Verify statistics structure
        assert 'difficulty_distribution' in stats
        assert 'type_distribution' in stats
        assert 'relevance_statistics' in stats
        assert 'tags_used' in stats
        
        # Verify difficulty distribution
        difficulty_dist = stats['difficulty_distribution']
        assert difficulty_dist['medium'] == 2  # Both questions are medium difficulty
        
        # Verify type distribution
        type_dist = stats['type_distribution']
        assert type_dist['open_ended'] == 1
        assert type_dist['scenario'] == 1
        
        # Verify relevance statistics
        relevance_stats = stats['relevance_statistics']
        assert relevance_stats['average'] == 0.85  # (0.9 + 0.8) / 2
        assert relevance_stats['minimum'] == 0.8
        assert relevance_stats['maximum'] == 0.9
        
        # Verify tags
        tags_used = stats['tags_used']
        expected_tags = {'python', 'data-structures', 'teamwork', 'conflict-resolution'}
        assert set(tags_used) == expected_tags
    
    @pytest.mark.asyncio
    async def test_export_error_handling(self, sample_profile):
        """Test error handling in export functions"""
        # Create invalid question set (empty questions)
        invalid_question_set = QuestionSet(
            id="invalid-set",
            profile_id=sample_profile.id,
            questions=[],
            metadata=QuestionSetMetadata(
                total_questions=0,
                category_counts={},
                average_difficulty=0.0,
                estimated_duration=0,
                focus_areas=[]
            ),
            created_at=datetime.utcnow()
        )
        
        # Should still work with empty question set
        pdf_buffer = await self.export_service.export_to_pdf(
            question_set=invalid_question_set,
            profile=sample_profile
        )
        
        assert isinstance(pdf_buffer, BytesIO)
        assert pdf_buffer.getvalue()
    
    def test_custom_styles_setup(self):
        """Test that custom styles are properly set up"""
        # Verify custom styles exist
        assert 'CustomTitle' in self.export_service.styles
        assert 'SectionHeader' in self.export_service.styles
        assert 'Question' in self.export_service.styles
        assert 'Answer' in self.export_service.styles
        
        # Verify style properties
        title_style = self.export_service.styles['CustomTitle']
        assert title_style.fontSize == 24
        assert title_style.spaceAfter == 30
        
        question_style = self.export_service.styles['Question']
        assert question_style.fontSize == 12
        assert question_style.leftIndent == 20


@pytest.mark.asyncio
async def test_export_service_integration():
    """Integration test for export service"""
    export_service = ExportService()
    
    # Create minimal test data
    profile = CandidateProfile(
        id="integration-test",
        personal_info=PersonalInfo(
            first_name="Test",
            last_name="User",
            email="test@example.com"
        ),
        experience=ExperienceInfo(
            total_years=3,
            education_level=EducationLevel.BACHELOR,
            previous_roles=[],
            certifications=[]
        ),
        target_role=TargetRoleInfo(
            title="Developer",
            level=ExperienceLevel.MID,
            work_mode=WorkMode.REMOTE
        ),
        skills=SkillsInfo(
            technical=[], soft=[], languages=[], frameworks=[], tools=[]
        ),
        preferences=PreferencesInfo(
            interview_types=[InterviewType.TECHNICAL],
            focus_areas=[],
            difficulty_level=DifficultyLevel.MEDIUM,
            question_count=5
        ),
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    
    question_set = QuestionSet(
        id="integration-test-set",
        profile_id=profile.id,
        questions=[
            Question(
                id="integration-q1",
                category=QuestionCategory.TECHNICAL_KNOWLEDGE,
                type=QuestionType.OPEN_ENDED,
                difficulty=DifficultyLevel.MEDIUM,
                content="What is your experience with Python?",
                relevance_score=0.8,
                tags=[],
                generated_at=datetime.utcnow()
            )
        ],
        metadata=QuestionSetMetadata(
            total_questions=1,
            category_counts={QuestionCategory.TECHNICAL_KNOWLEDGE: 1},
            average_difficulty=2.0,
            estimated_duration=5,
            focus_areas=[]
        ),
        created_at=datetime.utcnow()
    )
    
    # Test all export formats
    pdf_result = await export_service.export_to_pdf(question_set, profile)
    docx_result = await export_service.export_to_docx(question_set, profile)
    json_result = await export_service.export_to_json(question_set, profile)
    
    # Verify all exports completed successfully
    assert pdf_result.getvalue()
    assert docx_result.getvalue()
    assert isinstance(json_result, dict)
    assert json_result['question_set']['id'] == question_set.id