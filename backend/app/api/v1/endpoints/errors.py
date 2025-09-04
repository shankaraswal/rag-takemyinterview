"""
Error reporting and logging endpoints
"""
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, HTTPException, Request, BackgroundTasks
from pydantic import BaseModel, Field
import json
import os

from services.error_service import ErrorContext, classify_error

logger = logging.getLogger(__name__)

router = APIRouter()


class ErrorReport(BaseModel):
    """Error report model for frontend submissions"""
    eventId: str = Field(..., description="Unique event identifier")
    message: str = Field(..., description="Error message")
    stack: Optional[str] = Field(None, description="Error stack trace")
    componentStack: Optional[str] = Field(None, description="React component stack")
    timestamp: str = Field(..., description="Error timestamp")
    userAgent: str = Field(..., description="User agent string")
    url: str = Field(..., description="URL where error occurred")
    userId: Optional[str] = Field(None, description="User ID if available")
    category: Optional[str] = Field(None, description="Error category")
    severity: Optional[str] = Field(None, description="Error severity")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")


class ErrorSummary(BaseModel):
    """Error summary for analytics"""
    total_errors: int
    error_categories: Dict[str, int]
    error_severity: Dict[str, int]
    recent_errors: List[Dict[str, Any]]


@router.post("/report")
async def report_error(
    error_report: ErrorReport,
    request: Request,
    background_tasks: BackgroundTasks
):
    """
    Report an error from the frontend
    """
    try:
        # Extract additional context from request
        context = ErrorContext(
            user_id=error_report.userId,
            request_id=getattr(request.state, 'request_id', None),
            endpoint=error_report.url,
            method="POST",
            user_agent=error_report.userAgent,
            ip_address=request.client.host if request.client else None,
            timestamp=datetime.fromisoformat(error_report.timestamp.replace('Z', '+00:00')),
            additional_data=error_report.context or {}
        )
        
        # Create a synthetic exception for classification
        class FrontendError(Exception):
            pass
        
        synthetic_error = FrontendError(error_report.message)
        
        # Classify the error
        classified_error = classify_error(synthetic_error, context)
        
        # Log the error
        log_level = {
            'low': logging.INFO,
            'medium': logging.WARNING,
            'high': logging.ERROR,
            'critical': logging.CRITICAL
        }.get(classified_error.severity.value, logging.ERROR)
        
        logger.log(
            log_level,
            f"Frontend error reported: {error_report.eventId}",
            extra={
                'event_id': error_report.eventId,
                'error_message': error_report.message,
                'error_category': classified_error.category.value,
                'error_severity': classified_error.severity.value,
                'user_id': error_report.userId,
                'url': error_report.url,
                'user_agent': error_report.userAgent,
                'stack_trace': error_report.stack,
                'component_stack': error_report.componentStack,
            }
        )
        
        # Store error for analytics (background task)
        background_tasks.add_task(
            store_error_for_analytics,
            error_report,
            classified_error
        )
        
        return {
            "success": True,
            "event_id": error_report.eventId,
            "classification": {
                "category": classified_error.category.value,
                "severity": classified_error.severity.value,
                "code": classified_error.code
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to process error report: {e}")
        # Don't fail the error reporting - just log and return success
        return {"success": True, "event_id": error_report.eventId}


@router.get("/summary")
async def get_error_summary(
    hours: int = 24,
    user_id: Optional[str] = None
) -> ErrorSummary:
    """
    Get error summary for analytics (admin only in production)
    """
    try:
        # In development, allow access. In production, this should be admin-only
        if os.getenv('ENVIRONMENT') == 'production':
            # TODO: Add admin authentication check
            pass
        
        # Load error data from storage
        error_data = load_error_analytics(hours, user_id)
        
        return ErrorSummary(
            total_errors=error_data['total'],
            error_categories=error_data['categories'],
            error_severity=error_data['severity'],
            recent_errors=error_data['recent']
        )
        
    except Exception as e:
        logger.error(f"Failed to get error summary: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve error summary")


@router.delete("/clear")
async def clear_error_logs():
    """
    Clear error logs (admin only)
    """
    try:
        # In development, allow access. In production, this should be admin-only
        if os.getenv('ENVIRONMENT') == 'production':
            # TODO: Add admin authentication check
            pass
        
        clear_error_storage()
        
        return {"success": True, "message": "Error logs cleared"}
        
    except Exception as e:
        logger.error(f"Failed to clear error logs: {e}")
        raise HTTPException(status_code=500, detail="Failed to clear error logs")


async def store_error_for_analytics(error_report: ErrorReport, classified_error):
    """
    Store error data for analytics (background task)
    """
    try:
        error_data = {
            'event_id': error_report.eventId,
            'timestamp': error_report.timestamp,
            'message': error_report.message,
            'category': classified_error.category.value,
            'severity': classified_error.severity.value,
            'code': classified_error.code,
            'user_id': error_report.userId,
            'url': error_report.url,
            'user_agent': error_report.userAgent,
            'context': error_report.context or {}
        }
        
        # Store in file-based storage for simplicity
        # In production, this could be a database or external service
        storage_path = get_error_storage_path()
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(storage_path), exist_ok=True)
        
        # Load existing data
        existing_data = []
        if os.path.exists(storage_path):
            try:
                with open(storage_path, 'r') as f:
                    existing_data = json.load(f)
            except (json.JSONDecodeError, IOError):
                existing_data = []
        
        # Add new error
        existing_data.append(error_data)
        
        # Keep only last 1000 errors to prevent unbounded growth
        if len(existing_data) > 1000:
            existing_data = existing_data[-1000:]
        
        # Save back to file
        with open(storage_path, 'w') as f:
            json.dump(existing_data, f, indent=2)
            
    except Exception as e:
        logger.error(f"Failed to store error for analytics: {e}")
        # Don't raise - this is a background task


def load_error_analytics(hours: int = 24, user_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Load error analytics data
    """
    try:
        storage_path = get_error_storage_path()
        
        if not os.path.exists(storage_path):
            return {
                'total': 0,
                'categories': {},
                'severity': {},
                'recent': []
            }
        
        with open(storage_path, 'r') as f:
            all_errors = json.load(f)
        
        # Filter by time window
        cutoff_time = datetime.utcnow().timestamp() - (hours * 3600)
        recent_errors = []
        
        for error in all_errors:
            try:
                error_time = datetime.fromisoformat(error['timestamp'].replace('Z', '+00:00')).timestamp()
                if error_time >= cutoff_time:
                    if user_id is None or error.get('user_id') == user_id:
                        recent_errors.append(error)
            except (ValueError, KeyError):
                continue
        
        # Calculate statistics
        categories = {}
        severity = {}
        
        for error in recent_errors:
            cat = error.get('category', 'unknown')
            sev = error.get('severity', 'unknown')
            
            categories[cat] = categories.get(cat, 0) + 1
            severity[sev] = severity.get(sev, 0) + 1
        
        # Get recent errors (last 10)
        recent_list = sorted(recent_errors, key=lambda x: x['timestamp'], reverse=True)[:10]
        
        return {
            'total': len(recent_errors),
            'categories': categories,
            'severity': severity,
            'recent': recent_list
        }
        
    except Exception as e:
        logger.error(f"Failed to load error analytics: {e}")
        return {
            'total': 0,
            'categories': {},
            'severity': {},
            'recent': []
        }


def clear_error_storage():
    """
    Clear error storage
    """
    try:
        storage_path = get_error_storage_path()
        if os.path.exists(storage_path):
            os.remove(storage_path)
    except Exception as e:
        logger.error(f"Failed to clear error storage: {e}")
        raise


def get_error_storage_path() -> str:
    """
    Get the path for error storage file
    """
    data_dir = os.getenv('DATA_DIR', 'data')
    return os.path.join(data_dir, 'error_logs', 'frontend_errors.json')