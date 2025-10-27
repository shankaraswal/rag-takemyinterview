"""
RAG Interview Preparation Application - FastAPI Backend
"""

import logging
from fastapi import FastAPI, WebSocket, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import uvicorn

from app.core.config import settings
from app.api.v1.api import api_router
from app.middleware.error_handler import ErrorHandlerMiddleware, RequestLoggingMiddleware
from app.websocket.endpoints import websocket_endpoint, get_connection_status

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# Create FastAPI application
app = FastAPI(
    title="RAG Interview Prep API",
    description="Backend API for RAG-based Interview Preparation Application",
    version="0.1.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# Add custom exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Convert validation errors to JSON-serializable format
    errors = []
    for error in exc.errors():
        error_dict = {
            "loc": error.get("loc", []),
            "msg": error.get("msg", ""),
            "type": error.get("type", ""),
        }
        # Handle input field if it exists and is serializable
        if "input" in error:
            try:
                # Try to serialize the input
                import json
                json.dumps(error["input"])
                error_dict["input"] = error["input"]
            except (TypeError, ValueError):
                # If input is not serializable, convert to string
                error_dict["input"] = str(error["input"])
        
        # Handle ctx field if it exists
        if "ctx" in error and error["ctx"]:
            error_dict["ctx"] = {}
            for key, value in error["ctx"].items():
                try:
                    import json
                    json.dumps(value)
                    error_dict["ctx"][key] = value
                except (TypeError, ValueError):
                    error_dict["ctx"][key] = str(value)
        
        errors.append(error_dict)
    
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": "Validation Error",
            "message": "Request validation failed",
            "validation_errors": errors
        }
    )

@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={
            "success": False,
            "error": "Not Found",
            "message": "The requested resource was not found",
            "details": {"status_code": 404}
        }
    )

@app.exception_handler(405)
async def method_not_allowed_handler(request, exc):
    return JSONResponse(
        status_code=405,
        content={
            "success": False,
            "error": "Method Not Allowed",
            "message": "The requested method is not allowed for this resource",
            "details": {"status_code": 405}
        }
    )

# Add middleware (order matters!)
app.add_middleware(ErrorHandlerMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix="/api/v1")

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_route(websocket: WebSocket, session_id: str, user_id: str = None):
    """WebSocket endpoint for real-time communication"""
    await websocket_endpoint(websocket, session_id, user_id)


@app.get("/")
async def root():
    """Root endpoint for health check"""
    return {
        "message": "RAG Interview Preparation API",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.get("/ws/status")
async def websocket_status():
    """Get WebSocket connection status"""
    return await get_connection_status()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info" if settings.DEBUG else "warning",
    )