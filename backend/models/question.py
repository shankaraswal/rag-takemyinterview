"""
Pydantic models for question generation and management
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, field_validator

from .candidate import DifficultyLevel


class QuestionCategory(str, Enum):
    TECHNICAL_KNOWLEDGE = "technical_knowledge"
    PROBLEM_SOLVING = "problem_solving"
    SYSTEM_DESIGN = "system_design"
    BEHAVIORAL = "behavioral"
    EXPERIENCE_BASED = "experience_based"
    SITUATIONAL = "situational"
    COMPANY_SPECIFIC = "company_specific"


class QuestionType(str, Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    OPEN_ENDED = "open_ended"
    CODING = "coding"
    SCENARIO = "scenario"
    TECHNICAL_DEEP_DIVE = "technical_deep_dive"


class Question(BaseModel):
    id: str = Field(..., min_length=1)
    category: QuestionCategory
    type: QuestionType
    difficulty: DifficultyLevel
    content: str = Field(..., min_length=10, max_length=2000)
    context: Optional[str] = Field(None, max_length=1000)
    rationale: Optional[str] = Field(None, max_length=1000)
    suggested_answer: Optional[str] = Field(None, max_length=2000)
    time_allocation: Optional[int] = Field(None, ge=1, le=120)  # minutes
    tags: List[str] = Field(default_factory=list)
    relevance_score: float = Field(..., ge=0.0, le=1.0)
    generated_at: datetime

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    @field_validator('tags')
    @classmethod
    def validate_tags(cls, v):
        return [tag.strip().lower() for tag in v if tag.strip()]

    @field_validator('content')
    @classmethod
    def validate_content(cls, v):
        if len(v.strip()) < 10:
            raise ValueError('Question content must be at least 10 characters')
        return v.strip()


class QuestionSetMetadata(BaseModel):
    total_questions: int = Field(..., ge=0)
    category_counts: Dict[QuestionCategory, int] = Field(default_factory=dict)
    average_difficulty: float = Field(..., ge=0.0, le=3.0)
    estimated_duration: int = Field(..., ge=0)  # minutes
    focus_areas: List[str] = Field(default_factory=list)

    @field_validator('category_counts')
    @classmethod
    def validate_category_counts(cls, v, info):
        total = sum(v.values())
        if info.data.get('total_questions') is not None and total != info.data['total_questions']:
            raise ValueError('Sum of category counts must equal total_questions')
        return v

    @field_validator('focus_areas')
    @classmethod
    def validate_focus_areas(cls, v):
        return [area.strip() for area in v if area.strip()]


class QuestionSet(BaseModel):
    id: str = Field(..., min_length=1)
    profile_id: str = Field(..., min_length=1)
    questions: List[Question] = Field(default_factory=list)
    metadata: QuestionSetMetadata
    created_at: datetime

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

    @field_validator('questions')
    @classmethod
    def validate_questions_count(cls, v, info):
        if info.data.get('metadata') is not None:
            expected_count = info.data['metadata'].total_questions
            if len(v) != expected_count:
                raise ValueError(f'Number of questions ({len(v)}) must match metadata total_questions ({expected_count})')
        return v


class QuestionGenerationRequest(BaseModel):
    profile_id: str = Field(..., min_length=1)
    categories: List[QuestionCategory] = Field(..., min_items=1)
    question_count: int = Field(..., ge=5, le=100)
    difficulty_distribution: Optional[Dict[DifficultyLevel, float]] = None
    focus_areas: Optional[List[str]] = None
    use_documents: bool = True
    regenerate_existing: bool = False

    @field_validator('difficulty_distribution')
    @classmethod
    def validate_difficulty_distribution(cls, v):
        if v is not None:
            total = sum(v.values())
            if not (0.99 <= total <= 1.01):  # Allow for small floating point errors
                raise ValueError('Difficulty distribution percentages must sum to 1.0')
            for level, percentage in v.items():
                if not (0.0 <= percentage <= 1.0):
                    raise ValueError('Each difficulty percentage must be between 0.0 and 1.0')
        return v

    @field_validator('focus_areas')
    @classmethod
    def validate_focus_areas(cls, v):
        if v is not None:
            return [area.strip() for area in v if area.strip()]
        return v


class QuestionGenerationResponse(BaseModel):
    request_id: str
    profile_id: str
    status: str = Field(..., pattern=r'^(pending|processing|completed|failed)$')
    message: Optional[str] = None
    question_set_id: Optional[str] = None
    generated_count: Optional[int] = None
    processing_time: Optional[float] = None  # seconds
    created_at: datetime

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class QuestionCreate(BaseModel):
    category: QuestionCategory
    type: QuestionType
    difficulty: DifficultyLevel
    content: str = Field(..., min_length=10, max_length=2000)
    context: Optional[str] = Field(None, max_length=1000)
    rationale: Optional[str] = Field(None, max_length=1000)
    suggested_answer: Optional[str] = Field(None, max_length=2000)
    time_allocation: Optional[int] = Field(None, ge=1, le=120)
    tags: List[str] = Field(default_factory=list)
    relevance_score: float = Field(1.0, ge=0.0, le=1.0)

    @field_validator('tags')
    @classmethod
    def validate_tags(cls, v):
        return [tag.strip().lower() for tag in v if tag.strip()]

    @field_validator('content')
    @classmethod
    def validate_content(cls, v):
        return v.strip()


class QuestionUpdate(BaseModel):
    category: Optional[QuestionCategory] = None
    type: Optional[QuestionType] = None
    difficulty: Optional[DifficultyLevel] = None
    content: Optional[str] = Field(None, min_length=10, max_length=2000)
    context: Optional[str] = Field(None, max_length=1000)
    rationale: Optional[str] = Field(None, max_length=1000)
    suggested_answer: Optional[str] = Field(None, max_length=2000)
    time_allocation: Optional[int] = Field(None, ge=1, le=120)
    tags: Optional[List[str]] = None
    relevance_score: Optional[float] = Field(None, ge=0.0, le=1.0)

    @field_validator('tags')
    @classmethod
    def validate_tags(cls, v):
        if v is not None:
            return [tag.strip().lower() for tag in v if tag.strip()]
        return v

    @field_validator('content')
    @classmethod
    def validate_content(cls, v):
        if v is not None:
            return v.strip()
        return v


class QuestionResponse(BaseModel):
    id: str
    category: QuestionCategory
    type: QuestionType
    difficulty: DifficultyLevel
    content: str
    context: Optional[str]
    rationale: Optional[str]
    suggested_answer: Optional[str]
    time_allocation: Optional[int]
    tags: List[str]
    relevance_score: float
    generated_at: datetime

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class QuestionSetResponse(BaseModel):
    id: str
    profile_id: str
    questions: List[QuestionResponse]
    metadata: QuestionSetMetadata
    created_at: datetime

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class QuestionFilterRequest(BaseModel):
    categories: Optional[List[QuestionCategory]] = None
    types: Optional[List[QuestionType]] = None
    difficulties: Optional[List[DifficultyLevel]] = None
    tags: Optional[List[str]] = None
    min_relevance_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    search_query: Optional[str] = Field(None, min_length=1, max_length=200)

    @field_validator('tags')
    @classmethod
    def validate_tags(cls, v):
        if v is not None:
            return [tag.strip().lower() for tag in v if tag.strip()]
        return v

    @field_validator('search_query')
    @classmethod
    def validate_search_query(cls, v):
        if v is not None:
            return v.strip()
        return v