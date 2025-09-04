"""
Export API endpoints for questionnaires
"""
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from io import BytesIO

from database.connection import get_db
from database.repositories.question import QuestionRepository
from database.repositories.candidate import CandidateRepository
from services.export_service import ExportService
from models.common import ApiResponse, SuccessResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/questionnaire/{question_set_id}/pdf")
async def export_questionnaire_pdf(
    question_set_id: str,
    include_answers: bool = Query(False, description="Include suggested answers in export"),
    include_rationale: bool = Query(True, description="Include question rationale in export"),
    db: Session = Depends(get_db)
):
    """
    Export questionnaire to PDF format
    
    Returns a PDF file with formatted questionnaire layout including:
    - Title page with candidate information
    - Table of contents
    - Profile summary
    - Questions organized by category
    - Optional answers and rationale
    """
    try:
        logger.info(f"Exporting questionnaire {question_set_id} to PDF")
        
        # Get question set and profile
        question_repo = QuestionRepository(db)
        candidate_repo = CandidateRepository(db)
        
        question_set = await question_repo.get_question_set(question_set_id)
        if not question_set:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Question set with ID {question_set_id} not found"
            )
        
        profile = await candidate_repo.get_profile(question_set.profile_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {question_set.profile_id} not found"
            )
        
        # Generate PDF
        export_service = ExportService()
        pdf_buffer = await export_service.export_to_pdf(
            question_set=question_set,
            profile=profile,
            include_answers=include_answers,
            include_rationale=include_rationale
        )
        
        # Generate filename
        candidate_name = f"{profile.personal_info.first_name}_{profile.personal_info.last_name}"
        filename = f"interview_questions_{candidate_name}_{question_set_id[:8]}.pdf"
        
        logger.info(f"PDF export completed for question set {question_set_id}")
        
        return StreamingResponse(
            BytesIO(pdf_buffer.getvalue()),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting questionnaire to PDF: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export questionnaire to PDF"
        )


@router.get("/questionnaire/{question_set_id}/docx")
async def export_questionnaire_docx(
    question_set_id: str,
    include_answers: bool = Query(False, description="Include suggested answers in export"),
    include_rationale: bool = Query(True, description="Include question rationale in export"),
    db: Session = Depends(get_db)
):
    """
    Export questionnaire to Word document format
    
    Returns a DOCX file with proper styling including:
    - Title page with candidate information
    - Profile summary
    - Questions organized by category with proper formatting
    - Optional answers and rationale
    """
    try:
        logger.info(f"Exporting questionnaire {question_set_id} to DOCX")
        
        # Get question set and profile
        question_repo = QuestionRepository(db)
        candidate_repo = CandidateRepository(db)
        
        question_set = await question_repo.get_question_set(question_set_id)
        if not question_set:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Question set with ID {question_set_id} not found"
            )
        
        profile = await candidate_repo.get_profile(question_set.profile_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {question_set.profile_id} not found"
            )
        
        # Generate DOCX
        export_service = ExportService()
        docx_buffer = await export_service.export_to_docx(
            question_set=question_set,
            profile=profile,
            include_answers=include_answers,
            include_rationale=include_rationale
        )
        
        # Generate filename
        candidate_name = f"{profile.personal_info.first_name}_{profile.personal_info.last_name}"
        filename = f"interview_questions_{candidate_name}_{question_set_id[:8]}.docx"
        
        logger.info(f"DOCX export completed for question set {question_set_id}")
        
        return StreamingResponse(
            BytesIO(docx_buffer.getvalue()),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting questionnaire to DOCX: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export questionnaire to DOCX"
        )


@router.get("/questionnaire/{question_set_id}/json", response_model=ApiResponse[dict])
async def export_questionnaire_json(
    question_set_id: str,
    include_metadata: bool = Query(True, description="Include export metadata and statistics"),
    db: Session = Depends(get_db)
):
    """
    Export questionnaire to JSON format
    
    Returns structured JSON data for data portability including:
    - Export metadata
    - Candidate profile information
    - Complete question set with all details
    - Optional statistics and analysis
    """
    try:
        logger.info(f"Exporting questionnaire {question_set_id} to JSON")
        
        # Get question set and profile
        question_repo = QuestionRepository(db)
        candidate_repo = CandidateRepository(db)
        
        question_set = await question_repo.get_question_set(question_set_id)
        if not question_set:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Question set with ID {question_set_id} not found"
            )
        
        profile = await candidate_repo.get_profile(question_set.profile_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {question_set.profile_id} not found"
            )
        
        # Generate JSON
        export_service = ExportService()
        json_data = await export_service.export_to_json(
            question_set=question_set,
            profile=profile,
            include_metadata=include_metadata
        )
        
        logger.info(f"JSON export completed for question set {question_set_id}")
        
        return ApiResponse(
            success=True,
            data=json_data,
            message="Questionnaire exported to JSON successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting questionnaire to JSON: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export questionnaire to JSON"
        )


@router.get("/profile/{profile_id}/pdf")
async def export_profile_pdf(
    profile_id: str,
    db: Session = Depends(get_db)
):
    """
    Export candidate profile to PDF format
    
    Returns a PDF with formatted profile information for sharing or printing.
    """
    try:
        logger.info(f"Exporting profile {profile_id} to PDF")
        
        candidate_repo = CandidateRepository(db)
        profile = await candidate_repo.get_profile(profile_id)
        
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {profile_id} not found"
            )
        
        # Create empty question set for profile-only export
        from models.question import QuestionSet, QuestionSetMetadata
        from datetime import datetime
        
        empty_question_set = QuestionSet(
            id="profile-export",
            profile_id=profile_id,
            questions=[],
            metadata=QuestionSetMetadata(
                total_questions=0,
                category_counts={},
                average_difficulty=0.0,
                estimated_duration=0,
                focus_areas=[]
            ),
            created_at=datetime.utcnow()
        )
        
        # Generate PDF with profile only
        export_service = ExportService()
        pdf_buffer = await export_service.export_to_pdf(
            question_set=empty_question_set,
            profile=profile,
            include_answers=False,
            include_rationale=False
        )
        
        # Generate filename
        candidate_name = f"{profile.personal_info.first_name}_{profile.personal_info.last_name}"
        filename = f"candidate_profile_{candidate_name}_{profile_id[:8]}.pdf"
        
        logger.info(f"Profile PDF export completed for {profile_id}")
        
        return StreamingResponse(
            BytesIO(pdf_buffer.getvalue()),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting profile to PDF: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export profile to PDF"
        )


@router.get("/formats")
async def get_export_formats():
    """
    Get available export formats and their capabilities
    
    Returns information about supported export formats and options.
    """
    return ApiResponse(
        success=True,
        data={
            "formats": {
                "pdf": {
                    "name": "PDF",
                    "description": "Portable Document Format with professional layout",
                    "mime_type": "application/pdf",
                    "supports_answers": True,
                    "supports_rationale": True,
                    "supports_styling": True,
                    "use_cases": ["printing", "sharing", "archiving"]
                },
                "docx": {
                    "name": "Word Document",
                    "description": "Microsoft Word format for editing and collaboration",
                    "mime_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    "supports_answers": True,
                    "supports_rationale": True,
                    "supports_styling": True,
                    "use_cases": ["editing", "collaboration", "customization"]
                },
                "json": {
                    "name": "JSON",
                    "description": "Structured data format for programmatic access",
                    "mime_type": "application/json",
                    "supports_answers": True,
                    "supports_rationale": True,
                    "supports_styling": False,
                    "use_cases": ["data_portability", "integration", "backup"]
                }
            },
            "options": {
                "include_answers": {
                    "description": "Include suggested answers in the export",
                    "default": False,
                    "applicable_formats": ["pdf", "docx"]
                },
                "include_rationale": {
                    "description": "Include question rationale and explanation",
                    "default": True,
                    "applicable_formats": ["pdf", "docx"]
                },
                "include_metadata": {
                    "description": "Include export metadata and statistics",
                    "default": True,
                    "applicable_formats": ["json"]
                }
            }
        },
        message="Export formats retrieved successfully"
    )