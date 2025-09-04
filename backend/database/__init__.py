# Database package for RAG Interview Prep backend

from .config import (
    get_database_session,
    create_tables,
    drop_tables,
    check_database_connection,
    get_database_url
)

from .orm_models import (
    CandidateProfileORM,
    DocumentORM,
    DocumentChunkORM,
    ExtractedEntityORM,
    QuestionSetORM,
    QuestionORM,
    ProcessingJobORM
)

from .repositories.candidate import candidate_profile_repository
from .repositories.document import (
    document_repository,
    document_chunk_repository,
    extracted_entity_repository
)
from .repositories.question import (
    question_set_repository,
    question_repository
)

from .migrations.manager import migration_manager

__all__ = [
    # Configuration
    "get_database_session",
    "create_tables",
    "drop_tables", 
    "check_database_connection",
    "get_database_url",
    
    # ORM Models
    "CandidateProfileORM",
    "DocumentORM",
    "DocumentChunkORM",
    "ExtractedEntityORM",
    "QuestionSetORM",
    "QuestionORM",
    "ProcessingJobORM",
    
    # Repositories
    "candidate_profile_repository",
    "document_repository",
    "document_chunk_repository",
    "extracted_entity_repository",
    "question_set_repository",
    "question_repository",
    
    # Migration Manager
    "migration_manager"
]