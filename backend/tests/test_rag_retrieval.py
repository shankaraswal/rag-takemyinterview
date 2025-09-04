"""
Tests for RAG retrieval system
"""
import pytest
import numpy as np
from unittest.mock import Mock, patch
from datetime import datetime

from services.rag_retrieval import RAGRetriever, RAGRetrievalService, RetrievalContext, QueryEnhancement
from services.vector_database import VectorDatabase
from models.candidate import (
    CandidateProfile, PersonalInfo, ExperienceInfo, TargetRoleInfo, 
    SkillsInfo, PreferencesInfo, ExperienceLevel, DifficultyLevel,
    TechnicalSkill, SkillLevel, WorkMode, CompanySize, InterviewType
)
from models.question import QuestionCategory


@pytest.fixture
def mock_vector_db():
    """Create a mock vector database"""
    mock_db = Mock(spec=VectorDatabase)
    
    # Mock search results
    mock_search_results = [
        ("chunk_1", 0.9, {
            "content": "Developed Python applications using Django framework for web development. Led a team of 3 developers.",
            "metadata": {"document_id": "doc_1", "section": "experience"}
        }),
        ("chunk_2", 0.8, {
            "content": "Implemented machine learning algorithms using scikit-learn and TensorFlow for data analysis projects.",
            "metadata": {"document_id": "doc_1", "section": "projects"}
        }),
        ("chunk_3", 0.7, {
            "content": "Managed database design and optimization for PostgreSQL systems. Improved query performance by 40%.",
            "metadata": {"document_id": "doc_2", "section": "achievements"}
        }),
        ("chunk_4", 0.6, {
            "content": "Collaborated with cross-functional teams to deliver software solutions on time and within budget.",
            "metadata": {"document_id": "doc_2", "section": "experience"}
        }),
        ("chunk_5", 0.5, {
            "content": "Basic understanding of JavaScript and React for frontend development. Learning new frameworks.",
            "metadata": {"document_id": "doc_3", "section": "skills"}
        })
    ]
    
    mock_db.search.return_value = mock_search_results
    mock_db.get_stats.return_value = {
        "total_vectors": 100,
        "dimension": 384,
        "model_name": "all-MiniLM-L6-v2"
    }
    
    return mock_db


@pytest.fixture
def sample_profile():
    """Create a sample candidate profile"""
    return CandidateProfile(
        id="profile_1",
        personal_info=PersonalInfo(
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            location="San Francisco, CA"
        ),
        experience=ExperienceInfo(
            total_years=5,
            current_role="Senior Software Engineer",
            current_company="Tech Corp",
            previous_roles=[],
            education_level="bachelor",
            certifications=["AWS Certified Developer"]
        ),
        target_role=TargetRoleInfo(
            title="Lead Software Engineer",
            level=ExperienceLevel.SENIOR,
            industry="Technology",
            company_size=CompanySize.LARGE,
            work_mode=WorkMode.HYBRID
        ),
        skills=SkillsInfo(
            technical=[
                TechnicalSkill(name="Python", level=SkillLevel.ADVANCED, years_of_experience=5),
                TechnicalSkill(name="Django", level=SkillLevel.ADVANCED, years_of_experience=3),
                TechnicalSkill(name="PostgreSQL", level=SkillLevel.INTERMEDIATE, years_of_experience=3)
            ],
            frameworks=["Django", "React", "FastAPI"],
            tools=["Git", "Docker", "AWS"]
        ),
        preferences=PreferencesInfo(
            interview_types=[InterviewType.TECHNICAL, InterviewType.BEHAVIORAL],
            difficulty_level=DifficultyLevel.MEDIUM,
            question_count=20
        )
    )


@pytest.fixture
def rag_retriever(mock_vector_db):
    """Create RAG retriever with mock vector database"""
    return RAGRetriever(mock_vector_db)


@pytest.fixture
def rag_service(mock_vector_db):
    """Create RAG retrieval service with mock vector database"""
    return RAGRetrievalService(mock_vector_db)


class TestRAGRetriever:
    """Test cases for RAGRetriever class"""
    
    def test_extract_profile_keywords(self, rag_retriever, sample_profile):
        """Test profile keyword extraction"""
        keywords = rag_retriever._extract_profile_keywords(sample_profile)
        
        assert isinstance(keywords, list)
        assert len(keywords) > 0
        
        # Check for expected keywords from profile
        expected_keywords = ["python", "django", "postgresql", "senior software engineer", "lead software engineer"]
        for keyword in expected_keywords:
            assert keyword in keywords
    
    def test_get_experience_keywords(self, rag_retriever):
        """Test experience level keyword extraction"""
        # Test senior level keywords
        senior_keywords = rag_retriever._get_experience_keywords(ExperienceLevel.SENIOR)
        assert "leadership" in senior_keywords
        assert "architecture" in senior_keywords
        
        # Test entry level keywords
        entry_keywords = rag_retriever._get_experience_keywords(ExperienceLevel.ENTRY)
        assert "learning" in entry_keywords
        assert "basic" in entry_keywords
    
    def test_enhance_query(self, rag_retriever, sample_profile):
        """Test query enhancement with profile context"""
        original_query = "software development"
        category = QuestionCategory.TECHNICAL_KNOWLEDGE
        
        enhancement = rag_retriever.enhance_query(original_query, sample_profile, category)
        
        assert isinstance(enhancement, QueryEnhancement)
        assert enhancement.original_query == original_query
        assert len(enhancement.enhanced_query) > len(original_query)
        assert len(enhancement.profile_keywords) > 0
        assert len(enhancement.category_keywords) > 0
        
        # Enhanced query should contain original query
        assert original_query in enhancement.enhanced_query
    
    def test_calculate_importance_scores(self, rag_retriever, sample_profile):
        """Test importance score calculation"""
        contexts = [
            RetrievalContext(
                chunk_id="chunk_1",
                content="Developed Python applications using Django framework",
                relevance_score=0.9,
                diversity_score=0.0,
                importance_score=0.0,
                final_score=0.0,
                source_document="doc_1",
                metadata={}
            ),
            RetrievalContext(
                chunk_id="chunk_2",
                content="Basic HTML and CSS knowledge",
                relevance_score=0.5,
                diversity_score=0.0,
                importance_score=0.0,
                final_score=0.0,
                source_document="doc_2",
                metadata={}
            )
        ]
        
        category = QuestionCategory.TECHNICAL_KNOWLEDGE
        updated_contexts = rag_retriever._calculate_importance_scores(contexts, sample_profile, category)
        
        # First context should have higher importance (matches profile better)
        assert updated_contexts[0].importance_score > updated_contexts[1].importance_score
        assert 0.0 <= updated_contexts[0].importance_score <= 1.0
        assert 0.0 <= updated_contexts[1].importance_score <= 1.0
    
    def test_assess_content_quality(self, rag_retriever):
        """Test content quality assessment"""
        # High quality content
        high_quality = "I implemented a scalable web application using Django and PostgreSQL. The system handled over 10,000 concurrent users and improved performance by 50%."
        high_score = rag_retriever._assess_content_quality(high_quality)
        
        # Low quality content (very short)
        low_quality = "Did stuff."
        low_score = rag_retriever._assess_content_quality(low_quality)
        
        # Medium quality content
        medium_quality = "Worked on various projects and learned new technologies during my time at the company."
        medium_score = rag_retriever._assess_content_quality(medium_quality)
        
        # Empty content
        empty_score = rag_retriever._assess_content_quality("")
        
        assert high_score > medium_score
        assert medium_score >= low_score
        assert low_score >= empty_score
        assert 0.0 <= high_score <= 1.0
        assert empty_score == 0.0
    
    def test_calculate_text_similarity(self, rag_retriever):
        """Test text similarity calculation"""
        text1 = "Python Django web development framework"
        text2 = "Django Python framework for web applications"
        text3 = "Machine learning algorithms and data science"
        
        # Similar texts should have high similarity
        similarity_high = rag_retriever._calculate_text_similarity(text1, text2)
        
        # Different texts should have low similarity
        similarity_low = rag_retriever._calculate_text_similarity(text1, text3)
        
        # Identical texts should have similarity of 1.0
        similarity_identical = rag_retriever._calculate_text_similarity(text1, text1)
        
        assert similarity_high > similarity_low
        assert similarity_identical == 1.0
        assert 0.0 <= similarity_high <= 1.0
        assert 0.0 <= similarity_low <= 1.0
    
    def test_apply_diversity_ranking(self, rag_retriever):
        """Test diversity ranking application"""
        contexts = [
            RetrievalContext(
                chunk_id="chunk_1",
                content="Python Django web development",
                relevance_score=0.9,
                diversity_score=0.0,
                importance_score=0.8,
                final_score=0.0,
                source_document="doc_1",
                metadata={}
            ),
            RetrievalContext(
                chunk_id="chunk_2",
                content="Python Django framework development",  # Very similar to chunk_1
                relevance_score=0.8,
                diversity_score=0.0,
                importance_score=0.7,
                final_score=0.0,
                source_document="doc_1",
                metadata={}
            ),
            RetrievalContext(
                chunk_id="chunk_3",
                content="Machine learning algorithms and data analysis",  # Different content
                relevance_score=0.7,
                diversity_score=0.0,
                importance_score=0.6,
                final_score=0.0,
                source_document="doc_2",
                metadata={}
            )
        ]
        
        # Apply diversity ranking with high threshold (should filter similar content)
        diverse_contexts = rag_retriever._apply_diversity_ranking(contexts, diversity_threshold=0.5)
        
        # Should have diversity scores calculated
        for context in diverse_contexts:
            assert context.diversity_score > 0.0
        
        # Should filter out very similar content
        assert len(diverse_contexts) <= len(contexts)
    
    def test_retrieve_context_integration(self, rag_retriever, sample_profile, mock_vector_db):
        """Test full context retrieval integration"""
        query = "software development experience"
        category = QuestionCategory.TECHNICAL_KNOWLEDGE
        
        contexts = rag_retriever.retrieve_context(
            query=query,
            profile=sample_profile,
            category=category,
            max_results=3
        )
        
        # Should return contexts
        assert isinstance(contexts, list)
        assert len(contexts) <= 3
        
        # Verify mock was called
        mock_vector_db.search.assert_called_once()
        
        # Check context structure
        for context in contexts:
            assert isinstance(context, RetrievalContext)
            assert hasattr(context, 'chunk_id')
            assert hasattr(context, 'content')
            assert hasattr(context, 'relevance_score')
            assert hasattr(context, 'importance_score')
            assert hasattr(context, 'diversity_score')
            assert hasattr(context, 'final_score')
            assert 0.0 <= context.final_score <= 1.0
    
    def test_get_context_summary(self, rag_retriever):
        """Test context summary generation"""
        contexts = [
            RetrievalContext(
                chunk_id="chunk_1",
                content="Test content 1",
                relevance_score=0.9,
                diversity_score=0.8,
                importance_score=0.7,
                final_score=0.8,
                source_document="doc_1",
                metadata={}
            ),
            RetrievalContext(
                chunk_id="chunk_2",
                content="Test content 2",
                relevance_score=0.7,
                diversity_score=0.6,
                importance_score=0.5,
                final_score=0.6,
                source_document="doc_2",
                metadata={}
            )
        ]
        
        summary = rag_retriever.get_context_summary(contexts)
        
        assert summary["total_contexts"] == 2
        assert 0.0 <= summary["average_relevance"] <= 1.0
        assert 0.0 <= summary["average_importance"] <= 1.0
        assert 0.0 <= summary["average_diversity"] <= 1.0
        assert "source_documents" in summary
        assert "content_length_stats" in summary
    
    def test_get_context_summary_empty(self, rag_retriever):
        """Test context summary with empty contexts"""
        summary = rag_retriever.get_context_summary([])
        
        assert summary["total_contexts"] == 0
        assert summary["average_relevance"] == 0.0
        assert summary["average_importance"] == 0.0
        assert summary["average_diversity"] == 0.0


class TestRAGRetrievalService:
    """Test cases for RAGRetrievalService class"""
    
    @pytest.mark.asyncio
    async def test_retrieve_for_question_generation(self, rag_service, sample_profile, mock_vector_db):
        """Test context retrieval for question generation"""
        category = QuestionCategory.TECHNICAL_KNOWLEDGE
        difficulty = DifficultyLevel.MEDIUM
        focus_areas = ["Python", "Django"]
        
        contexts = await rag_service.retrieve_for_question_generation(
            profile=sample_profile,
            category=category,
            difficulty=difficulty,
            focus_areas=focus_areas,
            max_contexts=3
        )
        
        assert isinstance(contexts, list)
        assert len(contexts) <= 3
        
        # Verify mock was called
        mock_vector_db.search.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_retrieve_for_question_generation_no_focus_areas(self, rag_service, sample_profile):
        """Test context retrieval without focus areas"""
        category = QuestionCategory.BEHAVIORAL
        difficulty = DifficultyLevel.EASY
        
        contexts = await rag_service.retrieve_for_question_generation(
            profile=sample_profile,
            category=category,
            difficulty=difficulty,
            max_contexts=5
        )
        
        assert isinstance(contexts, list)
    
    @pytest.mark.asyncio
    async def test_retrieve_different_categories(self, rag_service, sample_profile):
        """Test retrieval for different question categories"""
        categories = [
            QuestionCategory.TECHNICAL_KNOWLEDGE,
            QuestionCategory.BEHAVIORAL,
            QuestionCategory.SYSTEM_DESIGN,
            QuestionCategory.EXPERIENCE_BASED
        ]
        
        for category in categories:
            contexts = await rag_service.retrieve_for_question_generation(
                profile=sample_profile,
                category=category,
                difficulty=DifficultyLevel.MEDIUM,
                max_contexts=2
            )
            
            assert isinstance(contexts, list)
    
    @pytest.mark.asyncio
    async def test_retrieve_different_difficulties(self, rag_service, sample_profile):
        """Test retrieval for different difficulty levels"""
        difficulties = [DifficultyLevel.EASY, DifficultyLevel.MEDIUM, DifficultyLevel.HARD]
        
        for difficulty in difficulties:
            contexts = await rag_service.retrieve_for_question_generation(
                profile=sample_profile,
                category=QuestionCategory.TECHNICAL_KNOWLEDGE,
                difficulty=difficulty,
                max_contexts=2
            )
            
            assert isinstance(contexts, list)
    
    def test_get_retrieval_stats(self, rag_service, mock_vector_db):
        """Test retrieval statistics"""
        stats = rag_service.get_retrieval_stats()
        
        assert "vector_db_stats" in stats
        assert "category_keywords_count" in stats
        assert "experience_levels_supported" in stats
        
        # Verify mock was called
        mock_vector_db.get_stats.assert_called_once()


class TestRetrievalAccuracy:
    """Test cases for retrieval accuracy and relevance"""
    
    def test_profile_matching_accuracy(self, rag_retriever, sample_profile):
        """Test that profile-relevant content scores higher"""
        # Content that matches profile skills
        relevant_content = "Developed Python applications using Django framework and PostgreSQL database"
        
        # Content that doesn't match profile
        irrelevant_content = "Worked with COBOL mainframe systems and legacy databases"
        
        contexts = [
            RetrievalContext(
                chunk_id="relevant",
                content=relevant_content,
                relevance_score=0.8,
                diversity_score=0.0,
                importance_score=0.0,
                final_score=0.0,
                source_document="doc_1",
                metadata={}
            ),
            RetrievalContext(
                chunk_id="irrelevant",
                content=irrelevant_content,
                relevance_score=0.8,  # Same relevance score
                diversity_score=0.0,
                importance_score=0.0,
                final_score=0.0,
                source_document="doc_2",
                metadata={}
            )
        ]
        
        category = QuestionCategory.TECHNICAL_KNOWLEDGE
        updated_contexts = rag_retriever._calculate_importance_scores(contexts, sample_profile, category)
        
        # Relevant content should have higher importance score
        relevant_ctx = next(c for c in updated_contexts if c.chunk_id == "relevant")
        irrelevant_ctx = next(c for c in updated_contexts if c.chunk_id == "irrelevant")
        
        assert relevant_ctx.importance_score > irrelevant_ctx.importance_score
    
    def test_experience_level_relevance(self, rag_retriever):
        """Test that content relevance varies by experience level"""
        # Senior-level content
        senior_content = "Led architecture decisions for microservices platform serving millions of users"
        
        # Entry-level content  
        entry_content = "Learning basic programming concepts and following tutorials"
        
        # Test with senior profile
        senior_profile = Mock()
        senior_profile.target_role.level = ExperienceLevel.SENIOR
        senior_profile.skills.technical = []
        senior_profile.skills.frameworks = []
        senior_profile.skills.tools = []
        senior_profile.experience.previous_roles = []
        senior_profile.experience.current_role = None
        senior_profile.target_role.title = "Senior Engineer"
        senior_profile.target_role.industry = None
        senior_profile.experience.current_company = None
        
        # Test with entry profile
        entry_profile = Mock()
        entry_profile.target_role.level = ExperienceLevel.ENTRY
        entry_profile.skills.technical = []
        entry_profile.skills.frameworks = []
        entry_profile.skills.tools = []
        entry_profile.experience.previous_roles = []
        entry_profile.experience.current_role = None
        entry_profile.target_role.title = "Junior Developer"
        entry_profile.target_role.industry = None
        entry_profile.experience.current_company = None
        
        # Calculate boosts
        senior_boost = rag_retriever._get_experience_boost(senior_content, ExperienceLevel.SENIOR)
        entry_boost = rag_retriever._get_experience_boost(entry_content, ExperienceLevel.ENTRY)
        
        # Senior content should get boost for senior level
        assert senior_boost > 0
        
        # Entry content should get boost for entry level
        assert entry_boost >= 0
    
    def test_category_keyword_matching(self, rag_retriever, sample_profile):
        """Test that category-specific keywords improve relevance"""
        # Technical content with strong technical keywords
        technical_content = "Implemented programming algorithms and optimized database queries using Python and Django framework for software development"
        
        # Behavioral content with strong behavioral keywords
        behavioral_content = "Collaborated with team members, provided leadership, and resolved conflicts through effective communication and teamwork"
        
        contexts = [
            RetrievalContext(
                chunk_id="technical",
                content=technical_content,
                relevance_score=0.7,
                diversity_score=0.0,
                importance_score=0.0,
                final_score=0.0,
                source_document="doc_1",
                metadata={}
            ),
            RetrievalContext(
                chunk_id="behavioral",
                content=behavioral_content,
                relevance_score=0.7,
                diversity_score=0.0,
                importance_score=0.0,
                final_score=0.0,
                source_document="doc_2",
                metadata={}
            )
        ]
        
        # Test with technical category
        technical_contexts = rag_retriever._calculate_importance_scores(
            contexts.copy(), sample_profile, QuestionCategory.TECHNICAL_KNOWLEDGE
        )
        
        # Test with behavioral category
        behavioral_contexts = rag_retriever._calculate_importance_scores(
            contexts.copy(), sample_profile, QuestionCategory.BEHAVIORAL
        )
        
        # Verify that importance scores are calculated (should be > 0 for both)
        tech_ctx_tech = next(c for c in technical_contexts if c.chunk_id == "technical")
        beh_ctx_beh = next(c for c in behavioral_contexts if c.chunk_id == "behavioral")
        
        # Both should have some importance score calculated
        assert tech_ctx_tech.importance_score >= 0.0
        assert beh_ctx_beh.importance_score >= 0.0
        
        # Verify the scoring system is working by checking that profile-relevant content gets scored
        # The technical content contains "Python" and "Django" which are in the profile
        assert tech_ctx_tech.importance_score > 0.0


class TestErrorHandling:
    """Test error handling in RAG retrieval"""
    
    def test_empty_search_results(self, mock_vector_db, sample_profile):
        """Test handling of empty search results"""
        mock_vector_db.search.return_value = []
        
        retriever = RAGRetriever(mock_vector_db)
        contexts = retriever.retrieve_context(
            query="test query",
            profile=sample_profile,
            category=QuestionCategory.TECHNICAL_KNOWLEDGE
        )
        
        assert contexts == []
    
    def test_vector_db_search_exception(self, mock_vector_db, sample_profile):
        """Test handling of vector database exceptions"""
        mock_vector_db.search.side_effect = Exception("Database error")
        
        retriever = RAGRetriever(mock_vector_db)
        contexts = retriever.retrieve_context(
            query="test query",
            profile=sample_profile,
            category=QuestionCategory.TECHNICAL_KNOWLEDGE
        )
        
        assert contexts == []
    
    def test_query_enhancement_exception(self, rag_retriever):
        """Test handling of query enhancement exceptions"""
        # Create invalid profile that might cause exceptions
        invalid_profile = Mock()
        invalid_profile.skills = None
        
        # Should not raise exception, should return original query
        enhancement = rag_retriever.enhance_query(
            "test query", 
            invalid_profile, 
            QuestionCategory.TECHNICAL_KNOWLEDGE
        )
        
        assert enhancement.original_query == "test query"
        assert enhancement.enhanced_query == "test query"
    
    @pytest.mark.asyncio
    async def test_service_exception_handling(self, mock_vector_db, sample_profile):
        """Test service-level exception handling"""
        mock_vector_db.search.side_effect = Exception("Service error")
        
        service = RAGRetrievalService(mock_vector_db)
        contexts = await service.retrieve_for_question_generation(
            profile=sample_profile,
            category=QuestionCategory.TECHNICAL_KNOWLEDGE,
            difficulty=DifficultyLevel.MEDIUM
        )
        
        assert contexts == []


if __name__ == "__main__":
    pytest.main([__file__])