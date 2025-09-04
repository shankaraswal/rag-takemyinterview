"""
Error handling middleware for FastAPI application
"""
import logging
import traceback
import json
from typing import Callable
from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR, HTTP_422_UNPROCESSABLE_ENTITY
from pydantic import ValidationError

# Import will be done locally to avoid circular imports
# from models.common import ErrorResponse, ValidationError as ValidationErrorModel

logger = logging.getLogger(__name__)


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """
    Middleware to handle exceptions and return consistent error responses
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        try:
            response = await call_next(request)
            
            # Handle HTTP error responses that weren't caught as exceptions
            if response.status_code >= 400:
                # Try to parse the response body to see if it's a standard FastAPI error
                if hasattr(response, 'body'):
                    try:
                        import json
                        body = response.body.decode('utf-8') if isinstance(response.body, bytes) else str(response.body)
                        error_data = json.loads(body)
                        
                        # If it's a standard FastAPI error format, convert it to our format
                        if 'detail' in error_data and isinstance(error_data['detail'], str):
                            # Create our standardized error response
                            status_messages = {
                                404: "Not Found",
                                405: "Method Not Allowed",
                                400: "Bad Request",
                                401: "Unauthorized",
                                403: "Forbidden",
                                422: "Validation Error",
                                500: "Internal Server Error"
                            }
                            
                            standardized_error = {
                                "success": False,
                                "error": status_messages.get(response.status_code, f"HTTP {response.status_code}"),
                                "message": error_data['detail'],
                                "details": {"status_code": response.status_code}
                            }
                            
                            return JSONResponse(
                                status_code=response.status_code,
                                content=standardized_error
                            )
                    except (json.JSONDecodeError, AttributeError):
                        pass
            
            return response
        except HTTPException as exc:
            return await self._handle_http_exception(request, exc)
        except ValidationError as exc:
            return await self._handle_validation_error(request, exc)
        except Exception as exc:
            return await self._handle_generic_exception(request, exc)
    
    async def _handle_http_exception(self, request: Request, exc: HTTPException) -> JSONResponse:
        """Handle FastAPI HTTP exceptions"""
        logger.warning(
            f"HTTP Exception: {exc.status_code} - {exc.detail} - "
            f"Path: {request.url.path} - Method: {request.method}"
        )
        
        # Map common HTTP status codes to user-friendly messages
        status_messages = {
            404: "Not Found",
            405: "Method Not Allowed",
            400: "Bad Request",
            401: "Unauthorized",
            403: "Forbidden",
            422: "Validation Error",
            500: "Internal Server Error"
        }
        
        error_response = {
            "success": False,
            "error": status_messages.get(exc.status_code, f"HTTP {exc.status_code}"),
            "message": str(exc.detail),
            "details": {"status_code": exc.status_code}
        }
        
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response
        )
    
    async def _handle_validation_error(self, request: Request, exc: ValidationError) -> JSONResponse:
        """Handle Pydantic validation errors"""
        logger.warning(
            f"Validation Error: {str(exc)} - "
            f"Path: {request.url.path} - Method: {request.method}"
        )
        
        validation_errors = []
        for error in exc.errors():
            validation_errors.append({
                "field": ".".join(str(loc) for loc in error["loc"]),
                "message": error["msg"],
                "code": error["type"]
            })
        
        error_response = {
            "success": False,
            "error": "Validation Error",
            "message": "Request validation failed",
            "validation_errors": validation_errors
        }
        
        return JSONResponse(
            status_code=HTTP_422_UNPROCESSABLE_ENTITY,
            content=error_response
        )
    
    async def _handle_generic_exception(self, request: Request, exc: Exception) -> JSONResponse:
        """Handle unexpected exceptions"""
        logger.error(
            f"Unhandled Exception: {type(exc).__name__}: {str(exc)} - "
            f"Path: {request.url.path} - Method: {request.method}",
            exc_info=True
        )
        
        # In production, don't expose internal error details
        from app.core.config import settings
        if settings.DEBUG:
            error_details = {
                "exception_type": type(exc).__name__,
                "traceback": traceback.format_exc()
            }
            message = str(exc)
        else:
            error_details = None
            message = "An internal server error occurred"
        
        error_response = {
            "success": False,
            "error": "Internal Server Error",
            "message": message,
            "details": error_details
        }
        
        return JSONResponse(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            content=error_response
        )


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log incoming requests and responses
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Log incoming request
        logger.info(
            f"Incoming request: {request.method} {request.url.path} - "
            f"Client: {request.client.host if request.client else 'unknown'}"
        )
        
        # Process request
        response = await call_next(request)
        
        # Log response
        logger.info(
            f"Response: {response.status_code} - "
            f"Path: {request.url.path} - Method: {request.method}"
        )
        
        return response