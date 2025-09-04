"""
Integration tests for RAG retrieval system with real vector database
"""
import pytest
import tempfile
import shutil
from pathlib import Path

from services.rag_retrieval import RAGRetrievalService
from services.vector_database import VectorDatabase
from models.candidate import (
    CandidateProfile, PersonalInfo, ExperienceInfo, TargetRoleInfo, 
    SkillsInfo, PreferencesInfo, ExperienceLevel, DifficultyLevel,
    TechnicalSkill, SkillLevel, WorkMode, CompanySize, InterviewType
)
from models.document import DocumentChunk, ChunkMetadata
from models.question import QuestionCategory


@pytest.fixture
def temp_vector_db():
    """Create a temporary vector database for testing"""
    temp_dir = tempfile.mkdtemp()
    try:
        vector_db = VectorDatabase(index_path=temp_dir)
        yield vector_db
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def sample_profile():
    """Create a sample candidate profile"""
    return CandidateProfile(
        id="profile_1",
        personal_info=PersonalInfo(
            first_name="Alice",
            last_name="Johnson",
            email="alice.johnson@example.com",
            location="Seattle, WA"
        ),
        experience=ExperienceInfo(
            total_years=7,
            current_role="Senior Software Engineer",
            current_company="TechCorp",
            previous_roles=[],
            education_level="master",
            certifications=["AWS Solutions Architect", "Kubernetes Certified"]
        ),
        target_role=TargetRoleInfo(
            title="Principal Software Engineer",
            level=ExperienceLevel.PRINCIPAL,
            industry="Cloud Computing",
            company_size=CompanySize.LARGE,
            work_mode=WorkMode.REMOTE
        ),
        skills=SkillsInfo(
            technical=[
                TechnicalSkill(name="Python", level=SkillLevel.EXPERT, years_of_experience=7),
                TechnicalSkill(name="Kubernetes", level=SkillLevel.ADVANCED, years_of_experience=4),
                TechnicalSkill(name="AWS", level=SkillLevel.ADVANCED, years_of_experience=5),
                TechnicalSkill(name="Docker", level=SkillLevel.ADVANCED, years_of_experience=5)
            ],
            frameworks=["FastAPI", "Django", "React"],
            tools=["Git", "Jenkins", "Terraform", "Prometheus"]
        ),
        preferences=PreferencesInfo(
            interview_types=[InterviewType.TECHNICAL, InterviewType.SYSTEM_DESIGN],
            difficulty_level=DifficultyLevel.HARD,
            question_count=25
        )
    )


@pytest.fixture
def populated_vector_db(temp_vector_db):
    """Populate vector database with sample document chunks"""
    chunks = [
        DocumentChunk(
            id="chunk_1",
            content="Led the migration of monolithic application to microservices architecture using Kubernetes and Docker. Improved system scalability by 300% and reduced deployment time from hours to minutes.",
            start_index=0,
            end_index=150,
            metadata=ChunkMetadata(
                section="experience",
                page_number=1,
                confidence=0.95
            )
        ),
        DocumentChunk(
            id="chunk_2", 
            content="Designed and implemented CI/CD pipelines using Jenkins and AWS CodePipeline. Automated testing and deployment processes, reducing manual errors by 80%.",
            start_index=151,
            end_index=280,
            metadata=ChunkMetadata(
                section="achievements",
                page_number=1,
                confidence=0.90
            )
        ),
        DocumentChunk(
            id="chunk_3",
            content="Mentored junior developers and conducted code reviews. Established best practices for Python development and introduced automated testing frameworks.",
            start_index=281,
            end_index=400,
            metadata=ChunkMetadata(
                section="leadership",
                page_number=1,
                confidence=0.85
            )
        ),
        DocumentChunk(
            id="chunk_4",
            content="Collaborated with product managers and designers to define technical requirements. Participated in agile development processes and sprint planning.",
            start_index=401,
            end_index=520,
            metadata=ChunkMetadata(
                section="collaboration",
                page_number=2,
                confidence=0.80
            )
        ),
        DocumentChunk(
            id="chunk_5",
            content="Optimized database queries and implemented caching strategies using Redis. Improved application performance by 50% and reduced server costs.",
            start_index=521,
            end_index=640,
            metadata=ChunkMetadata(
                section="technical_achievements",
                page_number=2,
                confidence=0.92
            )
        )
    ]
    
    # Add chunks to vector database
    temp_vector_db.add_chunks_batch(chunks)
    temp_vector_db.save()
    
    return temp_vector_db


class TestRAGIntegration:
    """Integration tests for RAG retrieval system"""
    
    @pytest.mark.asyncio
    async def test_technical_question_retrieval(self, populated_vector_db, sample_profile):
        """Test retrieval for technical questions"""
        rag_service = RAGRetrievalService(populated_vector_db)
        
        contexts = await rag_service.retrieve_for_question_generation(
            profile=sample_profile,
            category=QuestionCategory.TECHNICAL_KNOWLEDGE,
            difficulty=DifficultyLevel.HARD,
            focus_areas=["Python", "Kubernetes", "microservices"],
            max_contexts=3
        )
        
        assert len(contexts) > 0
        assert len(contexts) <= 3
        
        # Should retrieve relevant technical content
        content_texts = [ctx.content for ctx in contexts]
        combined_content = " ".join(content_texts).lower()
        
        # Check for technical keywords
        technical_keywords = ["kubernetes", "microservices", "python", "docker", "ci/cd"]
        found_keywords = [kw for kw in technical_keywords if kw in combined_content]
        assert len(found_keywords) > 0
        
        # Verify scoring
        for context in contexts:
            assert 0.0 <= context.relevance_score <= 1.0
            assert 0.0 <= context.importance_score <= 1.0
            assert 0.0 <= context.diversity_score <= 1.0
            assert 0.0 <= context.final_score <= 1.0
    
    @pytest.mark.asyncio
    async def test_behavioral_question_retrieval(self, populated_vector_db, sample_profile):
        """Test retrieval for behavioral questions"""
        rag_service = RAGRetrievalService(populated_vector_db)
        
        contexts = await rag_service.retrieve_for_question_generation(
            profile=sample_profile,
            category=QuestionCategory.BEHAVIORAL,
            difficulty=DifficultyLevel.MEDIUM,
            focus_areas=["leadership", "mentoring", "collaboration"],
            max_contexts=2
        )
        
        assert len(contexts) > 0
        assert len(contexts) <= 2
        
        # Should retrieve relevant behavioral content
        content_texts = [ctx.content for ctx in contexts]
        combined_content = " ".join(content_texts).lower()
        
        # Check for behavioral keywords
        behavioral_keywords = ["mentored", "collaborated", "leadership", "team", "code reviews"]
        found_keywords = [kw for kw in behavioral_keywords if kw in combined_content]
        assert len(found_keywords) > 0
    
    @pytest.mark.asyncio
    async def test_system_design_question_retrieval(self, populated_vector_db, sample_profile):
        """Test retrieval for system design questions"""
        rag_service = RAGRetrievalService(populated_vector_db)
        
        contexts = await rag_service.retrieve_for_question_generation(
            profile=sample_profile,
            category=QuestionCategory.SYSTEM_DESIGN,
            difficulty=DifficultyLevel.HARD,
            max_contexts=3
        )
        
        assert len(contexts) > 0
        
        # Should retrieve architecture and scalability related content
        content_texts = [ctx.content for ctx in contexts]
        combined_content = " ".join(content_texts).lower()
        
        # Check for system design keywords
        design_keywords = ["architecture", "scalability", "microservices", "performance", "system"]
        found_keywords = [kw for kw in design_keywords if kw in combined_content]
        assert len(found_keywords) > 0
    
    @pytest.mark.asyncio
    async def test_experience_based_question_retrieval(self, populated_vector_db, sample_profile):
        """Test retrieval for experience-based questions"""
        rag_service = RAGRetrievalService(populated_vector_db)
        
        contexts = await rag_service.retrieve_for_question_generation(
            profile=sample_profile,
            category=QuestionCategory.EXPERIENCE_BASED,
            difficulty=DifficultyLevel.MEDIUM,
            max_contexts=4
        )
        
        assert len(contexts) > 0
        assert len(contexts) <= 4
        
        # Should retrieve experience and achievement content
        for context in contexts:
            assert len(context.content) > 0
            assert context.chunk_id.startswith("chunk_")
    
    @pytest.mark.asyncio
    async def test_difficulty_level_adaptation(self, populated_vector_db, sample_profile):
        """Test that difficulty level affects retrieval"""
        rag_service = RAGRetrievalService(populated_vector_db)
        
        # Test easy difficulty
        easy_contexts = await rag_service.retrieve_for_question_generation(
            profile=sample_profile,
            category=QuestionCategory.TECHNICAL_KNOWLEDGE,
            difficulty=DifficultyLevel.EASY,
            max_contexts=2
        )
        
        # Test hard difficulty
        hard_contexts = await rag_service.retrieve_for_question_generation(
            profile=sample_profile,
            category=QuestionCategory.TECHNICAL_KNOWLEDGE,
            difficulty=DifficultyLevel.HARD,
            max_contexts=2
        )
        
        # Both should return contexts
        assert len(easy_contexts) > 0
        assert len(hard_contexts) > 0
        
        # Contexts should have valid scores
        for contexts in [easy_contexts, hard_contexts]:
            for context in contexts:
                assert context.final_score > 0.0
    
    def test_retrieval_stats(self, populated_vector_db):
        """Test retrieval statistics"""
        rag_service = RAGRetrievalService(populated_vector_db)
        
        stats = rag_service.get_retrieval_stats()
        
        assert "vector_db_stats" in stats
        assert "category_keywords_count" in stats
        assert "experience_levels_supported" in stats
        
        # Check vector database stats
        db_stats = stats["vector_db_stats"]
        assert db_stats["total_vectors"] == 5  # We added 5 chunks
        assert db_stats["dimension"] == 384
        
        # Check category keywords
        category_stats = stats["category_keywords_count"]
        assert len(category_stats) > 0
        
        # Check experience levels
        experience_levels = stats["experience_levels_supported"]
        assert ExperienceLevel.PRINCIPAL in experience_levels
    
    @pytest.mark.asyncio
    async def test_profile_relevance_scoring(self, populated_vector_db, sample_profile):
        """Test that profile-relevant content scores higher"""
        rag_service = RAGRetrievalService(populated_vector_db)
        
        contexts = await rag_service.retrieve_for_question_generation(
            profile=sample_profile,
            category=QuestionCategory.TECHNICAL_KNOWLEDGE,
            difficulty=DifficultyLevel.MEDIUM,
            max_contexts=5
        )
        
        # Find contexts that match profile skills (Python, Kubernetes, AWS)
        profile_relevant_contexts = []
        other_contexts = []
        
        for context in contexts:
            content_lower = context.content.lower()
            if any(skill in content_lower for skill in ["python", "kubernetes", "aws", "docker"]):
                profile_relevant_contexts.append(context)
            else:
                other_contexts.append(context)
        
        # Profile-relevant contexts should generally score higher
        if profile_relevant_contexts and other_contexts:
            avg_relevant_score = sum(ctx.final_score for ctx in profile_relevant_contexts) / len(profile_relevant_contexts)
            avg_other_score = sum(ctx.final_score for ctx in other_contexts) / len(other_contexts)
            
            # Allow some tolerance since other factors also influence scoring
            assert avg_relevant_score >= avg_other_score * 0.8
    
    @pytest.mark.asyncio
    async def test_diversity_in_results(self, populated_vector_db, sample_profile):
        """Test that retrieved contexts are diverse"""
        rag_service = RAGRetrievalService(populated_vector_db)
        
        contexts = await rag_service.retrieve_for_question_generation(
            profile=sample_profile,
            category=QuestionCategory.EXPERIENCE_BASED,
            difficulty=DifficultyLevel.MEDIUM,
            max_contexts=4
        )
        
        # Check that we get different chunks (diversity)
        chunk_ids = [ctx.chunk_id for ctx in contexts]
        unique_chunks = set(chunk_ids)
        
        # Should have unique chunks (no duplicates)
        assert len(unique_chunks) == len(chunk_ids)
        
        # Check content diversity by comparing first few words
        content_starts = [ctx.content[:20] for ctx in contexts]
        unique_starts = set(content_starts)
        
        # Should have diverse content starts
        assert len(unique_starts) == len(content_starts)
    
    @pytest.mark.asyncio
    async def test_empty_database_handling(self, temp_vector_db, sample_profile):
        """Test handling of empty vector database"""
        rag_service = RAGRetrievalService(temp_vector_db)
        
        contexts = await rag_service.retrieve_for_question_generation(
            profile=sample_profile,
            category=QuestionCategory.TECHNICAL_KNOWLEDGE,
            difficulty=DifficultyLevel.MEDIUM,
            max_contexts=3
        )
        
        # Should return empty list for empty database
        assert contexts == []


if __name__ == "__main__":
    pytest.main([__file__])