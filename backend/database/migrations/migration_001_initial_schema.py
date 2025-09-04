"""
Initial database schema migration
"""
from sqlalchemy.orm import Session
from ..migrations.manager import Migration
from ..config import Base, engine


class InitialSchemaMigration(Migration):
    """Create initial database schema"""
    
    def __init__(self):
        super().__init__(
            name="001_initial_schema",
            description="Create initial database tables for candidate profiles, documents, and questions"
        )
    
    def up(self, db: Session) -> None:
        """Create all initial tables"""
        # Import models to ensure they're registered with Base
        from ..orm_models import (
            CandidateProfileORM, DocumentORM, DocumentChunkORM,
            ExtractedEntityORM, QuestionSetORM, QuestionORM,
            ProcessingJobORM
        )
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        print("Created tables:")
        print("- candidate_profiles")
        print("- documents")
        print("- document_chunks")
        print("- extracted_entities")
        print("- question_sets")
        print("- questions")
        print("- processing_jobs")
    
    def down(self, db: Session) -> None:
        # Import models
        from ..orm_models import (
            CandidateProfileORM, DocumentORM, DocumentChunkORM,
            ExtractedEntityORM, QuestionSetORM, QuestionORM,
            ProcessingJobORM
        )
        
        # Drop all tables
        Base.metadata.drop_all(bind=engine)
        
        print("Dropped all tables")


# Create migration instance
migration = InitialSchemaMigration()