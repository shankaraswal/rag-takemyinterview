"""
Common Pydantic models for API responses and shared functionality
"""
from typing import Generic, TypeVar, List, Optional, Any, Dict
from pydantic import BaseModel, Field

T = TypeVar('T')


class ApiResponse(BaseModel, Generic[T]):
    """Generic API response wrapper"""
    success: bool
    data: Optional[T] = None
    error: Optional[str] = None
    message: Optional[str] = None

    class Config:
        arbitrary_types_allowed = True


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response"""
    items: List[T]
    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1, le=100)
    total_pages: int = Field(..., ge=0)

    class Config:
        arbitrary_types_allowed = True


class ValidationError(BaseModel):
    """Validation error details"""
    field: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)
    code: Optional[str] = None


class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = False
    error: str = Field(..., min_length=1)
    message: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    validation_errors: Optional[List[ValidationError]] = None


class SuccessResponse(BaseModel):
    """Simple success response"""
    success: bool = True
    message: str = Field(..., min_length=1)
    data: Optional[Dict[str, Any]] = None


class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str = Field(..., pattern=r'^(healthy|unhealthy)$')
    timestamp: str
    version: Optional[str] = None
    uptime: Optional[float] = None  # seconds
    database: Optional[str] = None
    services: Optional[Dict[str, str]] = None


class FileUploadResponse(BaseModel):
    """File upload response"""
    success: bool
    file_id: Optional[str] = None
    filename: str
    size: int = Field(..., ge=0)
    content_type: Optional[str] = None
    message: Optional[str] = None


class ProcessingStatusResponse(BaseModel):
    """Processing status response"""
    id: str = Field(..., min_length=1)
    status: str = Field(..., pattern=r'^(pending|processing|completed|failed)$')
    progress: Optional[float] = Field(None, ge=0.0, le=1.0)
    message: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None


class BulkOperationResponse(BaseModel):
    """Bulk operation response"""
    total_items: int = Field(..., ge=0)
    successful: int = Field(..., ge=0)
    failed: int = Field(..., ge=0)
    errors: List[ValidationError] = Field(default_factory=list)
    message: str


class SearchRequest(BaseModel):
    """Generic search request"""
    query: str = Field(..., min_length=1, max_length=500)
    filters: Optional[Dict[str, Any]] = None
    sort_by: Optional[str] = None
    sort_order: Optional[str] = Field(None, pattern=r'^(asc|desc)$')
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)

    class Config:
        extra = "forbid"


class ExportRequest(BaseModel):
    """Export request model"""
    format: str = Field(..., pattern=r'^(pdf|docx|json|csv)$')
    include_metadata: bool = True
    filters: Optional[Dict[str, Any]] = None
    template: Optional[str] = None


class ExportResponse(BaseModel):
    """Export response model"""
    success: bool
    download_url: Optional[str] = None
    file_id: Optional[str] = None
    filename: str
    format: str
    size: Optional[int] = None
    expires_at: Optional[str] = None
    message: Optional[str] = None


class WebSocketMessage(BaseModel):
    """WebSocket message model"""
    type: str = Field(..., min_length=1)
    data: Optional[Dict[str, Any]] = None
    timestamp: str
    session_id: Optional[str] = None


class SystemInfo(BaseModel):
    """System information model"""
    version: str
    environment: str
    python_version: str
    database_status: str
    cache_status: Optional[str] = None
    storage_status: str
    memory_usage: Optional[Dict[str, Any]] = None
    disk_usage: Optional[Dict[str, Any]] = None