# Models package for RAG Interview Prep backend

from .candidate import (
    CandidateProfile,
    CandidateProfileCreate,
    CandidateProfileUpdate,
    CandidateProfileResponse,
    PersonalInfo,
    ExperienceInfo,
    TargetRoleInfo,
    SkillsInfo,
    PreferencesInfo,
    PreviousRole,
    TechnicalSkill,
    LanguageSkill,
    SalaryRange,
    EducationLevel,
    ExperienceLevel,
    CompanySize,
    WorkMode,
    SkillLevel,
    LanguageProficiency,
    InterviewType,
    DifficultyLevel
)

from .document import (
    Document,
    DocumentCreate,
    DocumentUpdate,
    DocumentResponse,
    DocumentContent,
    DocumentChunk,
    ExtractedEntity,
    DocumentMetadata,
    ChunkMetadata,
    DocumentProcessingRequest,
    DocumentProcessingResponse,
    DocumentSearchRequest,
    DocumentSearchResult,
    DocumentType,
    ProcessingStatus,
    EntityType
)

from .question import (
    Question,
    QuestionSet,
    QuestionSetMetadata,
    QuestionGenerationRequest,
    QuestionGenerationResponse,
    QuestionCreate,
    QuestionUpdate,
    QuestionResponse,
    QuestionSetResponse,
    QuestionFilterRequest,
    QuestionCategory,
    QuestionType
)

from .common import (
    ApiResponse,
    PaginatedResponse,
    ValidationError,
    ErrorResponse,
    SuccessResponse,
    HealthCheckResponse,
    FileUploadResponse,
    ProcessingStatusResponse,
    BulkOperationResponse,
    SearchRequest,
    ExportRequest,
    ExportResponse,
    WebSocketMessage,
    SystemInfo
)

__all__ = [
    # Candidate models
    "CandidateProfile",
    "CandidateProfileCreate", 
    "CandidateProfileUpdate",
    "CandidateProfileResponse",
    "PersonalInfo",
    "ExperienceInfo",
    "TargetRoleInfo",
    "SkillsInfo",
    "PreferencesInfo",
    "PreviousRole",
    "TechnicalSkill",
    "LanguageSkill",
    "SalaryRange",
    
    # Document models
    "Document",
    "DocumentCreate",
    "DocumentUpdate", 
    "DocumentResponse",
    "DocumentContent",
    "DocumentChunk",
    "ExtractedEntity",
    "DocumentMetadata",
    "ChunkMetadata",
    "DocumentProcessingRequest",
    "DocumentProcessingResponse",
    "DocumentSearchRequest",
    "DocumentSearchResult",
    
    # Question models
    "Question",
    "QuestionSet",
    "QuestionSetMetadata",
    "QuestionGenerationRequest",
    "QuestionGenerationResponse",
    "QuestionCreate",
    "QuestionUpdate",
    "QuestionResponse",
    "QuestionSetResponse",
    "QuestionFilterRequest",
    
    # Common models
    "ApiResponse",
    "PaginatedResponse",
    "ValidationError",
    "ErrorResponse",
    "SuccessResponse",
    "HealthCheckResponse",
    "FileUploadResponse",
    "ProcessingStatusResponse",
    "BulkOperationResponse",
    "SearchRequest",
    "ExportRequest",
    "ExportResponse",
    "WebSocketMessage",
    "SystemInfo",
    
    # Enums
    "EducationLevel",
    "ExperienceLevel",
    "CompanySize",
    "WorkMode",
    "SkillLevel",
    "LanguageProficiency",
    "InterviewType",
    "DifficultyLevel",
    "DocumentType",
    "ProcessingStatus",
    "EntityType",
    "QuestionCategory",
    "QuestionType"
]