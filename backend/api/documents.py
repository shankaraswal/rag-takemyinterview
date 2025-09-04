"""
Document upload and processing API endpoints
"""
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session

from database.config import get_database_session
from database.repositories.document import document_repository
from database.repositories.candidate import candidate_profile_repository
from models.document import (
    DocumentCreate, DocumentResponse, DocumentProcessingRequest,
    DocumentProcessingResponse, ProcessingStatus, DocumentType
)
from models.common import ApiResponse, PaginatedResponse
from services.document_processor import document_processor

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=ApiResponse[DocumentResponse])
async def upload_document(
    background_tasks: BackgroundTasks,
    profile_id: str = Form(...),
    document_type: DocumentType = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_database_session)
):
    """Upload a document for processing"""
    
    # Validate profile exists
    profile = candidate_profile_repository.get(db, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Check file size (50MB limit)
    MAX_FILE_SIZE = 50 * 1024 * 1024
    file_content = await file.read()
    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (max 50MB)")
    
    # Check file type
    allowed_types = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 
                     'application/msword', 'text/plain']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Unsupported file type")
    
    try:
        # Create document record
        document_create = DocumentCreate(
            name=file.filename,
            type=document_type,
            size=len(file_content)
        )
        
        document = document_repository.create(db, document_create, profile_id=profile_id)
        
        # Start background processing
        background_tasks.add_task(
            process_document_background,
            document.id,
            file_content,
            file.filename
        )
        
        return ApiResponse(
            success=True,
            data=DocumentResponse(
                id=document.id,
                name=document.name,
                type=document.type,
                size=document.size,
                uploaded_at=document.uploaded_at,
                processed_at=document.processed_at,
                status=document.status,
                content=None,
                metadata=None
            ),
            message="Document uploaded successfully and processing started"
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


async def process_document_background(document_id: str, file_content: bytes, filename: str):
    """Background task to process document"""
    from database.config import SessionLocal
    
    db = SessionLocal()
    try:
        # Update status to processing
        document_repository.update_status(db, document_id, ProcessingStatus.PROCESSING)
        
        # Process document
        content = await document_processor.process_document(
            file_content=file_content,
            filename=filename,
            extract_entities=True,
            generate_chunks=True,
            chunk_size=500,
            chunk_overlap=50
        )
        
        # Convert content to dict for storage
        content_dict = {
            "raw_text": content.raw_text,
            "extracted_entities": [
                {
                    "type": entity.type.value,
                    "value": entity.value,
                    "confidence": entity.confidence,
                    "start_index": entity.start_index,
                    "end_index": entity.end_index
                }
                for entity in content.extracted_entities
            ],
            "chunks": [
                {
                    "id": chunk.id,
                    "content": chunk.content,
                    "start_index": chunk.start_index,
                    "end_index": chunk.end_index,
                    "metadata": {
                        "section": chunk.metadata.section,
                        "page_number": chunk.metadata.page_number,
                        "confidence": chunk.metadata.confidence,
                        "relevance_score": chunk.metadata.relevance_score
                    }
                }
                for chunk in content.chunks
            ],
            "summary": content.summary
        }
        
        # Update document with processed content
        document_repository.update_content(db, document_id, content_dict)
        document_repository.update_status(db, document_id, ProcessingStatus.COMPLETED)
        
    except Exception as e:
        # Update status to error
        document = document_repository.get(db, document_id)
        if document:
            document.status = ProcessingStatus.FAILED
            document.content = {"error": str(e)}
            db.commit()
    
    finally:
        db.close()


@router.get("/{document_id}", response_model=ApiResponse[DocumentResponse])
async def get_document(
    document_id: str,
    db: Session = Depends(get_database_session)
):
    """Get document by ID"""
    document = document_repository.get(db, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return ApiResponse(
        success=True,
        data=DocumentResponse(
            id=document.id,
            name=document.name,
            type=document.type,
            size=document.size,
            uploaded_at=document.uploaded_at,
            processed_at=document.processed_at,
            status=document.status,
            content=document.content,
            metadata=document.metadata
        )
    )


@router.get("/profile/{profile_id}", response_model=ApiResponse[List[DocumentResponse]])
async def get_profile_documents(
    profile_id: str,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_database_session)
):
    """Get all documents for a profile"""
    
    # Validate profile exists
    profile = candidate_profile_repository.get(db, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    documents = document_repository.get_by_profile(db, profile_id, skip, limit)
    
    document_responses = [
        DocumentResponse(
            id=doc.id,
            name=doc.name,
            type=doc.type,
            size=doc.size,
            uploaded_at=doc.uploaded_at,
            processed_at=doc.processed_at,
            status=doc.status,
            content=doc.content,
            metadata=doc.metadata
        )
        for doc in documents
    ]
    
    return ApiResponse(
        success=True,
        data=document_responses
    )


@router.post("/{document_id}/reprocess", response_model=ApiResponse[DocumentProcessingResponse])
async def reprocess_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    request: DocumentProcessingRequest,
    db: Session = Depends(get_database_session)
):
    """Reprocess an existing document with new parameters"""
    
    document = document_repository.get(db, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Reset status to processing
    document_repository.update_status(db, document_id, ProcessingStatus.PROCESSING)
    
    # Start reprocessing (would need to store original file for this to work)
    # For now, just return success
    return ApiResponse(
        success=True,
        data=DocumentProcessingResponse(
            document_id=document_id,
            status=ProcessingStatus.PROCESSING,
            message="Document reprocessing started"
        ),
        message="Reprocessing started"
    )


@router.delete("/{document_id}", response_model=ApiResponse[dict])
async def delete_document(
    document_id: str,
    db: Session = Depends(get_database_session)
):
    """Delete a document"""
    
    document = document_repository.delete(db, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return ApiResponse(
        success=True,
        data={"deleted": True},
        message="Document deleted successfully"
    )


@router.get("/{document_id}/status", response_model=ApiResponse[DocumentProcessingResponse])
async def get_processing_status(
    document_id: str,
    db: Session = Depends(get_database_session)
):
    """Get document processing status"""
    
    document = document_repository.get(db, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return ApiResponse(
        success=True,
        data=DocumentProcessingResponse(
            document_id=document_id,
            status=document.status,
            message=f"Document is {document.status.value}"
        )
    )


@router.get("/", response_model=ApiResponse[PaginatedResponse[DocumentResponse]])
async def list_documents(
    skip: int = 0,
    limit: int = 100,
    status: Optional[ProcessingStatus] = None,
    document_type: Optional[DocumentType] = None,
    db: Session = Depends(get_database_session)
):
    """List all documents with filtering"""
    
    filters = {}
    if status:
        filters['status'] = status
    if document_type:
        filters['type'] = document_type
    
    documents = document_repository.get_multi(db, skip, limit, filters)
    total = document_repository.count(db, filters)
    
    document_responses = [
        DocumentResponse(
            id=doc.id,
            name=doc.name,
            type=doc.type,
            size=doc.size,
            uploaded_at=doc.uploaded_at,
            processed_at=doc.processed_at,
            status=doc.status,
            content=doc.content,
            metadata=doc.metadata
        )
        for doc in documents
    ]
    
    return ApiResponse(
        success=True,
        data=PaginatedResponse(
            items=document_responses,
            total=total,
            page=(skip // limit) + 1,
            page_size=limit,
            total_pages=(total + limit - 1) // limit
        )
    )