"""
Pydantic models for profile analysis and insights
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field

from models.candidate import ExperienceLevel, SkillLevel


class AnalysisType(str, Enum):
    SKILL_GAP = "skill_gap"
    CAREER_PROGRESSION = "career_progression"
    INTERVIEW_FOCUS = "interview_focus"
    PREPARATION_TIPS = "preparation_tips"
    PROGRESS_TRACKING = "progress_tracking"


class SkillGapSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SkillGap(BaseModel):
    skill_name: str = Field(..., description="Name of the skill with a gap")
    required_level: SkillLevel = Field(..., description="Required skill level for target role")
    current_level: Optional[SkillLevel] = Field(None, description="Current skill level")
    severity: SkillGapSeverity = Field(..., description="Severity of the skill gap")
    improvement_suggestions: List[str] = Field(default_factory=list, description="Suggestions for improvement")
    estimated_learning_time: Optional[str] = Field(None, description="Estimated time to bridge the gap")


class SkillGapAnalysis(BaseModel):
    target_role: str = Field(..., description="Target role being analyzed")
    target_level: ExperienceLevel = Field(..., description="Target experience level")
    skill_gaps: List[SkillGap] = Field(default_factory=list, description="Identified skill gaps")
    strengths: List[str] = Field(default_factory=list, description="Candidate's strengths")
    overall_readiness: float = Field(..., ge=0.0, le=1.0, description="Overall readiness score (0-1)")
    readiness_level: str = Field(..., description="Readiness level description")
    priority_areas: List[str] = Field(default_factory=list, description="Priority areas for improvement")


class CareerStep(BaseModel):
    step_number: int = Field(..., description="Step number in progression")
    title: str = Field(..., description="Role title for this step")
    level: ExperienceLevel = Field(..., description="Experience level")
    timeline: str = Field(..., description="Estimated timeline to reach this step")
    key_requirements: List[str] = Field(default_factory=list, description="Key requirements for this step")
    skills_to_develop: List[str] = Field(default_factory=list, description="Skills to develop for this step")


class CareerProgressionRecommendation(BaseModel):
    current_position: str = Field(..., description="Current position assessment")
    target_role: str = Field(..., description="Target role")
    progression_path: List[CareerStep] = Field(default_factory=list, description="Recommended progression steps")
    alternative_paths: List[str] = Field(default_factory=list, description="Alternative career paths")
    industry_insights: List[str] = Field(default_factory=list, description="Industry-specific insights")
    networking_suggestions: List[str] = Field(default_factory=list, description="Networking recommendations")


class FocusArea(BaseModel):
    area: str = Field(..., description="Focus area name")
    importance: float = Field(..., ge=0.0, le=1.0, description="Importance score (0-1)")
    reason: str = Field(..., description="Reason for focusing on this area")
    preparation_time: str = Field(..., description="Recommended preparation time")
    resources: List[str] = Field(default_factory=list, description="Recommended resources")


class InterviewFocusAnalysis(BaseModel):
    primary_focus_areas: List[FocusArea] = Field(default_factory=list, description="Primary areas to focus on")
    secondary_focus_areas: List[FocusArea] = Field(default_factory=list, description="Secondary areas to focus on")
    weak_areas: List[str] = Field(default_factory=list, description="Areas that need attention")
    strong_areas: List[str] = Field(default_factory=list, description="Areas of strength to highlight")
    interview_strategy: str = Field(..., description="Overall interview strategy")


class PreparationTip(BaseModel):
    category: str = Field(..., description="Tip category")
    tip: str = Field(..., description="The preparation tip")
    priority: str = Field(..., description="Priority level (high, medium, low)")
    estimated_time: Optional[str] = Field(None, description="Estimated time to implement")
    resources: List[str] = Field(default_factory=list, description="Helpful resources")


class PreparationRecommendations(BaseModel):
    technical_tips: List[PreparationTip] = Field(default_factory=list, description="Technical preparation tips")
    behavioral_tips: List[PreparationTip] = Field(default_factory=list, description="Behavioral preparation tips")
    general_tips: List[PreparationTip] = Field(default_factory=list, description="General preparation tips")
    study_plan: Dict[str, List[str]] = Field(default_factory=dict, description="Week-by-week study plan")
    mock_interview_suggestions: List[str] = Field(default_factory=list, description="Mock interview suggestions")


class ProgressMetric(BaseModel):
    metric_name: str = Field(..., description="Name of the metric")
    current_value: float = Field(..., description="Current value")
    target_value: float = Field(..., description="Target value")
    unit: str = Field(..., description="Unit of measurement")
    trend: str = Field(..., description="Trend direction (improving, declining, stable)")
    last_updated: datetime = Field(..., description="Last update timestamp")


class ProgressTrackingData(BaseModel):
    overall_progress: float = Field(..., ge=0.0, le=1.0, description="Overall progress score (0-1)")
    skill_progress: Dict[str, float] = Field(default_factory=dict, description="Progress by skill area")
    preparation_metrics: List[ProgressMetric] = Field(default_factory=list, description="Preparation metrics")
    milestones_achieved: List[str] = Field(default_factory=list, description="Achieved milestones")
    upcoming_milestones: List[str] = Field(default_factory=list, description="Upcoming milestones")
    recommendations: List[str] = Field(default_factory=list, description="Progress-based recommendations")


class ProfileAnalysisResult(BaseModel):
    profile_id: str = Field(..., description="Profile ID")
    analysis_type: AnalysisType = Field(..., description="Type of analysis performed")
    skill_gap_analysis: Optional[SkillGapAnalysis] = Field(None, description="Skill gap analysis results")
    career_progression: Optional[CareerProgressionRecommendation] = Field(None, description="Career progression recommendations")
    interview_focus: Optional[InterviewFocusAnalysis] = Field(None, description="Interview focus analysis")
    preparation_tips: Optional[PreparationRecommendations] = Field(None, description="Preparation recommendations")
    progress_tracking: Optional[ProgressTrackingData] = Field(None, description="Progress tracking data")
    generated_at: datetime = Field(default_factory=datetime.now, description="Analysis generation timestamp")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Confidence in analysis results")


class AnalysisRequest(BaseModel):
    profile_id: str = Field(..., description="Profile ID to analyze")
    analysis_types: List[AnalysisType] = Field(..., description="Types of analysis to perform")
    include_detailed_recommendations: bool = Field(default=True, description="Include detailed recommendations")
    focus_areas: Optional[List[str]] = Field(None, description="Specific areas to focus analysis on")


class AnalysisDashboardData(BaseModel):
    profile_id: str = Field(..., description="Profile ID")
    overall_readiness: float = Field(..., ge=0.0, le=1.0, description="Overall interview readiness")
    skill_gaps_count: int = Field(..., description="Number of identified skill gaps")
    critical_gaps_count: int = Field(..., description="Number of critical skill gaps")
    preparation_progress: float = Field(..., ge=0.0, le=1.0, description="Preparation progress")
    focus_areas: List[str] = Field(default_factory=list, description="Key focus areas")
    next_steps: List[str] = Field(default_factory=list, description="Recommended next steps")
    last_analysis_date: Optional[datetime] = Field(None, description="Last analysis date")