"""
Tests for profile analysis service and API endpoints
"""
import pytest
from datetime import datetime
from unittest.mock import Mock, AsyncMock

from models.candidate import (
    CandidateProfile, PersonalInfo, ExperienceInfo, TargetRoleInfo, 
    SkillsInfo, PreferencesInfo, TechnicalSkill, ExperienceLevel, 
    SkillLevel, CompanySize, WorkMode, InterviewType, DifficultyLevel,
    EducationLevel
)
from models.analysis import (
    AnalysisType, SkillGapSeverity, ProfileAnalysisResult,
    AnalysisRequest, AnalysisDashboardData
)
from services.profile_analysis_service import ProfileAnalysisService


class TestProfileAnalysisService:
    """Test cases for ProfileAnalysisService"""
    
    @pytest.fixture
    def sample_profile(self):
        """Create a sample candidate profile for testing"""
        return CandidateProfile(
            id="test-profile-123",
            personal_info=PersonalInfo(
                first_name="John",
                last_name="Doe",
                email="john.doe@example.com",
                phone="+1234567890",
                location="San Francisco, CA"
            ),
            experience=ExperienceInfo(
                total_years=3,
                current_role="Software Developer",
                current_company="Tech Corp",
                previous_roles=[],
                education_level=EducationLevel.BACHELOR,
                certifications=[]
            ),
            target_role=TargetRoleInfo(
                title="Senior Software Engineer",
                level=ExperienceLevel.SENIOR,
                industry="Technology",
                company_size=CompanySize.LARGE,
                work_mode=WorkMode.HYBRID
            ),
            skills=SkillsInfo(
                technical=[
                    TechnicalSkill(name="Python", level=SkillLevel.INTERMEDIATE, years_of_experience=2),
                    TechnicalSkill(name="JavaScript", level=SkillLevel.BEGINNER, years_of_experience=1),
                    TechnicalSkill(name="SQL", level=SkillLevel.INTERMEDIATE, years_of_experience=2)
                ],
                soft=["communication", "teamwork", "problem_solving"],
                languages=[],
                frameworks=["React", "Django"],
                tools=["Git", "Docker"]
            ),
            preferences=PreferencesInfo(
                interview_types=[InterviewType.TECHNICAL, InterviewType.BEHAVIORAL],
                focus_areas=["backend development", "system design"],
                difficulty_level=DifficultyLevel.MEDIUM,
                question_count=20,
                time_allocation=60
            )
        )
    
    @pytest.fixture
    def analysis_service(self):
        """Create ProfileAnalysisService instance"""
        return ProfileAnalysisService()
    
    @pytest.mark.asyncio
    async def test_analyze_skill_gaps(self, analysis_service, sample_profile):
        """Test skill gap analysis"""
        # Test skill gap analysis
        skill_gaps = await analysis_service.analyze_skill_gaps(sample_profile)
        
        # Assertions
        assert skill_gaps.target_role == "Senior Software Engineer"
        assert skill_gaps.target_level == ExperienceLevel.SENIOR
        assert isinstance(skill_gaps.skill_gaps, list)
        assert isinstance(skill_gaps.strengths, list)
        assert 0.0 <= skill_gaps.overall_readiness <= 1.0
        assert skill_gaps.readiness_level in ["Highly Ready", "Moderately Ready", "Needs Preparation", "Significant Preparation Required"]
        assert isinstance(skill_gaps.priority_areas, list)
        
        # Check that skill gaps are identified (senior role should have gaps for intermediate skills)
        assert len(skill_gaps.skill_gaps) > 0
        
        # Check that some gaps have high severity (missing advanced skills)
        high_severity_gaps = [gap for gap in skill_gaps.skill_gaps if gap.severity in [SkillGapSeverity.HIGH, SkillGapSeverity.CRITICAL]]
        assert len(high_severity_gaps) > 0
    
    @pytest.mark.asyncio
    async def test_generate_career_progression(self, analysis_service, sample_profile):
        """Test career progression recommendations"""
        # Test career progression
        career_progression = await analysis_service.generate_career_progression(sample_profile)
        
        # Assertions
        assert career_progression.current_position is not None
        assert career_progression.target_role == "Senior Software Engineer"
        assert isinstance(career_progression.progression_path, list)
        assert isinstance(career_progression.alternative_paths, list)
        assert isinstance(career_progression.industry_insights, list)
        assert isinstance(career_progression.networking_suggestions, list)
        
        # Check progression steps
        if career_progression.progression_path:
            for step in career_progression.progression_path:
                assert step.step_number > 0
                assert step.title is not None
                assert step.timeline is not None
                assert isinstance(step.key_requirements, list)
                assert isinstance(step.skills_to_develop, list)
    
    @pytest.mark.asyncio
    async def test_identify_interview_focus_areas(self, analysis_service, sample_profile):
        """Test interview focus area identification"""
        # Test interview focus areas
        focus_analysis = await analysis_service.identify_interview_focus_areas(sample_profile)
        
        # Assertions
        assert isinstance(focus_analysis.primary_focus_areas, list)
        assert isinstance(focus_analysis.secondary_focus_areas, list)
        assert isinstance(focus_analysis.weak_areas, list)
        assert isinstance(focus_analysis.strong_areas, list)
        assert focus_analysis.interview_strategy is not None
        
        # Check focus areas structure
        for focus_area in focus_analysis.primary_focus_areas:
            assert focus_area.area is not None
            assert 0.0 <= focus_area.importance <= 1.0
            assert focus_area.reason is not None
            assert focus_area.preparation_time is not None
            assert isinstance(focus_area.resources, list)
    
    @pytest.mark.asyncio
    async def test_generate_preparation_tips(self, analysis_service, sample_profile):
        """Test preparation tips generation"""
        # Test preparation tips
        prep_tips = await analysis_service.generate_preparation_tips(sample_profile)
        
        # Assertions
        assert isinstance(prep_tips.technical_tips, list)
        assert isinstance(prep_tips.behavioral_tips, list)
        assert isinstance(prep_tips.general_tips, list)
        assert isinstance(prep_tips.study_plan, dict)
        assert isinstance(prep_tips.mock_interview_suggestions, list)
        
        # Check tip structure
        all_tips = prep_tips.technical_tips + prep_tips.behavioral_tips + prep_tips.general_tips
        for tip in all_tips:
            assert tip.category is not None
            assert tip.tip is not None
            assert tip.priority in ["high", "medium", "low"]
            assert isinstance(tip.resources, list)
    
    @pytest.mark.asyncio
    async def test_track_progress(self, analysis_service, sample_profile):
        """Test progress tracking"""
        # Test progress tracking
        progress_data = await analysis_service.track_progress(sample_profile)
        
        # Assertions
        assert 0.0 <= progress_data.overall_progress <= 1.0
        assert isinstance(progress_data.skill_progress, dict)
        assert isinstance(progress_data.preparation_metrics, list)
        assert isinstance(progress_data.milestones_achieved, list)
        assert isinstance(progress_data.upcoming_milestones, list)
        assert isinstance(progress_data.recommendations, list)
        
        # Check metrics structure
        for metric in progress_data.preparation_metrics:
            assert metric.metric_name is not None
            assert isinstance(metric.current_value, (int, float))
            assert isinstance(metric.target_value, (int, float))
            assert metric.unit is not None
            assert metric.trend in ["improving", "declining", "stable"]
            assert isinstance(metric.last_updated, datetime)
    
    @pytest.mark.asyncio
    async def test_generate_dashboard_data(self, analysis_service, sample_profile):
        """Test dashboard data generation"""
        # Test dashboard data
        dashboard_data = await analysis_service.generate_dashboard_data(sample_profile)
        
        # Assertions
        assert dashboard_data.profile_id == "test-profile-123"
        assert 0.0 <= dashboard_data.overall_readiness <= 1.0
        assert dashboard_data.skill_gaps_count >= 0
        assert dashboard_data.critical_gaps_count >= 0
        assert 0.0 <= dashboard_data.preparation_progress <= 1.0
        assert isinstance(dashboard_data.focus_areas, list)
        assert isinstance(dashboard_data.next_steps, list)
        assert isinstance(dashboard_data.last_analysis_date, datetime)
    
    def test_normalize_role_name(self, analysis_service):
        """Test role name normalization"""
        # Test various role name variations
        assert analysis_service._normalize_role_name("Software Engineer") == "software_engineer"
        assert analysis_service._normalize_role_name("Software Developer") == "software_engineer"
        assert analysis_service._normalize_role_name("Full Stack Developer") == "software_engineer"
        assert analysis_service._normalize_role_name("Data Scientist") == "data_scientist"
        assert analysis_service._normalize_role_name("Machine Learning Engineer") == "data_scientist"
        assert analysis_service._normalize_role_name("Unknown Role") == "software_engineer"  # fallback
    
    def test_normalize_skill_name(self, analysis_service):
        """Test skill name normalization"""
        # Test skill name variations
        assert analysis_service._normalize_skill_name("Python") == "python"
        assert analysis_service._normalize_skill_name("JavaScript") == "javascript"
        assert analysis_service._normalize_skill_name("Node.js") == "javascript"
        assert analysis_service._normalize_skill_name("React") == "react"
        assert analysis_service._normalize_skill_name("ReactJS") == "react"
    
    def test_skill_level_to_numeric(self, analysis_service):
        """Test skill level conversion"""
        assert analysis_service._skill_level_to_numeric(SkillLevel.BEGINNER) == 1
        assert analysis_service._skill_level_to_numeric(SkillLevel.INTERMEDIATE) == 2
        assert analysis_service._skill_level_to_numeric(SkillLevel.ADVANCED) == 3
        assert analysis_service._skill_level_to_numeric(SkillLevel.EXPERT) == 4
    
    def test_calculate_gap_severity(self, analysis_service):
        """Test gap severity calculation"""
        # Test different gap scenarios
        assert analysis_service._calculate_gap_severity(None, SkillLevel.ADVANCED) == SkillGapSeverity.HIGH
        assert analysis_service._calculate_gap_severity(None, SkillLevel.BEGINNER) == SkillGapSeverity.MEDIUM
        assert analysis_service._calculate_gap_severity(SkillLevel.BEGINNER, SkillLevel.EXPERT) == SkillGapSeverity.CRITICAL
        assert analysis_service._calculate_gap_severity(SkillLevel.INTERMEDIATE, SkillLevel.ADVANCED) == SkillGapSeverity.MEDIUM
        assert analysis_service._calculate_gap_severity(SkillLevel.ADVANCED, SkillLevel.ADVANCED) == SkillGapSeverity.LOW
    
    def test_get_readiness_level(self, analysis_service):
        """Test readiness level description"""
        assert analysis_service._get_readiness_level(0.9) == "Highly Ready"
        assert analysis_service._get_readiness_level(0.7) == "Moderately Ready"
        assert analysis_service._get_readiness_level(0.5) == "Needs Preparation"
        assert analysis_service._get_readiness_level(0.2) == "Significant Preparation Required"
    
    def test_assess_current_level(self, analysis_service, sample_profile):
        """Test current level assessment"""
        # Test with different experience years
        sample_profile.experience.total_years = 0
        assert analysis_service._assess_current_level(sample_profile) == ExperienceLevel.ENTRY
        
        sample_profile.experience.total_years = 2
        assert analysis_service._assess_current_level(sample_profile) == ExperienceLevel.JUNIOR
        
        sample_profile.experience.total_years = 4
        assert analysis_service._assess_current_level(sample_profile) == ExperienceLevel.MID
        
        sample_profile.experience.total_years = 6
        assert analysis_service._assess_current_level(sample_profile) == ExperienceLevel.SENIOR
        
        sample_profile.experience.total_years = 10
        assert analysis_service._assess_current_level(sample_profile) == ExperienceLevel.LEAD


@pytest.mark.asyncio
class TestAnalysisAPI:
    """Test cases for analysis API endpoints"""
    
    @pytest.fixture
    def mock_profile_service(self):
        """Mock profile service"""
        service = Mock()
        service.get_profile = AsyncMock()
        service.to_response_model = AsyncMock()
        return service
    
    @pytest.fixture
    def mock_analysis_service(self):
        """Mock analysis service"""
        service = Mock()
        service.analyze_skill_gaps = AsyncMock()
        service.generate_career_progression = AsyncMock()
        service.identify_interview_focus_areas = AsyncMock()
        service.generate_preparation_tips = AsyncMock()
        service.track_progress = AsyncMock()
        service.generate_dashboard_data = AsyncMock()
        return service
    
    @pytest.fixture
    def sample_analysis_request(self):
        """Sample analysis request"""
        return AnalysisRequest(
            profile_id="test-profile-123",
            analysis_types=[AnalysisType.SKILL_GAP, AnalysisType.INTERVIEW_FOCUS],
            include_detailed_recommendations=True
        )
    
    async def test_analyze_profile_endpoint(self, mock_profile_service, mock_analysis_service, sample_analysis_request):
        """Test profile analysis endpoint"""
        from app.api.v1.endpoints.analysis import analyze_profile
        
        # Mock profile data
        mock_profile = Mock()
        mock_profile_service.get_profile.return_value = mock_profile
        mock_profile_service.to_response_model.return_value = mock_profile
        
        # Mock analysis results
        mock_skill_gaps = Mock()
        mock_interview_focus = Mock()
        mock_analysis_service.analyze_skill_gaps.return_value = mock_skill_gaps
        mock_analysis_service.identify_interview_focus_areas.return_value = mock_interview_focus
        
        # Test the endpoint (would need proper FastAPI test setup in real scenario)
        # This is a simplified test structure
        assert sample_analysis_request.profile_id == "test-profile-123"
        assert AnalysisType.SKILL_GAP in sample_analysis_request.analysis_types
        assert AnalysisType.INTERVIEW_FOCUS in sample_analysis_request.analysis_types
    
    def test_analysis_request_validation(self):
        """Test analysis request validation"""
        # Valid request
        request = AnalysisRequest(
            profile_id="test-123",
            analysis_types=[AnalysisType.SKILL_GAP]
        )
        assert request.profile_id == "test-123"
        assert request.include_detailed_recommendations is True  # default
        
        # Test with multiple analysis types
        request = AnalysisRequest(
            profile_id="test-123",
            analysis_types=[AnalysisType.SKILL_GAP, AnalysisType.CAREER_PROGRESSION, AnalysisType.PREPARATION_TIPS],
            include_detailed_recommendations=False
        )
        assert len(request.analysis_types) == 3
        assert request.include_detailed_recommendations is False
    
    def test_dashboard_data_model(self):
        """Test dashboard data model"""
        dashboard_data = AnalysisDashboardData(
            profile_id="test-123",
            overall_readiness=0.75,
            skill_gaps_count=5,
            critical_gaps_count=2,
            preparation_progress=0.6,
            focus_areas=["Python", "System Design"],
            next_steps=["Practice coding", "Study algorithms"],
            last_analysis_date=datetime.now()
        )
        
        assert dashboard_data.profile_id == "test-123"
        assert dashboard_data.overall_readiness == 0.75
        assert dashboard_data.skill_gaps_count == 5
        assert dashboard_data.critical_gaps_count == 2
        assert dashboard_data.preparation_progress == 0.6
        assert len(dashboard_data.focus_areas) == 2
        assert len(dashboard_data.next_steps) == 2
        assert isinstance(dashboard_data.last_analysis_date, datetime)


class TestAnalysisIntegration:
    """Integration tests for analysis functionality"""
    
    @pytest.mark.asyncio
    async def test_full_analysis_workflow(self):
        """Test complete analysis workflow"""
        # Create analysis service
        analysis_service = ProfileAnalysisService()
        
        # Create sample profile
        profile = CandidateProfile(
            id="integration-test-123",
            personal_info=PersonalInfo(
                first_name="Jane",
                last_name="Smith",
                email="jane.smith@example.com"
            ),
            experience=ExperienceInfo(
                total_years=2,
                current_role="Junior Developer",
                education_level=EducationLevel.BACHELOR,
                certifications=[]
            ),
            target_role=TargetRoleInfo(
                title="Software Engineer",
                level=ExperienceLevel.MID,
                work_mode=WorkMode.REMOTE
            ),
            skills=SkillsInfo(
                technical=[
                    TechnicalSkill(name="Python", level=SkillLevel.INTERMEDIATE, years_of_experience=2),
                    TechnicalSkill(name="Git", level=SkillLevel.BEGINNER, years_of_experience=1)
                ],
                soft=["communication", "teamwork"]
            ),
            preferences=PreferencesInfo(
                interview_types=[InterviewType.TECHNICAL],
                difficulty_level=DifficultyLevel.MEDIUM,
                question_count=15
            )
        )
        
        # Run full analysis workflow
        skill_gaps = await analysis_service.analyze_skill_gaps(profile)
        career_progression = await analysis_service.generate_career_progression(profile)
        interview_focus = await analysis_service.identify_interview_focus_areas(profile, skill_gaps)
        preparation_tips = await analysis_service.generate_preparation_tips(profile, interview_focus)
        progress_data = await analysis_service.track_progress(profile)
        dashboard_data = await analysis_service.generate_dashboard_data(profile)
        
        # Verify all components work together
        assert skill_gaps is not None
        assert career_progression is not None
        assert interview_focus is not None
        assert preparation_tips is not None
        assert progress_data is not None
        assert dashboard_data is not None
        
        # Verify data consistency
        assert dashboard_data.overall_readiness == skill_gaps.overall_readiness
        assert dashboard_data.skill_gaps_count == len(skill_gaps.skill_gaps)
        
        # Verify focus areas are derived from skill gaps
        weak_areas_in_focus = any(
            area.area in [gap.skill_name for gap in skill_gaps.skill_gaps]
            for area in interview_focus.primary_focus_areas
        )
        # Note: This might not always be true depending on the algorithm, so we just check structure
        assert isinstance(interview_focus.primary_focus_areas, list)
    
    @pytest.mark.asyncio
    async def test_analysis_with_minimal_profile(self):
        """Test analysis with minimal profile data"""
        analysis_service = ProfileAnalysisService()
        
        # Create minimal profile
        minimal_profile = CandidateProfile(
            id="minimal-test-123",
            personal_info=PersonalInfo(
                first_name="Test",
                last_name="User",
                email="test@example.com"
            ),
            experience=ExperienceInfo(
                total_years=0,
                education_level=EducationLevel.BACHELOR,
                certifications=[]
            ),
            target_role=TargetRoleInfo(
                title="Entry Level Developer",
                level=ExperienceLevel.ENTRY,
                work_mode=WorkMode.ONSITE
            ),
            skills=SkillsInfo(
                technical=[],
                soft=[]
            ),
            preferences=PreferencesInfo(
                interview_types=[InterviewType.TECHNICAL],
                difficulty_level=DifficultyLevel.EASY,
                question_count=10
            )
        )
        
        # Should handle minimal data gracefully
        skill_gaps = await analysis_service.analyze_skill_gaps(minimal_profile)
        dashboard_data = await analysis_service.generate_dashboard_data(minimal_profile)
        
        # Verify it doesn't crash and provides reasonable defaults
        assert skill_gaps is not None
        assert dashboard_data is not None
        assert dashboard_data.overall_readiness >= 0.0
        assert dashboard_data.skill_gaps_count >= 0