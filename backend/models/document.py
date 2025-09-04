"""
Pydantic models for document processing and storage
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class DocumentType(str, Enum):
    RESUME = "resume"
    COVER_LETTER = "cover_letter"
    PORTFOLIO = "portfolio"
    TRANSCRIPT = "transcript"
    CERTIFICATE = "certificate"
    OTHER = "other"


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class EntityType(str, Enum):
    COMPANY = "company"
    ROLE = "role"
    TECHNOLOGY = "technology"
    SKILL = "skill"
    DATE = "date"
    LOCATION = "location"
    EDUCATION = "education"


class ExtractedEntity(BaseModel):
    type: EntityType
    value: str = Field(..., min_length=1, max_length=500)
    confidence: float = Field(..., ge=0.0, le=1.0)
    start_index: int = Field(..., ge=0)
    end_index: int = Field(..., ge=0)

    @field_validator('end_index')
    @classmethod
    def validate_indices(cls, v, info):
        if info.data.get('start_index') is not None and v <= info.data['start_index']:
            raise ValueError('end_index must be greater than start_index')
        return v


class ChunkMetadata(BaseModel):
    section: Optional[str] = Field(None, max_length=200)
    page_number: Optional[int] = Field(None, ge=1)
    confidence: float = Field(..., ge=0.0, le=1.0)
    relevance_score: Optional[float] = Field(None, ge=0.0, le=1.0)


class DocumentChunk(BaseModel):
    id: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1, max_length=10000)
    start_index: int = Field(..., ge=0)
    end_index: int = Field(..., ge=0)
    metadata: ChunkMetadata
    embedding: Optional[List[float]] = None

    @field_validator('end_index')
    @classmethod
    def validate_indices(cls, v, info):
        if info.data.get('start_index') is not None and v <= info.data['start_index']:
            raise ValueError('end_index must be greater than start_index')
        return v

    @field_validator('embedding')
    @classmethod
    def validate_embedding(cls, v):
        if v is not None and len(v) == 0:
            raise ValueError('Embedding cannot be empty if provided')
        return v


class DocumentMetadata(BaseModel):
    author: Optional[str] = Field(None, max_length=200)
    created_date: Optional[datetime] = None
    modified_date: Optional[datetime] = None
    page_count: Optional[int] = Field(None, ge=1)
    word_count: Optional[int] = Field(None, ge=0)
    language: Optional[str] = Field(None, max_length=10)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class DocumentContent(BaseModel):
    raw_text: str = Field(..., min_length=1)
    extracted_entities: List[ExtractedEntity] = Field(default_factory=list)
    chunks: List[DocumentChunk] = Field(default_factory=list)
    summary: Optional[str] = Field(None, max_length=2000)

    @field_validator('raw_text')
    @classmethod
    def validate_raw_text(cls, v):
        if len(v.strip()) == 0:
            raise ValueError('Raw text cannot be empty or whitespace only')
        return v.strip()


class Document(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=255)
    type: DocumentType
    size: int = Field(..., ge=0)
    uploaded_at: datetime
    processed_at: Optional[datetime] = None
    status: ProcessingStatus
    content: Optional[DocumentContent] = None
    metadata: Optional[DocumentMetadata] = None

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        # Basic filename validation
        invalid_chars = ['<', '>', ':', '"', '|', '?', '*']
        if any(char in v for char in invalid_chars):
            raise ValueError('Document name contains invalid characters')
        return v


class DocumentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    type: DocumentType
    size: int = Field(..., ge=0, le=50 * 1024 * 1024)  # 50MB max

    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        invalid_chars = ['<', '>', ':', '"', '|', '?', '*']
        if any(char in v for char in invalid_chars):
            raise ValueError('Document name contains invalid characters')
        return v


class DocumentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    type: Optional[DocumentType] = None
    status: Optional[ProcessingStatus] = None
    content: Optional[DocumentContent] = None
    metadata: Optional[DocumentMetadata] = None

    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        if v is not None:
            invalid_chars = ['<', '>', ':', '"', '|', '?', '*']
            if any(char in v for char in invalid_chars):
                raise ValueError('Document name contains invalid characters')
        return v


class DocumentResponse(BaseModel):
    id: str
    name: str
    type: DocumentType
    size: int
    uploaded_at: datetime
    processed_at: Optional[datetime]
    status: ProcessingStatus
    content: Optional[DocumentContent]
    metadata: Optional[DocumentMetadata]

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class DocumentProcessingRequest(BaseModel):
    document_id: str = Field(..., min_length=1)
    extract_entities: bool = True
    generate_chunks: bool = True
    chunk_size: int = Field(500, ge=100, le=2000)
    chunk_overlap: int = Field(50, ge=0, le=500)
    generate_summary: bool = False

    @field_validator('chunk_overlap')
    @classmethod
    def validate_chunk_overlap(cls, v, info):
        if info.data.get('chunk_size') is not None and v >= info.data['chunk_size']:
            raise ValueError('chunk_overlap must be less than chunk_size')
        return v


class DocumentProcessingResponse(BaseModel):
    document_id: str
    status: ProcessingStatus
    message: Optional[str] = None
    processing_time: Optional[float] = None  # seconds
    entities_count: Optional[int] = None
    chunks_count: Optional[int] = None

    class Config:
        use_enum_values = True


class DocumentSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    document_ids: Optional[List[str]] = None
    entity_types: Optional[List[EntityType]] = None
    max_results: int = Field(10, ge=1, le=100)
    min_confidence: float = Field(0.0, ge=0.0, le=1.0)

    @field_validator('query')
    @classmethod
    def validate_query(cls, v):
        return v.strip()


class DocumentSearchResult(BaseModel):
    document_id: str
    document_name: str
    chunk_id: str
    content: str
    relevance_score: float
    metadata: ChunkMetadata

    class Config:
        use_enum_values = True