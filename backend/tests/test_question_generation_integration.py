"""
Integration tests for question generation service
"""
import pytest
import asyncio
import uuid
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch
from typing import List, Dict, Any

from models.candidate import (
    CandidateProfile, PersonalInfo, ExperienceInfo, TargetRoleInfo, 
    SkillsInfo, PreferencesInfo, ExperienceLevel, DifficultyLevel,
    TechnicalSkill, SkillLevel, InterviewType, WorkMode, EducationLevel
)
from models.question import (
    QuestionCategory, QuestionGenerationRequest, Question, QuestionType
)
from services.enhanced_question_generator import (
    EnhancedQuestionGenerationService, BatchGenerationConfig, 
    GenerationStatus, GenerationProgress
)
from services.question_generator import QuestionGenerator, QuestionGenerationConfig
from services.llm_client import LLMClientManager, LLMResponse, LLMProvider
from services.prompt_templates import PromptTemplateManager
from services.rag_retrieval import RAGRetrievalService, RetrievalContext
from app.websocket.manager import ConnectionManager


@pytest.fixture
def sample_candidate_profile():
    """Create a sample candidate profile for testing"""
    return CandidateProfile(
        id=str(uuid.uuid4()),
        personal_info=PersonalInfo(
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            phone="+1234567890",
            location="San Francisco, CA"
        ),
        experience=ExperienceInfo(
            total_years=5,
            current_role="Senior Software Engineer",
            current_company="Tech Corp",
            previous_roles=[],
            education_level=EducationLevel.BACHELOR,
            certifications=["AWS Certified Developer"]
        ),
        target_role=TargetRoleInfo(
            title="Staff Software Engineer",
            level=ExperienceLevel.SENIOR,
            industry="Technology",
            work_mode=WorkMode.REMOTE
        ),
        skills=SkillsInfo(
            technical=[
                TechnicalSkill(name="Python", level=SkillLevel.ADVANCED, years_of_experience=5),
                TechnicalSkill(name="JavaScript", level=SkillLevel.INTERMEDIATE, years_of_experience=3),
                TechnicalSkill(name="React", level=SkillLevel.INTERMEDIATE, years_of_experience=2)
            ],
            frameworks=["Django", "FastAPI", "React"],
            tools=["Docker", "Kubernetes", "AWS"],
            soft=["Leadership", "Communication", "Problem Solving"]
        ),
        preferences=PreferencesInfo(
            interview_types=[InterviewType.TECHNICAL, InterviewType.BEHAVIORAL],
            focus_areas=["System Design", "Leadership"],
            difficulty_level=DifficultyLevel.MEDIUM,
            question_count=20
        ),
        created_at=datetime.now(),
        updated_at=datetime.now()
    )


@pytest.fixture
def sample_generation_request():
    """Create a sample question generation request"""
    return QuestionGenerationRequest(
        profile_id=str(uuid.uuid4()),
        categories=[
            QuestionCategory.TECHNICAL_KNOWLEDGE,
            QuestionCategory.BEHAVIORAL,
            QuestionCategory.SYSTEM_DESIGN
        ],
        question_count=15,
        difficulty_distribution={
            DifficultyLevel.EASY: 0.2,
            DifficultyLevel.MEDIUM: 0.6,
            DifficultyLevel.HARD: 0.2
        },
        focus_areas=["Python", "System Architecture", "Team Leadership"],
        use_documents=True
    )


@pytest.fixture
def mock_llm_manager():
    """Create a mock LLM manager"""
    manager = Mock(spec=LLMClientManager)
    
    # Mock successful response
    success_response = LLMResponse(
        content="""What are the key principles of microservices architecture and how would you implement service discovery in a distributed system?
        
        Rationale: This question assesses the candidate's understanding of distributed systems architecture, which is crucial for a Staff Software Engineer role.
        
        Answer Approach: The candidate should discuss service independence, API gateways, service discovery mechanisms like Consul or Eureka, and considerations for fault tolerance and scalability.""",
        provider="openai",
        model="gpt-3.5-turbo",
        processing_time=2.5,
        success=True
    )
    
    manager.generate_with_fallback = AsyncMock(return_value=success_response)
    manager.get_available_providers.return_value = [LLMProvider.OPENAI]
    
    return manager


@pytest.fixture
def mock_rag_service():
    """Create a mock RAG retrieval service"""
    service = Mock(spec=RAGRetrievalService)
    
    # Mock retrieval contexts
    mock_contexts = [
        RetrievalContext(
            chunk_id="chunk_1",
            content="Worked on microservices architecture using Python and Docker. Implemented service discovery with Consul and load balancing with NGINX.",
            relevance_score=0.85,
            diversity_score=0.7,
            importance_score=0.8,
            final_score=0.8,
            source_document="resume.pdf",
            metadata={"document_type": "resume"}
        ),
        RetrievalContext(
            chunk_id="chunk_2",
            content="Led a team of 5 engineers in migrating monolithic application to microservices. Reduced deployment time by 60% and improved system reliability.",
            relevance_score=0.9,
            diversity_score=0.8,
            importance_score=0.85,
            final_score=0.85,
            source_document="cover_letter.pdf",
            metadata={"document_type": "cover_letter"}
        )
    ]
    
    service.retrieve_for_question_generation = AsyncMock(return_value=mock_contexts)
    
    return service


@pytest.fixture
def mock_websocket_manager():
    """Create a mock WebSocket manager"""
    manager = Mock(spec=ConnectionManager)
    manager.send_message = AsyncMock(return_value=True)
    return manager


@pytest.fixture
def enhanced_question_service(mock_llm_manager, mock_rag_service, mock_websocket_manager):
    """Create enhanced question generation service with mocks"""
    prompt_manager = PromptTemplateManager()
    
    config = BatchGenerationConfig(
        batch_size=2,
        max_concurrent_batches=1,
        quality_threshold=0.7,
        enable_progress_tracking=True,
        websocket_updates=True,
        post_processing_enabled=True,
        validation_enabled=True
    )
    
    return EnhancedQuestionGenerationService(
        llm_manager=mock_llm_manager,
        prompt_manager=prompt_manager,
        rag_service=mock_rag_service,
        websocket_manager=mock_websocket_manager,
        config=config
    )


class TestQuestionGenerationIntegration:
    """Integration tests for question generation service"""
    
    @pytest.mark.asyncio
    async def test_complete_question_generation_flow(self, enhanced_question_service, sample_candidate_profile, sample_generation_request):
        """Test complete question generation flow"""
        
        # Execute question generation
        response = await enhanced_question_service.generate_question_set_with_progress(
            request=sample_generation_request,
            profile=sample_candidate_profile,
            session_id="test_session_123"
        )
        
        # Verify response
        assert response.status == "completed"
        assert response.profile_id == sample_generation_request.profile_id
        assert response.generated_count > 0
        assert response.processing_time > 0
        assert response.question_set_id is not None
        
        # Verify LLM was called
        enhanced_question_service.llm_manager.generate_with_fallback.assert_called()
        
        # Verify RAG service was used
        enhanced_question_service.rag_service.retrieve_for_question_generation.assert_called()
        
        # Verify WebSocket updates were sent
        enhanced_question_service.websocket_manager.send_message.assert_called()
    
    @pytest.mark.asyncio
    async def test_progress_tracking(self, enhanced_question_service, sample_candidate_profile, sample_generation_request):
        """Test progress tracking functionality"""
        
        progress_updates = []
        
        def progress_callback(progress: GenerationProgress):
            progress_updates.append(progress.to_dict())
        
        # Execute with progress callback
        response = await enhanced_question_service.generate_question_set_with_progress(
            request=sample_generation_request,
            profile=sample_candidate_profile,
            session_id="test_session_123",
            progress_callback=progress_callback
        )
        
        # Verify progress updates
        assert len(progress_updates) > 0
        
        # Check progress sequence
        statuses = [update["status"] for update in progress_updates]
        assert GenerationStatus.PENDING.value in statuses
        assert GenerationStatus.INITIALIZING.value in statuses
        assert GenerationStatus.GENERATING_QUESTIONS.value in statuses
        assert GenerationStatus.COMPLETED.value in statuses
        
        # Verify final progress
        final_progress = progress_updates[-1]
        assert final_progress["status"] == GenerationStatus.COMPLETED.value
        assert final_progress["progress_percentage"] == 100.0
        assert final_progress["questions_generated"] > 0
    
    @pytest.mark.asyncio
    async def test_batch_processing(self, enhanced_question_service, sample_candidate_profile):
        """Test batch processing of questions"""
        
        # Create request with many questions
        large_request = QuestionGenerationRequest(
            profile_id=str(uuid.uuid4()),
            categories=[QuestionCategory.TECHNICAL_KNOWLEDGE, QuestionCategory.BEHAVIORAL],
            question_count=10,
            use_documents=True
        )
        
        response = await enhanced_question_service.generate_question_set_with_progress(
            request=large_request,
            profile=sample_candidate_profile
        )
        
        # Verify successful batch processing
        assert response.status == "completed"
        assert response.generated_count > 0
        
        # Verify multiple LLM calls were made (batched)
        call_count = enhanced_question_service.llm_manager.generate_with_fallback.call_count
        assert call_count >= 2  # Should be multiple calls for batching
    
    @pytest.mark.asyncio
    async def test_error_handling(self, enhanced_question_service, sample_candidate_profile, sample_generation_request):
        """Test error handling in question generation"""
        
        # Mock LLM failure
        error_response = LLMResponse(
            content="",
            provider="openai",
            model="gpt-3.5-turbo",
            processing_time=1.0,
            success=False,
            error_message="API rate limit exceeded"
        )
        
        enhanced_question_service.llm_manager.generate_with_fallback.return_value = error_response
        
        response = await enhanced_question_service.generate_question_set_with_progress(
            request=sample_generation_request,
            profile=sample_candidate_profile
        )
        
        # Should handle errors gracefully
        assert response.status in ["completed", "failed"]  # May complete with fewer questions or fail
        assert response.processing_time > 0
    
    @pytest.mark.asyncio
    async def test_websocket_progress_updates(self, enhanced_question_service, sample_candidate_profile, sample_generation_request):
        """Test WebSocket progress updates"""
        
        session_id = "test_session_websocket"
        
        response = await enhanced_question_service.generate_question_set_with_progress(
            request=sample_generation_request,
            profile=sample_candidate_profile,
            session_id=session_id
        )
        
        # Verify WebSocket messages were sent
        websocket_calls = enhanced_question_service.websocket_manager.send_message.call_args_list
        assert len(websocket_calls) > 0
        
        # Verify message format
        for call in websocket_calls:
            args, kwargs = call
            session_id_arg, message_type, data = args
            
            assert session_id_arg == session_id
            assert message_type == "question_generation_progress"
            assert isinstance(data, dict)
            assert "status" in data
            assert "progress_percentage" in data
    
    @pytest.mark.asyncio
    async def test_category_distribution(self, enhanced_question_service, sample_candidate_profile):
        """Test question distribution across categories"""
        
        request = QuestionGenerationRequest(
            profile_id=str(uuid.uuid4()),
            categories=[
                QuestionCategory.TECHNICAL_KNOWLEDGE,
                QuestionCategory.BEHAVIORAL,
                QuestionCategory.SYSTEM_DESIGN
            ],
            question_count=12,  # Should distribute evenly: 4 per category
            use_documents=True
        )
        
        # Mock question generation to track categories
        original_generate = enhanced_question_service.question_generator.generate_question
        generated_categories = []
        
        async def mock_generate(profile, category, difficulty, focus_area=None):
            generated_categories.append(category)
            # Create a mock question
            question = Question(
                id=str(uuid.uuid4()),
                category=category,
                type=QuestionType.OPEN_ENDED,
                difficulty=difficulty,
                content=f"Sample {category.value} question",
                rationale="Sample rationale",
                time_allocation=15,
                tags=[category.value],
                relevance_score=0.8,
                generated_at=datetime.now()
            )
            from services.question_generator import GenerationResult
            return GenerationResult(success=True, question=question)
        
        enhanced_question_service.question_generator.generate_question = mock_generate
        
        response = await enhanced_question_service.generate_question_set_with_progress(
            request=request,
            profile=sample_candidate_profile
        )
        
        # Verify categories were distributed
        category_counts = {}
        for category in generated_categories:
            category_counts[category] = category_counts.get(category, 0) + 1
        
        # Should have questions from all requested categories
        for category in request.categories:
            assert category in category_counts
            assert category_counts[category] > 0
    
    @pytest.mark.asyncio
    async def test_difficulty_distribution(self, enhanced_question_service, sample_candidate_profile):
        """Test difficulty distribution in generated questions"""
        
        request = QuestionGenerationRequest(
            profile_id=str(uuid.uuid4()),
            categories=[QuestionCategory.TECHNICAL_KNOWLEDGE],
            question_count=10,
            difficulty_distribution={
                DifficultyLevel.EASY: 0.3,
                DifficultyLevel.MEDIUM: 0.5,
                DifficultyLevel.HARD: 0.2
            },
            use_documents=True
        )
        
        # Mock question generation to track difficulties
        generated_difficulties = []
        
        async def mock_generate(profile, category, difficulty, focus_area=None):
            generated_difficulties.append(difficulty)
            question = Question(
                id=str(uuid.uuid4()),
                category=category,
                type=QuestionType.OPEN_ENDED,
                difficulty=difficulty,
                content=f"Sample {difficulty.value} question",
                rationale="Sample rationale",
                time_allocation=15,
                tags=[difficulty.value],
                relevance_score=0.8,
                generated_at=datetime.now()
            )
            from services.question_generator import GenerationResult
            return GenerationResult(success=True, question=question)
        
        enhanced_question_service.question_generator.generate_question = mock_generate
        
        response = await enhanced_question_service.generate_question_set_with_progress(
            request=request,
            profile=sample_candidate_profile
        )
        
        # Verify difficulty distribution
        difficulty_counts = {}
        for difficulty in generated_difficulties:
            difficulty_counts[difficulty] = difficulty_counts.get(difficulty, 0) + 1
        
        # Should have questions at different difficulty levels
        assert len(difficulty_counts) > 1
        
        # Easy questions should be most common (30%)
        if DifficultyLevel.EASY in difficulty_counts:
            assert difficulty_counts[DifficultyLevel.EASY] >= 2
    
    @pytest.mark.asyncio
    async def test_post_processing(self, enhanced_question_service, sample_candidate_profile, sample_generation_request):
        """Test post-processing functionality"""
        
        # Enable post-processing
        enhanced_question_service.config.post_processing_enabled = True
        
        response = await enhanced_question_service.generate_question_set_with_progress(
            request=sample_generation_request,
            profile=sample_candidate_profile
        )
        
        # Verify post-processing was called
        # This is verified by checking that LLM was called multiple times
        # (once for generation, additional times for post-processing)
        call_count = enhanced_question_service.llm_manager.generate_with_fallback.call_count
        assert call_count > len(sample_generation_request.categories)
    
    @pytest.mark.asyncio
    async def test_rag_context_integration(self, enhanced_question_service, sample_candidate_profile, sample_generation_request):
        """Test RAG context integration"""
        
        response = await enhanced_question_service.generate_question_set_with_progress(
            request=sample_generation_request,
            profile=sample_candidate_profile
        )
        
        # Verify RAG service was called for each category
        rag_calls = enhanced_question_service.rag_service.retrieve_for_question_generation.call_args_list
        assert len(rag_calls) >= len(sample_generation_request.categories)
        
        # Verify context was retrieved for correct categories
        called_categories = []
        for call in rag_calls:
            args, kwargs = call
            called_categories.append(kwargs.get('category') or args[1])
        
        for category in sample_generation_request.categories:
            assert category in called_categories
    
    @pytest.mark.asyncio
    async def test_generation_cancellation(self, enhanced_question_service, sample_candidate_profile, sample_generation_request):
        """Test generation cancellation"""
        
        # Start generation
        generation_task = asyncio.create_task(
            enhanced_question_service.generate_question_set_with_progress(
                request=sample_generation_request,
                profile=sample_candidate_profile
            )
        )
        
        # Wait a bit then cancel
        await asyncio.sleep(0.1)
        
        # Get active generations
        active_generations = enhanced_question_service.get_active_generations()
        assert len(active_generations) > 0
        
        # Cancel the first active generation
        request_id = active_generations[0].request_id
        cancelled = await enhanced_question_service.cancel_generation(request_id)
        assert cancelled
        
        # Verify it's no longer active
        remaining_generations = enhanced_question_service.get_active_generations()
        remaining_ids = [gen.request_id for gen in remaining_generations]
        assert request_id not in remaining_ids
        
        # Clean up
        generation_task.cancel()
        try:
            await generation_task
        except asyncio.CancelledError:
            pass


class TestQuestionGenerationPerformance:
    """Performance tests for question generation"""
    
    @pytest.mark.asyncio
    async def test_generation_performance(self, enhanced_question_service, sample_candidate_profile):
        """Test generation performance with timing"""
        
        request = QuestionGenerationRequest(
            profile_id=str(uuid.uuid4()),
            categories=[QuestionCategory.TECHNICAL_KNOWLEDGE],
            question_count=5,
            use_documents=True
        )
        
        start_time = datetime.now()
        
        response = await enhanced_question_service.generate_question_set_with_progress(
            request=request,
            profile=sample_candidate_profile
        )
        
        end_time = datetime.now()
        total_time = (end_time - start_time).total_seconds()
        
        # Verify reasonable performance (should complete within 30 seconds for 5 questions)
        assert total_time < 30.0
        assert response.processing_time > 0
        assert response.processing_time <= total_time
    
    @pytest.mark.asyncio
    async def test_concurrent_generations(self, enhanced_question_service, sample_candidate_profile):
        """Test concurrent question generations"""
        
        # Create multiple requests
        requests = []
        for i in range(3):
            request = QuestionGenerationRequest(
                profile_id=str(uuid.uuid4()),
                categories=[QuestionCategory.TECHNICAL_KNOWLEDGE],
                question_count=3,
                use_documents=True
            )
            requests.append(request)
        
        # Execute concurrently
        tasks = [
            enhanced_question_service.generate_question_set_with_progress(
                request=request,
                profile=sample_candidate_profile
            )
            for request in requests
        ]
        
        responses = await asyncio.gather(*tasks)
        
        # Verify all completed successfully
        for response in responses:
            assert response.status == "completed"
            assert response.generated_count > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])