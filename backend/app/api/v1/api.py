"""
API v1 router configuration
"""

from fastapi import APIRouter
from app.api.v1.endpoints import profiles, documents, questions, question_generation, export, sessions, analysis, errors

api_router = APIRouter()

# Health check endpoint
@api_router.get("/health")
async def health_check():
    """API health check"""
    return {"status": "healthy", "version": "v1"}

# Include endpoint routers
api_router.include_router(profiles.router, prefix="/profiles", tags=["profiles"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(questions.router, prefix="/questions", tags=["questions"])
api_router.include_router(question_generation.router, prefix="/question-generation", tags=["question-generation"])
api_router.include_router(export.router, prefix="/export", tags=["export"])
api_router.include_router(sessions.router, prefix="/sessions", tags=["sessions"])
api_router.include_router(analysis.router, prefix="/analysis", tags=["analysis"])
api_router.include_router(errors.router, prefix="/errors", tags=["errors"])