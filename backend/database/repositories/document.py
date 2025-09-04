"""
Repository for document operations
"""
import uuid
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc

from .base import BaseRepository
from ..orm_models import DocumentORM, DocumentChunkORM, ExtractedEntityORM
from models.document import (
    DocumentCreate, DocumentUpdate, DocumentProcessingRequest,
    ProcessingStatus, DocumentType, EntityType
)


class DocumentRepository(BaseRepository[DocumentORM, DocumentCreate, DocumentUpdate]):
    """Repository for document operations"""
    
    def __init__(self):
        super().__init__(DocumentORM)
    
    def create(self, db: Session, obj_in: DocumentCreate, profile_id: str, **kwargs) -> DocumentORM:
        """Create a new document with generated ID"""
        document_id = str(uuid.uuid4())
        return super().create(db, obj_in, id=document_id, profile_id=profile_id, **kwargs)
    
    def get_by_profile(self, db: Session, profile_id: str, skip: int = 0, limit: int = 100) -> List[DocumentORM]:
        """Get all documents for a specific profile"""
        try:
            return db.query(self.model).filter(
                self.model.profile_id == profile_id
            ).order_by(desc(self.model.uploaded_at)).offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def get_by_status(self, db: Session, status: ProcessingStatus, skip: int = 0, limit: int = 100) -> List[DocumentORM]:
        """Get documents by processing status"""
        try:
            return db.query(self.model).filter(
                self.model.status == status
            ).order_by(self.model.uploaded_at).offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def get_by_type(self, db: Session, doc_type: DocumentType, skip: int = 0, limit: int = 100) -> List[DocumentORM]:
        """Get documents by type"""
        try:
            return db.query(self.model).filter(
                self.model.type == doc_type
            ).order_by(desc(self.model.uploaded_at)).offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def update_status(self, db: Session, document_id: str, status: ProcessingStatus) -> Optional[DocumentORM]:
        """Update document processing status"""
        try:
            document = self.get(db, document_id)
            if document:
                document.status = status
                if status == ProcessingStatus.COMPLETED:
                    from datetime import datetime
                    document.processed_at = datetime.utcnow()
                db.commit()
                db.refresh(document)
            return document
        except Exception as e:
            db.rollback()
            raise e
    
    def update_content(self, db: Session, document_id: str, content: Dict[str, Any]) -> Optional[DocumentORM]:
        """Update document content after processing"""
        try:
            document = self.get(db, document_id)
            if document:
                document.content = content
                db.commit()
                db.refresh(document)
            return document
        except Exception as e:
            db.rollback()
            raise e
    
    def search_documents(
        self, 
        db: Session, 
        search_query: Optional[str] = None,
        profile_id: Optional[str] = None,
        doc_type: Optional[DocumentType] = None,
        status: Optional[ProcessingStatus] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[DocumentORM]:
        """Search documents with various filters"""
        try:
            query = db.query(self.model)
            
            # Filter by profile
            if profile_id:
                query = query.filter(self.model.profile_id == profile_id)
            
            # Filter by type
            if doc_type:
                query = query.filter(self.model.type == doc_type)
            
            # Filter by status
            if status:
                query = query.filter(self.model.status == status)
            
            # Text search in document name or content
            if search_query:
                search_filter = or_(
                    self.model.name.ilike(f"%{search_query}%"),
                    self.model.content.astext.ilike(f"%{search_query}%")
                )
                query = query.filter(search_filter)
            
            return query.order_by(desc(self.model.uploaded_at)).offset(skip).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def get_processing_statistics(self, db: Session) -> Dict[str, Any]:
        """Get document processing statistics"""
        try:
            total_documents = db.query(self.model).count()
            
            # Count by status
            status_counts = db.query(
                self.model.status,
                db.func.count(self.model.id)
            ).group_by(self.model.status).all()
            
            # Count by type
            type_counts = db.query(
                self.model.type,
                db.func.count(self.model.id)
            ).group_by(self.model.type).all()
            
            # Average processing time (for completed documents)
            avg_processing_time = db.query(
                db.func.avg(
                    db.func.julianday(self.model.processed_at) - 
                    db.func.julianday(self.model.uploaded_at)
                ) * 24 * 60  # Convert to minutes
            ).filter(
                and_(
                    self.model.status == ProcessingStatus.COMPLETED,
                    self.model.processed_at.isnot(None)
                )
            ).scalar()
            
            return {
                'total_documents': total_documents,
                'by_status': {status.value: count for status, count in status_counts},
                'by_type': {doc_type.value: count for doc_type, count in type_counts},
                'avg_processing_time_minutes': avg_processing_time or 0
            }
        except Exception as e:
            db.rollback()
            raise e


class DocumentChunkRepository(BaseRepository[DocumentChunkORM, Dict[str, Any], Dict[str, Any]]):
    """Repository for document chunk operations"""
    
    def __init__(self):
        super().__init__(DocumentChunkORM)
    
    def create_chunk(
        self, 
        db: Session, 
        document_id: str, 
        content: str,
        start_index: int,
        end_index: int,
        section: Optional[str] = None,
        page_number: Optional[int] = None,
        confidence: float = 1.0,
        embedding: Optional[List[float]] = None
    ) -> DocumentChunkORM:
        """Create a new document chunk"""
        try:
            chunk_id = str(uuid.uuid4())
            chunk_data = {
                'id': chunk_id,
                'document_id': document_id,
                'content': content,
                'start_index': start_index,
                'end_index': end_index,
                'section': section,
                'page_number': page_number,
                'confidence': confidence,
                'embedding': embedding
            }
            
            chunk = DocumentChunkORM(**chunk_data)
            db.add(chunk)
            db.commit()
            db.refresh(chunk)
            return chunk
        except Exception as e:
            db.rollback()
            raise e
    
    def get_by_document(self, db: Session, document_id: str) -> List[DocumentChunkORM]:
        """Get all chunks for a document"""
        try:
            return db.query(self.model).filter(
                self.model.document_id == document_id
            ).order_by(self.model.start_index).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def search_chunks(
        self, 
        db: Session, 
        search_query: str,
        document_ids: Optional[List[str]] = None,
        min_confidence: float = 0.0,
        limit: int = 10
    ) -> List[DocumentChunkORM]:
        """Search chunks by content"""
        try:
            query = db.query(self.model).filter(
                and_(
                    self.model.content.ilike(f"%{search_query}%"),
                    self.model.confidence >= min_confidence
                )
            )
            
            if document_ids:
                query = query.filter(self.model.document_id.in_(document_ids))
            
            return query.order_by(desc(self.model.confidence)).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def update_embeddings(self, db: Session, chunk_id: str, embedding: List[float]) -> Optional[DocumentChunkORM]:
        """Update chunk embedding"""
        try:
            chunk = self.get(db, chunk_id)
            if chunk:
                chunk.embedding = embedding
                db.commit()
                db.refresh(chunk)
            return chunk
        except Exception as e:
            db.rollback()
            raise e


class ExtractedEntityRepository(BaseRepository[ExtractedEntityORM, Dict[str, Any], Dict[str, Any]]):
    """Repository for extracted entity operations"""
    
    def __init__(self):
        super().__init__(ExtractedEntityORM)
    
    def create_entity(
        self,
        db: Session,
        document_id: str,
        entity_type: EntityType,
        value: str,
        confidence: float,
        start_index: int,
        end_index: int
    ) -> ExtractedEntityORM:
        """Create a new extracted entity"""
        try:
            entity_data = {
                'document_id': document_id,
                'type': entity_type,
                'value': value,
                'confidence': confidence,
                'start_index': start_index,
                'end_index': end_index
            }
            
            entity = ExtractedEntityORM(**entity_data)
            db.add(entity)
            db.commit()
            db.refresh(entity)
            return entity
        except Exception as e:
            db.rollback()
            raise e
    
    def get_by_document(self, db: Session, document_id: str) -> List[ExtractedEntityORM]:
        """Get all entities for a document"""
        try:
            return db.query(self.model).filter(
                self.model.document_id == document_id
            ).order_by(self.model.start_index).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def get_by_type(self, db: Session, entity_type: EntityType, min_confidence: float = 0.0) -> List[ExtractedEntityORM]:
        """Get entities by type"""
        try:
            return db.query(self.model).filter(
                and_(
                    self.model.type == entity_type,
                    self.model.confidence >= min_confidence
                )
            ).order_by(desc(self.model.confidence)).all()
        except Exception as e:
            db.rollback()
            raise e
    
    def search_entities(
        self,
        db: Session,
        search_value: str,
        entity_types: Optional[List[EntityType]] = None,
        min_confidence: float = 0.0,
        limit: int = 100
    ) -> List[ExtractedEntityORM]:
        """Search entities by value"""
        try:
            query = db.query(self.model).filter(
                and_(
                    self.model.value.ilike(f"%{search_value}%"),
                    self.model.confidence >= min_confidence
                )
            )
            
            if entity_types:
                query = query.filter(self.model.type.in_(entity_types))
            
            return query.order_by(desc(self.model.confidence)).limit(limit).all()
        except Exception as e:
            db.rollback()
            raise e


# Create repository instances
document_repository = DocumentRepository()
document_chunk_repository = DocumentChunkRepository()
extracted_entity_repository = ExtractedEntityRepository()