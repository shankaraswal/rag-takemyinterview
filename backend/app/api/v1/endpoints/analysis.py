"""
Profile analysis API endpoints
"""
import logging
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, status, Query
from sqlalchemy.orm import Session

from database.connection import get_db
from models.candidate import CandidateProfile
from models.analysis import (
    ProfileAnalysisResult, AnalysisRequest, AnalysisType, 
    SkillGapAnalysis, CareerProgressionRecommendation,
    InterviewFocusAnalysis, PreparationRecommendations,
    ProgressTrackingData, AnalysisDashboardData
)
from models.common import ApiResponse
from services.profile_service import ProfileService
from services.profile_analysis_service import ProfileAnalysisService
from services.llm_client import LLMClient

logger = logging.getLogger(__name__)

router = APIRouter()


def get_analysis_service() -> ProfileAnalysisService:
    """Get profile analysis service instance"""
    try:
        llm_client = LLMClient()
        return ProfileAnalysisService(llm_client)
    except Exception:
        # Fallback without LLM client
        return ProfileAnalysisService()


@router.post("/analyze", response_model=ApiResponse[ProfileAnalysisResult])
async def analyze_profile(
    analysis_request: AnalysisRequest,
    db: Session = Depends(get_db),
    analysis_service: ProfileAnalysisService = Depends(get_analysis_service)
):
    """
    Perform comprehensive profile analysis
    
    Analyzes a candidate profile and generates insights based on requested analysis types.
    """
    try:
        logger.info(f"Starting profile analysis for profile {analysis_request.profile_id}")
        
        # Get profile
        profile_service = ProfileService(db)
        db_profile = await profile_service.get_profile(analysis_request.profile_id)
        
        if not db_profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {analysis_request.profile_id} not found"
            )
        
        # Convert to profile model
        profile = await profile_service.to_response_model(db_profile)
        
        # Initialize analysis result
        analysis_result = ProfileAnalysisResult(
            profile_id=analysis_request.profile_id,
            analysis_type=analysis_request.analysis_types[0] if analysis_request.analysis_types else AnalysisType.SKILL_GAP,
            confidence_score=0.8
        )
        
        # Perform requested analyses
        for analysis_type in analysis_request.analysis_types:
            if analysis_type == AnalysisType.SKILL_GAP:
                logger.info("Performing skill gap analysis")
                skill_gap_analysis = await analysis_service.analyze_skill_gaps(profile)
                analysis_result.skill_gap_analysis = skill_gap_analysis
                
            elif analysis_type == AnalysisType.CAREER_PROGRESSION:
                logger.info("Generating career progression recommendations")
                career_progression = await analysis_service.generate_career_progression(profile)
                analysis_result.career_progression = career_progression
                
            elif analysis_type == AnalysisType.INTERVIEW_FOCUS:
                logger.info("Identifying interview focus areas")
                interview_focus = await analysis_service.identify_interview_focus_areas(
                    profile, analysis_result.skill_gap_analysis
                )
                analysis_result.interview_focus = interview_focus
                
            elif analysis_type == AnalysisType.PREPARATION_TIPS:
                logger.info("Generating preparation recommendations")
                preparation_tips = await analysis_service.generate_preparation_tips(
                    profile, analysis_result.interview_focus
                )
                analysis_result.preparation_tips = preparation_tips
                
            elif analysis_type == AnalysisType.PROGRESS_TRACKING:
                logger.info("Tracking progress")
                progress_tracking = await analysis_service.track_progress(profile)
                analysis_result.progress_tracking = progress_tracking
        
        logger.info(f"Profile analysis completed for profile {analysis_request.profile_id}")
        
        return ApiResponse(
            success=True,
            data=analysis_result,
            message="Profile analysis completed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing profile {analysis_request.profile_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to analyze profile"
        )


@router.get("/{profile_id}/skill-gaps", response_model=ApiResponse[SkillGapAnalysis])
async def get_skill_gap_analysis(
    profile_id: str,
    db: Session = Depends(get_db),
    analysis_service: ProfileAnalysisService = Depends(get_analysis_service)
):
    """
    Get skill gap analysis for a profile
    
    Analyzes the candidate's skills against target role requirements.
    """
    try:
        logger.info(f"Getting skill gap analysis for profile {profile_id}")
        
        # Get profile
        profile_service = ProfileService(db)
        db_profile = await profile_service.get_profile(profile_id)
        
        if not db_profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {profile_id} not found"
            )
        
        # Convert to profile model
        profile = await profile_service.to_response_model(db_profile)
        
        # Perform skill gap analysis
        skill_gap_analysis = await analysis_service.analyze_skill_gaps(profile)
        
        logger.info(f"Skill gap analysis completed for profile {profile_id}")
        
        return ApiResponse(
            success=True,
            data=skill_gap_analysis,
            message="Skill gap analysis completed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting skill gap analysis for profile {profile_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get skill gap analysis"
        )


@router.get("/{profile_id}/career-progression", response_model=ApiResponse[CareerProgressionRecommendation])
async def get_career_progression(
    profile_id: str,
    db: Session = Depends(get_db),
    analysis_service: ProfileAnalysisService = Depends(get_analysis_service)
):
    """
    Get career progression recommendations for a profile
    
    Generates personalized career advancement recommendations.
    """
    try:
        logger.info(f"Getting career progression for profile {profile_id}")
        
        # Get profile
        profile_service = ProfileService(db)
        db_profile = await profile_service.get_profile(profile_id)
        
        if not db_profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {profile_id} not found"
            )
        
        # Convert to profile model
        profile = await profile_service.to_response_model(db_profile)
        
        # Generate career progression
        career_progression = await analysis_service.generate_career_progression(profile)
        
        logger.info(f"Career progression generated for profile {profile_id}")
        
        return ApiResponse(
            success=True,
            data=career_progression,
            message="Career progression recommendations generated successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting career progression for profile {profile_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get career progression recommendations"
        )


@router.get("/{profile_id}/interview-focus", response_model=ApiResponse[InterviewFocusAnalysis])
async def get_interview_focus_areas(
    profile_id: str,
    db: Session = Depends(get_db),
    analysis_service: ProfileAnalysisService = Depends(get_analysis_service)
):
    """
    Get interview focus areas for a profile
    
    Identifies key areas to focus on for interview preparation.
    """
    try:
        logger.info(f"Getting interview focus areas for profile {profile_id}")
        
        # Get profile
        profile_service = ProfileService(db)
        db_profile = await profile_service.get_profile(profile_id)
        
        if not db_profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {profile_id} not found"
            )
        
        # Convert to profile model
        profile = await profile_service.to_response_model(db_profile)
        
        # Identify interview focus areas
        interview_focus = await analysis_service.identify_interview_focus_areas(profile)
        
        logger.info(f"Interview focus areas identified for profile {profile_id}")
        
        return ApiResponse(
            success=True,
            data=interview_focus,
            message="Interview focus areas identified successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting interview focus areas for profile {profile_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get interview focus areas"
        )


@router.get("/{profile_id}/preparation-tips", response_model=ApiResponse[PreparationRecommendations])
async def get_preparation_tips(
    profile_id: str,
    db: Session = Depends(get_db),
    analysis_service: ProfileAnalysisService = Depends(get_analysis_service)
):
    """
    Get preparation tips and recommendations for a profile
    
    Generates personalized preparation tips and study plans.
    """
    try:
        logger.info(f"Getting preparation tips for profile {profile_id}")
        
        # Get profile
        profile_service = ProfileService(db)
        db_profile = await profile_service.get_profile(profile_id)
        
        if not db_profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {profile_id} not found"
            )
        
        # Convert to profile model
        profile = await profile_service.to_response_model(db_profile)
        
        # Generate preparation tips
        preparation_tips = await analysis_service.generate_preparation_tips(profile)
        
        logger.info(f"Preparation tips generated for profile {profile_id}")
        
        return ApiResponse(
            success=True,
            data=preparation_tips,
            message="Preparation tips generated successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting preparation tips for profile {profile_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get preparation tips"
        )


@router.get("/{profile_id}/progress", response_model=ApiResponse[ProgressTrackingData])
async def get_progress_tracking(
    profile_id: str,
    db: Session = Depends(get_db),
    analysis_service: ProfileAnalysisService = Depends(get_analysis_service)
):
    """
    Get progress tracking data for a profile
    
    Tracks preparation progress and provides metrics.
    """
    try:
        logger.info(f"Getting progress tracking for profile {profile_id}")
        
        # Get profile
        profile_service = ProfileService(db)
        db_profile = await profile_service.get_profile(profile_id)
        
        if not db_profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {profile_id} not found"
            )
        
        # Convert to profile model
        profile = await profile_service.to_response_model(db_profile)
        
        # Track progress
        progress_data = await analysis_service.track_progress(profile)
        
        logger.info(f"Progress tracking completed for profile {profile_id}")
        
        return ApiResponse(
            success=True,
            data=progress_data,
            message="Progress tracking data retrieved successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting progress tracking for profile {profile_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get progress tracking data"
        )


@router.get("/{profile_id}/dashboard", response_model=ApiResponse[AnalysisDashboardData])
async def get_dashboard_data(
    profile_id: str,
    db: Session = Depends(get_db),
    analysis_service: ProfileAnalysisService = Depends(get_analysis_service)
):
    """
    Get dashboard data for a profile
    
    Provides a comprehensive overview of profile analysis and insights.
    """
    try:
        logger.info(f"Getting dashboard data for profile {profile_id}")
        
        # Get profile
        profile_service = ProfileService(db)
        db_profile = await profile_service.get_profile(profile_id)
        
        if not db_profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Profile with ID {profile_id} not found"
            )
        
        # Convert to profile model
        profile = await profile_service.to_response_model(db_profile)
        
        # Generate dashboard data
        dashboard_data = await analysis_service.generate_dashboard_data(profile)
        
        logger.info(f"Dashboard data generated for profile {profile_id}")
        
        return ApiResponse(
            success=True,
            data=dashboard_data,
            message="Dashboard data retrieved successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting dashboard data for profile {profile_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get dashboard data"
        )


@router.get("/", response_model=ApiResponse[List[str]])
async def list_analysis_types():
    """
    List available analysis types
    
    Returns a list of all available analysis types that can be requested.
    """
    try:
        analysis_types = [analysis_type.value for analysis_type in AnalysisType]
        
        return ApiResponse(
            success=True,
            data=analysis_types,
            message="Analysis types retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error listing analysis types: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list analysis types"
        )