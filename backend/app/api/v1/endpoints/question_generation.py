"""
API endpoints for question generation service
"""
import logging
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Query
from fastapi.responses import JSONResponse
from datetime import datetime

from models.question import (
    QuestionGenerationRequest, QuestionGenerationResponse,
    QuestionSetResponse, QuestionCategory, DifficultyLevel
)
from models.candidate import CandidateProfile
from services.enhanced_question_generator import (
    EnhancedQuestionGenerationService, BatchGenerationConfig,
    GenerationProgress, GenerationStatus
)
from services.llm_client import llm_manager
from services.prompt_templates import prompt_manager
from services.rag_retrieval import RAGRetrievalService
from services.vector_database import VectorDatabase
from app.websocket.manager import connection_manager
from database.repositories.candidate import CandidateRepository
from database.connection import get_database_session

logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize services (in production, these would be dependency injected)
vector_db = VectorDatabase()
rag_service = RAGRetrievalService(vector_db)

# Configure question generation service
generation_config = BatchGenerationConfig(
    batch_size=3,
    max_concurrent_batches=2,
    quality_threshold=0.7,
    enable_progress_tracking=True,
    websocket_updates=True,
    post_processing_enabled=True,
    validation_enabled=True
)

question_service = EnhancedQuestionGenerationService(
    llm_manager=llm_manager,
    prompt_manager=prompt_manager,
    rag_service=rag_service,
    websocket_manager=connection_manager,
    config=generation_config
)


async def get_candidate_repository():
    """Dependency to get candidate repository"""
    session = await get_database_session()
    return CandidateRepository(session)


@router.post("/generate", response_model=QuestionGenerationResponse)
async def generate_questions(
    request: QuestionGenerationRequest,
    background_tasks: BackgroundTasks,
    session_id: Optional[str] = Query(None, description="WebSocket session ID for progress updates"),
    candidate_repo: CandidateRepository = Depends(get_candidate_repository)
):
    """
    Generate interview questions based on candidate profile and preferences
    
    This endpoint initiates question generation and returns immediately with a request ID.
    Progress updates are sent via WebSocket if session_id is provided.
    """
    try:
        # Validate request
        if not request.categories:
            raise HTTPException(status_code=400, detail="At least one question category is required")
        
        if request.question_count < 5 or request.question_count > 100:
            raise HTTPException(status_code=400, detail="Question count must be between 5 and 100")
        
        # Get candidate profile
        profile = await candidate_repo.get_by_id(request.profile_id)
        if not profile:
            raise HTTPException(status_code=404, detail="Candidate profile not found")
        
        # Convert to CandidateProfile model
        candidate_profile = CandidateProfile(**profile.dict())
        
        # Initialize LLM manager if not already done
        if not llm_manager.get_available_providers():
            await llm_manager.initialize_all()
        
        # Start question generation in background
        response = await question_service.generate_question_set_with_progress(
            request=request,
            profile=candidate_profile,
            session_id=session_id
        )
        
        logger.info(f"Question generation completed for profile {request.profile_id}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Question generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Question generation failed: {str(e)}")


@router.get("/progress/{request_id}", response_model=Dict[str, Any])
async def get_generation_progress(request_id: str):
    """
    Get progress status for a question generation request
    """
    try:
        progress = question_service.get_generation_progress(request_id)
        
        if not progress:
            raise HTTPException(status_code=404, detail="Generation request not found")
        
        return progress.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get generation progress: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve progress")


@router.get("/active", response_model=List[Dict[str, Any]])
async def get_active_generations():
    """
    Get all active question generation processes
    """
    try:
        active_generations = question_service.get_active_generations()
        return [progress.to_dict() for progress in active_generations]
        
    except Exception as e:
        logger.error(f"Failed to get active generations: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve active generations")


@router.delete("/cancel/{request_id}")
async def cancel_generation(request_id: str):
    """
    Cancel an active question generation process
    """
    try:
        cancelled = await question_service.cancel_generation(request_id)
        
        if not cancelled:
            raise HTTPException(status_code=404, detail="Generation request not found or already completed")
        
        return {"message": "Generation cancelled successfully", "request_id": request_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to cancel generation: {e}")
        raise HTTPException(status_code=500, detail="Failed to cancel generation")


@router.post("/batch-generate", response_model=List[QuestionGenerationResponse])
async def batch_generate_questions(
    requests: List[QuestionGenerationRequest],
    background_tasks: BackgroundTasks,
    session_id: Optional[str] = Query(None, description="WebSocket session ID for progress updates"),
    candidate_repo: CandidateRepository = Depends(get_candidate_repository)
):
    """
    Generate questions for multiple profiles in batch
    """
    try:
        if len(requests) > 10:
            raise HTTPException(status_code=400, detail="Maximum 10 requests allowed in batch")
        
        responses = []
        
        for request in requests:
            # Get candidate profile
            profile = await candidate_repo.get_by_id(request.profile_id)
            if not profile:
                logger.warning(f"Profile not found: {request.profile_id}")
                continue
            
            candidate_profile = CandidateProfile(**profile.dict())
            
            # Generate questions
            response = await question_service.generate_question_set_with_progress(
                request=request,
                profile=candidate_profile,
                session_id=session_id
            )
            
            responses.append(response)
        
        return responses
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Batch question generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Batch generation failed: {str(e)}")


@router.get("/categories", response_model=List[str])
async def get_available_categories():
    """
    Get list of available question categories
    """
    return [category.value for category in QuestionCategory]


@router.get("/difficulty-levels", response_model=List[str])
async def get_difficulty_levels():
    """
    Get list of available difficulty levels
    """
    return [level.value for level in DifficultyLevel]


@router.post("/validate-request")
async def validate_generation_request(
    request: QuestionGenerationRequest,
    candidate_repo: CandidateRepository = Depends(get_candidate_repository)
):
    """
    Validate a question generation request without executing it
    """
    try:
        # Validate basic request structure
        validation_errors = []
        
        if not request.categories:
            validation_errors.append("At least one question category is required")
        
        if request.question_count < 5 or request.question_count > 100:
            validation_errors.append("Question count must be between 5 and 100")
        
        # Validate difficulty distribution if provided
        if request.difficulty_distribution:
            total_percentage = sum(request.difficulty_distribution.values())
            if not (0.99 <= total_percentage <= 1.01):
                validation_errors.append("Difficulty distribution percentages must sum to 1.0")
        
        # Check if profile exists
        profile = await candidate_repo.get_by_id(request.profile_id)
        if not profile:
            validation_errors.append("Candidate profile not found")
        else:
            # Validate profile completeness
            if not profile.target_role or not profile.target_role.title:
                validation_errors.append("Candidate profile must have a target role")
            
            if not profile.skills or not profile.skills.technical:
                validation_errors.append("Candidate profile must have technical skills")
        
        # Check LLM availability
        available_providers = llm_manager.get_available_providers()
        if not available_providers:
            validation_errors.append("No LLM providers available")
        
        is_valid = len(validation_errors) == 0
        
        return {
            "valid": is_valid,
            "errors": validation_errors,
            "estimated_duration": request.question_count * 2,  # Rough estimate: 2 minutes per question
            "available_providers": [provider.value for provider in available_providers]
        }
        
    except Exception as e:
        logger.error(f"Request validation failed: {e}")
        raise HTTPException(status_code=500, detail="Validation failed")


@router.get("/stats", response_model=Dict[str, Any])
async def get_generation_stats():
    """
    Get statistics about question generation service
    """
    try:
        active_generations = question_service.get_active_generations()
        
        # Calculate stats
        stats = {
            "active_generations": len(active_generations),
            "available_llm_providers": [provider.value for provider in llm_manager.get_available_providers()],
            "service_config": {
                "batch_size": question_service.config.batch_size,
                "max_concurrent_batches": question_service.config.max_concurrent_batches,
                "quality_threshold": question_service.config.quality_threshold,
                "post_processing_enabled": question_service.config.post_processing_enabled,
                "validation_enabled": question_service.config.validation_enabled
            },
            "rag_stats": rag_service.get_retrieval_stats() if hasattr(rag_service, 'get_retrieval_stats') else {},
            "websocket_connections": connection_manager.get_session_count()
        }
        
        # Add generation status breakdown
        status_counts = {}
        for generation in active_generations:
            status = generation.status.value
            status_counts[status] = status_counts.get(status, 0) + 1
        
        stats["generation_status_breakdown"] = status_counts
        
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get generation stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve statistics")


@router.post("/regenerate-category")
async def regenerate_category_questions(
    profile_id: str,
    category: QuestionCategory,
    question_count: int = Query(5, ge=1, le=20),
    difficulty: Optional[DifficultyLevel] = None,
    focus_areas: Optional[List[str]] = None,
    session_id: Optional[str] = Query(None),
    candidate_repo: CandidateRepository = Depends(get_candidate_repository)
):
    """
    Regenerate questions for a specific category
    """
    try:
        # Get candidate profile
        profile = await candidate_repo.get_by_id(profile_id)
        if not profile:
            raise HTTPException(status_code=404, detail="Candidate profile not found")
        
        candidate_profile = CandidateProfile(**profile.dict())
        
        # Create focused request
        request = QuestionGenerationRequest(
            profile_id=profile_id,
            categories=[category],
            question_count=question_count,
            difficulty_distribution={difficulty: 1.0} if difficulty else None,
            focus_areas=focus_areas,
            use_documents=True,
            regenerate_existing=True
        )
        
        # Generate questions
        response = await question_service.generate_question_set_with_progress(
            request=request,
            profile=candidate_profile,
            session_id=session_id
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Category regeneration failed: {e}")
        raise HTTPException(status_code=500, detail=f"Regeneration failed: {str(e)}")


@router.get("/health")
async def health_check():
    """
    Health check endpoint for question generation service
    """
    try:
        # Check LLM availability
        llm_providers = llm_manager.get_available_providers()
        llm_healthy = len(llm_providers) > 0
        
        # Check vector database
        vector_db_healthy = True
        try:
            vector_db.get_stats()
        except Exception:
            vector_db_healthy = False
        
        # Check WebSocket manager
        websocket_healthy = connection_manager.get_session_count() >= 0
        
        overall_healthy = llm_healthy and vector_db_healthy and websocket_healthy
        
        return {
            "status": "healthy" if overall_healthy else "degraded",
            "timestamp": datetime.now().isoformat(),
            "components": {
                "llm_service": {
                    "status": "healthy" if llm_healthy else "unhealthy",
                    "providers": [provider.value for provider in llm_providers]
                },
                "vector_database": {
                    "status": "healthy" if vector_db_healthy else "unhealthy"
                },
                "websocket_manager": {
                    "status": "healthy" if websocket_healthy else "unhealthy",
                    "active_connections": connection_manager.get_session_count()
                }
            },
            "active_generations": len(question_service.get_active_generations())
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }