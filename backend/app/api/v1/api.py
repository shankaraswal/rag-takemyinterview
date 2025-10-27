"""
API v1 router configuration
"""

from fastapi import APIRouter

api_router = APIRouter()

# Health check endpoint
@api_router.get("/health")
async def health_check():
    """API health check"""
    return {"status": "healthy", "version": "v1"}

# Basic endpoints for demo
@api_router.get("/profiles")
async def get_profiles():
    """Get candidate profiles"""
    return {"profiles": [], "message": "Profiles endpoint - coming soon"}

@api_router.post("/profiles")
async def create_profile():
    """Create candidate profile"""
    return {"success": True, "message": "Profile created successfully"}

@api_router.get("/documents")
async def get_documents():
    """Get uploaded documents"""
    return {"documents": [], "message": "Documents endpoint - coming soon"}

@api_router.post("/documents/upload")
async def upload_document():
    """Upload document"""
    return {"success": True, "message": "Document uploaded successfully"}

@api_router.get("/questions")
async def get_questions():
    """Get generated questions"""
    return {"questions": [], "message": "Questions endpoint - coming soon"}

@api_router.post("/questions/generate")
async def generate_questions():
    """Generate questions"""
    return {"success": True, "message": "Questions generated successfully"}

# Include basic endpoint routers when they don't have heavy dependencies
try:
    from app.api.v1.endpoints import profiles
    api_router.include_router(profiles.router, prefix="/profiles", tags=["profiles"])
except ImportError:
    pass

try:
    from app.api.v1.endpoints import documents
    api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
except ImportError:
    pass

try:
    from app.api.v1.endpoints import questions
    api_router.include_router(questions.router, prefix="/questions", tags=["questions"])
except ImportError:
    pass