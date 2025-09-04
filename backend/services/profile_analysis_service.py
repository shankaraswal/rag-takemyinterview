"""
Profile analysis service for generating insights and recommendations
"""
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json

from models.candidate import CandidateProfile, ExperienceLevel, SkillLevel, TechnicalSkill
from models.analysis import (
    ProfileAnalysisResult, SkillGapAnalysis, SkillGap, SkillGapSeverity,
    CareerProgressionRecommendation, CareerStep, InterviewFocusAnalysis, 
    FocusArea, PreparationRecommendations, PreparationTip, ProgressTrackingData,
    ProgressMetric, AnalysisType, AnalysisDashboardData
)
try:
    from services.llm_client import LLMClient
except ImportError:
    LLMClient = None

logger = logging.getLogger(__name__)


class ProfileAnalysisService:
    """Service for analyzing candidate profiles and generating insights"""
    
    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm_client = llm_client
        self.role_requirements = self._load_role_requirements()
        self.skill_mappings = self._load_skill_mappings()
    
    def _load_role_requirements(self) -> Dict[str, Dict[str, Any]]:
        """Load role requirements database"""
        return {
            "software_engineer": {
                "entry": {
                    "technical_skills": ["python", "javascript", "git", "sql", "html", "css"],
                    "soft_skills": ["communication", "teamwork", "problem_solving"],
                    "experience_years": 0
                },
                "junior": {
                    "technical_skills": ["python", "javascript", "react", "node.js", "git", "sql", "testing"],
                    "soft_skills": ["communication", "teamwork", "problem_solving", "time_management"],
                    "experience_years": 1
                },
                "mid": {
                    "technical_skills": ["python", "javascript", "react", "node.js", "git", "sql", "testing", "docker", "aws"],
                    "soft_skills": ["communication", "teamwork", "problem_solving", "leadership", "mentoring"],
                    "experience_years": 3
                },
                "senior": {
                    "technical_skills": ["python", "javascript", "react", "node.js", "git", "sql", "testing", "docker", "aws", "system_design", "architecture"],
                    "soft_skills": ["communication", "teamwork", "problem_solving", "leadership", "mentoring", "strategic_thinking"],
                    "experience_years": 5
                }
            },
            "data_scientist": {
                "entry": {
                    "technical_skills": ["python", "sql", "statistics", "pandas", "numpy", "matplotlib"],
                    "soft_skills": ["analytical_thinking", "communication", "problem_solving"],
                    "experience_years": 0
                },
                "junior": {
                    "technical_skills": ["python", "sql", "statistics", "pandas", "numpy", "matplotlib", "scikit-learn", "jupyter"],
                    "soft_skills": ["analytical_thinking", "communication", "problem_solving", "presentation"],
                    "experience_years": 1
                },
                "mid": {
                    "technical_skills": ["python", "sql", "statistics", "pandas", "numpy", "matplotlib", "scikit-learn", "tensorflow", "pytorch", "aws"],
                    "soft_skills": ["analytical_thinking", "communication", "problem_solving", "presentation", "business_acumen"],
                    "experience_years": 3
                },
                "senior": {
                    "technical_skills": ["python", "sql", "statistics", "pandas", "numpy", "matplotlib", "scikit-learn", "tensorflow", "pytorch", "aws", "mlops", "spark"],
                    "soft_skills": ["analytical_thinking", "communication", "problem_solving", "presentation", "business_acumen", "leadership"],
                    "experience_years": 5
                }
            }
        }
    
    def _load_skill_mappings(self) -> Dict[str, List[str]]:
        """Load skill mappings and synonyms"""
        return {
            "python": ["python", "py", "python3"],
            "javascript": ["javascript", "js", "node.js", "nodejs", "ecmascript"],
            "react": ["react", "reactjs", "react.js"],
            "sql": ["sql", "mysql", "postgresql", "sqlite", "database"],
            "aws": ["aws", "amazon web services", "ec2", "s3", "lambda"],
            "docker": ["docker", "containerization", "containers"],
            "git": ["git", "github", "gitlab", "version control"],
            "testing": ["testing", "unit testing", "pytest", "jest", "tdd"],
            "machine_learning": ["machine learning", "ml", "scikit-learn", "sklearn"],
            "tensorflow": ["tensorflow", "tf", "keras"],
            "pytorch": ["pytorch", "torch"]
        }
    
    async def analyze_skill_gaps(self, profile: CandidateProfile) -> SkillGapAnalysis:
        """Analyze skill gaps based on target role requirements"""
        try:
            target_role_key = self._normalize_role_name(profile.target_role.title)
            target_level = profile.target_role.level.value
            
            # Get role requirements
            role_reqs = self.role_requirements.get(target_role_key, {}).get(target_level, {})
            if not role_reqs:
                # Fallback to generic analysis
                role_reqs = self._generate_generic_requirements(profile.target_role.title, target_level)
            
            required_skills = role_reqs.get("technical_skills", [])
            candidate_skills = {skill.name.lower(): skill for skill in profile.skills.technical}
            
            skill_gaps = []
            strengths = []
            
            for required_skill in required_skills:
                normalized_skill = self._normalize_skill_name(required_skill)
                candidate_skill = self._find_candidate_skill(normalized_skill, candidate_skills)
                
                if candidate_skill:
                    # Check if skill level is sufficient
                    required_level = self._get_required_skill_level(required_skill, target_level)
                    if self._skill_level_to_numeric(candidate_skill.level) >= self._skill_level_to_numeric(required_level):
                        strengths.append(f"{candidate_skill.name} ({candidate_skill.level.value})")
                    else:
                        # Skill gap exists
                        gap = SkillGap(
                            skill_name=required_skill,
                            required_level=required_level,
                            current_level=candidate_skill.level,
                            severity=self._calculate_gap_severity(candidate_skill.level, required_level),
                            improvement_suggestions=self._generate_improvement_suggestions(required_skill, candidate_skill.level, required_level),
                            estimated_learning_time=self._estimate_learning_time(candidate_skill.level, required_level)
                        )
                        skill_gaps.append(gap)
                else:
                    # Missing skill
                    required_level = self._get_required_skill_level(required_skill, target_level)
                    gap = SkillGap(
                        skill_name=required_skill,
                        required_level=required_level,
                        current_level=None,
                        severity=SkillGapSeverity.HIGH if required_level in [SkillLevel.ADVANCED, SkillLevel.EXPERT] else SkillGapSeverity.MEDIUM,
                        improvement_suggestions=self._generate_improvement_suggestions(required_skill, None, required_level),
                        estimated_learning_time=self._estimate_learning_time(None, required_level)
                    )
                    skill_gaps.append(gap)
            
            # Calculate overall readiness
            overall_readiness = self._calculate_readiness_score(skill_gaps, strengths, len(required_skills))
            readiness_level = self._get_readiness_level(overall_readiness)
            
            # Identify priority areas
            priority_areas = [gap.skill_name for gap in skill_gaps if gap.severity in [SkillGapSeverity.CRITICAL, SkillGapSeverity.HIGH]][:5]
            
            return SkillGapAnalysis(
                target_role=profile.target_role.title,
                target_level=profile.target_role.level,
                skill_gaps=skill_gaps,
                strengths=strengths,
                overall_readiness=overall_readiness,
                readiness_level=readiness_level,
                priority_areas=priority_areas
            )
            
        except Exception as e:
            logger.error(f"Error analyzing skill gaps: {str(e)}")
            raise
    
    async def generate_career_progression(self, profile: CandidateProfile) -> CareerProgressionRecommendation:
        """Generate career progression recommendations"""
        try:
            current_level = self._assess_current_level(profile)
            target_level = profile.target_role.level
            
            progression_steps = []
            current_step = current_level
            step_number = 1
            
            # Generate progression path
            while current_step != target_level:
                next_step = self._get_next_career_step(current_step)
                if next_step == current_step:  # Prevent infinite loop
                    break
                
                step = CareerStep(
                    step_number=step_number,
                    title=self._generate_step_title(profile.target_role.title, next_step),
                    level=next_step,
                    timeline=self._estimate_step_timeline(current_step, next_step),
                    key_requirements=self._get_step_requirements(next_step, profile.target_role.title),
                    skills_to_develop=self._get_skills_to_develop(current_step, next_step, profile.target_role.title)
                )
                progression_steps.append(step)
                
                current_step = next_step
                step_number += 1
            
            # Generate alternative paths
            alternative_paths = self._generate_alternative_paths(profile)
            
            # Generate industry insights
            industry_insights = self._generate_industry_insights(profile.target_role.industry)
            
            # Generate networking suggestions
            networking_suggestions = self._generate_networking_suggestions(profile)
            
            return CareerProgressionRecommendation(
                current_position=f"{current_level.value} level professional",
                target_role=profile.target_role.title,
                progression_path=progression_steps,
                alternative_paths=alternative_paths,
                industry_insights=industry_insights,
                networking_suggestions=networking_suggestions
            )
            
        except Exception as e:
            logger.error(f"Error generating career progression: {str(e)}")
            raise
    
    async def identify_interview_focus_areas(self, profile: CandidateProfile, skill_gaps: Optional[SkillGapAnalysis] = None) -> InterviewFocusAnalysis:
        """Identify key areas to focus on for interview preparation"""
        try:
            if not skill_gaps:
                skill_gaps = await self.analyze_skill_gaps(profile)
            
            primary_focus_areas = []
            secondary_focus_areas = []
            
            # Focus on critical and high-severity gaps
            for gap in skill_gaps.skill_gaps:
                if gap.severity in [SkillGapSeverity.CRITICAL, SkillGapSeverity.HIGH]:
                    focus_area = FocusArea(
                        area=gap.skill_name,
                        importance=0.9 if gap.severity == SkillGapSeverity.CRITICAL else 0.7,
                        reason=f"Critical skill gap - required {gap.required_level.value} level",
                        preparation_time=gap.estimated_learning_time or "2-4 weeks",
                        resources=self._get_learning_resources(gap.skill_name)
                    )
                    primary_focus_areas.append(focus_area)
                elif gap.severity == SkillGapSeverity.MEDIUM:
                    focus_area = FocusArea(
                        area=gap.skill_name,
                        importance=0.5,
                        reason=f"Moderate skill gap - improve to {gap.required_level.value} level",
                        preparation_time=gap.estimated_learning_time or "1-2 weeks",
                        resources=self._get_learning_resources(gap.skill_name)
                    )
                    secondary_focus_areas.append(focus_area)
            
            # Add behavioral focus areas
            behavioral_areas = self._identify_behavioral_focus_areas(profile)
            primary_focus_areas.extend(behavioral_areas)
            
            # Identify weak and strong areas
            weak_areas = [gap.skill_name for gap in skill_gaps.skill_gaps if gap.severity in [SkillGapSeverity.CRITICAL, SkillGapSeverity.HIGH]]
            strong_areas = skill_gaps.strengths[:5]  # Top 5 strengths
            
            # Generate interview strategy
            interview_strategy = self._generate_interview_strategy(profile, skill_gaps)
            
            return InterviewFocusAnalysis(
                primary_focus_areas=primary_focus_areas,
                secondary_focus_areas=secondary_focus_areas,
                weak_areas=weak_areas,
                strong_areas=strong_areas,
                interview_strategy=interview_strategy
            )
            
        except Exception as e:
            logger.error(f"Error identifying interview focus areas: {str(e)}")
            raise
    
    async def generate_preparation_tips(self, profile: CandidateProfile, focus_analysis: Optional[InterviewFocusAnalysis] = None) -> PreparationRecommendations:
        """Generate personalized preparation tips and study plan"""
        try:
            if not focus_analysis:
                focus_analysis = await self.identify_interview_focus_areas(profile)
            
            technical_tips = []
            behavioral_tips = []
            general_tips = []
            
            # Generate technical tips based on focus areas
            for focus_area in focus_analysis.primary_focus_areas:
                if focus_area.area in self._get_technical_skills():
                    tip = PreparationTip(
                        category="Technical",
                        tip=f"Focus on {focus_area.area} - {focus_area.reason}",
                        priority="high",
                        estimated_time=focus_area.preparation_time,
                        resources=focus_area.resources
                    )
                    technical_tips.append(tip)
                else:
                    tip = PreparationTip(
                        category="Behavioral",
                        tip=f"Prepare examples for {focus_area.area} - {focus_area.reason}",
                        priority="high",
                        estimated_time=focus_area.preparation_time,
                        resources=focus_area.resources
                    )
                    behavioral_tips.append(tip)
            
            # Add general preparation tips
            general_tips = self._generate_general_tips(profile)
            
            # Generate study plan
            study_plan = self._generate_study_plan(focus_analysis, profile)
            
            # Generate mock interview suggestions
            mock_interview_suggestions = self._generate_mock_interview_suggestions(profile)
            
            return PreparationRecommendations(
                technical_tips=technical_tips,
                behavioral_tips=behavioral_tips,
                general_tips=general_tips,
                study_plan=study_plan,
                mock_interview_suggestions=mock_interview_suggestions
            )
            
        except Exception as e:
            logger.error(f"Error generating preparation tips: {str(e)}")
            raise
    
    async def track_progress(self, profile: CandidateProfile, previous_analysis: Optional[ProfileAnalysisResult] = None) -> ProgressTrackingData:
        """Track preparation progress and generate metrics"""
        try:
            # Calculate overall progress
            overall_progress = 0.0
            if previous_analysis and previous_analysis.skill_gap_analysis:
                # Compare current readiness with previous
                current_analysis = await self.analyze_skill_gaps(profile)
                previous_readiness = previous_analysis.skill_gap_analysis.overall_readiness
                current_readiness = current_analysis.overall_readiness
                overall_progress = min(1.0, current_readiness / max(previous_readiness, 0.1))
            else:
                # First analysis - base progress on current readiness
                current_analysis = await self.analyze_skill_gaps(profile)
                overall_progress = current_analysis.overall_readiness
            
            # Calculate skill progress
            skill_progress = {}
            for skill in profile.skills.technical:
                skill_progress[skill.name] = self._skill_level_to_numeric(skill.level) / 4.0  # Normalize to 0-1
            
            # Generate preparation metrics
            preparation_metrics = [
                ProgressMetric(
                    metric_name="Overall Readiness",
                    current_value=overall_progress * 100,
                    target_value=85.0,
                    unit="percentage",
                    trend="improving" if overall_progress > 0.5 else "stable",
                    last_updated=datetime.now()
                ),
                ProgressMetric(
                    metric_name="Skills Covered",
                    current_value=len(profile.skills.technical),
                    target_value=10.0,
                    unit="count",
                    trend="improving",
                    last_updated=datetime.now()
                )
            ]
            
            # Generate milestones
            milestones_achieved = self._get_achieved_milestones(profile, overall_progress)
            upcoming_milestones = self._get_upcoming_milestones(profile, overall_progress)
            
            # Generate progress-based recommendations
            recommendations = self._generate_progress_recommendations(profile, overall_progress)
            
            return ProgressTrackingData(
                overall_progress=overall_progress,
                skill_progress=skill_progress,
                preparation_metrics=preparation_metrics,
                milestones_achieved=milestones_achieved,
                upcoming_milestones=upcoming_milestones,
                recommendations=recommendations
            )
            
        except Exception as e:
            logger.error(f"Error tracking progress: {str(e)}")
            raise
    
    async def generate_dashboard_data(self, profile: CandidateProfile) -> AnalysisDashboardData:
        """Generate dashboard data for profile insights"""
        try:
            skill_gaps = await self.analyze_skill_gaps(profile)
            focus_analysis = await self.identify_interview_focus_areas(profile, skill_gaps)
            progress_data = await self.track_progress(profile)
            
            critical_gaps_count = len([gap for gap in skill_gaps.skill_gaps if gap.severity == SkillGapSeverity.CRITICAL])
            focus_areas = [area.area for area in focus_analysis.primary_focus_areas[:5]]
            next_steps = progress_data.recommendations[:3]
            
            return AnalysisDashboardData(
                profile_id=profile.id or "unknown",
                overall_readiness=skill_gaps.overall_readiness,
                skill_gaps_count=len(skill_gaps.skill_gaps),
                critical_gaps_count=critical_gaps_count,
                preparation_progress=progress_data.overall_progress,
                focus_areas=focus_areas,
                next_steps=next_steps,
                last_analysis_date=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error generating dashboard data: {str(e)}")
            raise
    
    # Helper methods
    def _normalize_role_name(self, role_title: str) -> str:
        """Normalize role name for lookup"""
        role_mappings = {
            "software engineer": "software_engineer",
            "software developer": "software_engineer",
            "full stack developer": "software_engineer",
            "backend developer": "software_engineer",
            "frontend developer": "software_engineer",
            "data scientist": "data_scientist",
            "machine learning engineer": "data_scientist",
            "data analyst": "data_scientist"
        }
        return role_mappings.get(role_title.lower(), "software_engineer")
    
    def _normalize_skill_name(self, skill_name: str) -> str:
        """Normalize skill name for comparison"""
        skill_lower = skill_name.lower()
        for normalized, variants in self.skill_mappings.items():
            if skill_lower in variants:
                return normalized
        return skill_lower
    
    def _find_candidate_skill(self, skill_name: str, candidate_skills: Dict[str, TechnicalSkill]) -> Optional[TechnicalSkill]:
        """Find candidate skill by normalized name"""
        # Direct match
        if skill_name in candidate_skills:
            return candidate_skills[skill_name]
        
        # Check variants
        for candidate_skill_name, skill_obj in candidate_skills.items():
            if self._normalize_skill_name(candidate_skill_name) == skill_name:
                return skill_obj
        
        return None
    
    def _skill_level_to_numeric(self, level: SkillLevel) -> int:
        """Convert skill level to numeric value"""
        level_map = {
            SkillLevel.BEGINNER: 1,
            SkillLevel.INTERMEDIATE: 2,
            SkillLevel.ADVANCED: 3,
            SkillLevel.EXPERT: 4
        }
        return level_map.get(level, 1)
    
    def _get_required_skill_level(self, skill: str, target_level: str) -> SkillLevel:
        """Get required skill level based on role level"""
        level_mappings = {
            "entry": SkillLevel.BEGINNER,
            "junior": SkillLevel.INTERMEDIATE,
            "mid": SkillLevel.INTERMEDIATE,
            "senior": SkillLevel.ADVANCED,
            "lead": SkillLevel.EXPERT,
            "principal": SkillLevel.EXPERT
        }
        return level_mappings.get(target_level, SkillLevel.INTERMEDIATE)
    
    def _calculate_gap_severity(self, current_level: Optional[SkillLevel], required_level: SkillLevel) -> SkillGapSeverity:
        """Calculate severity of skill gap"""
        if not current_level:
            return SkillGapSeverity.HIGH if required_level in [SkillLevel.ADVANCED, SkillLevel.EXPERT] else SkillGapSeverity.MEDIUM
        
        gap = self._skill_level_to_numeric(required_level) - self._skill_level_to_numeric(current_level)
        
        if gap >= 3:
            return SkillGapSeverity.CRITICAL
        elif gap == 2:
            return SkillGapSeverity.HIGH
        elif gap == 1:
            return SkillGapSeverity.MEDIUM
        else:
            return SkillGapSeverity.LOW
    
    def _generate_improvement_suggestions(self, skill: str, current_level: Optional[SkillLevel], required_level: SkillLevel) -> List[str]:
        """Generate improvement suggestions for a skill"""
        suggestions = []
        
        if not current_level:
            suggestions.append(f"Start with basic {skill} tutorials and documentation")
            suggestions.append(f"Practice {skill} through hands-on projects")
        else:
            suggestions.append(f"Advance from {current_level.value} to {required_level.value} level in {skill}")
            suggestions.append(f"Work on more complex {skill} projects")
        
        suggestions.append(f"Take online courses or certifications in {skill}")
        suggestions.append(f"Join {skill} communities and forums")
        
        return suggestions
    
    def _estimate_learning_time(self, current_level: Optional[SkillLevel], required_level: SkillLevel) -> str:
        """Estimate time needed to bridge skill gap"""
        if not current_level:
            level_diff = self._skill_level_to_numeric(required_level)
        else:
            level_diff = self._skill_level_to_numeric(required_level) - self._skill_level_to_numeric(current_level)
        
        time_estimates = {
            1: "2-4 weeks",
            2: "1-2 months",
            3: "2-3 months",
            4: "3-4 months"
        }
        
        return time_estimates.get(level_diff, "1-2 months")
    
    def _calculate_readiness_score(self, skill_gaps: List[SkillGap], strengths: List[str], total_required: int) -> float:
        """Calculate overall readiness score"""
        if total_required == 0:
            return 1.0
        
        # Start with base score
        base_score = len(strengths) / total_required
        
        # Penalize for gaps
        gap_penalty = 0.0
        for gap in skill_gaps:
            if gap.severity == SkillGapSeverity.CRITICAL:
                gap_penalty += 0.2
            elif gap.severity == SkillGapSeverity.HIGH:
                gap_penalty += 0.1
            elif gap.severity == SkillGapSeverity.MEDIUM:
                gap_penalty += 0.05
        
        readiness = max(0.0, min(1.0, base_score - gap_penalty))
        return readiness
    
    def _get_readiness_level(self, score: float) -> str:
        """Get readiness level description"""
        if score >= 0.8:
            return "Highly Ready"
        elif score >= 0.6:
            return "Moderately Ready"
        elif score >= 0.4:
            return "Needs Preparation"
        else:
            return "Significant Preparation Required"
    
    def _generate_generic_requirements(self, role_title: str, level: str) -> Dict[str, Any]:
        """Generate generic requirements for unknown roles"""
        return {
            "technical_skills": ["communication", "problem_solving", "teamwork"],
            "soft_skills": ["leadership", "time_management"],
            "experience_years": 2
        }
    
    def _assess_current_level(self, profile: CandidateProfile) -> ExperienceLevel:
        """Assess candidate's current experience level"""
        years = profile.experience.total_years
        
        if years < 1:
            return ExperienceLevel.ENTRY
        elif years < 3:
            return ExperienceLevel.JUNIOR
        elif years < 5:
            return ExperienceLevel.MID
        elif years < 8:
            return ExperienceLevel.SENIOR
        else:
            return ExperienceLevel.LEAD
    
    def _get_next_career_step(self, current_level: ExperienceLevel) -> ExperienceLevel:
        """Get next career step"""
        progression = {
            ExperienceLevel.ENTRY: ExperienceLevel.JUNIOR,
            ExperienceLevel.JUNIOR: ExperienceLevel.MID,
            ExperienceLevel.MID: ExperienceLevel.SENIOR,
            ExperienceLevel.SENIOR: ExperienceLevel.LEAD,
            ExperienceLevel.LEAD: ExperienceLevel.PRINCIPAL,
            ExperienceLevel.PRINCIPAL: ExperienceLevel.EXECUTIVE
        }
        return progression.get(current_level, current_level)
    
    def _generate_step_title(self, base_role: str, level: ExperienceLevel) -> str:
        """Generate step title for career progression"""
        level_prefixes = {
            ExperienceLevel.ENTRY: "Entry-level",
            ExperienceLevel.JUNIOR: "Junior",
            ExperienceLevel.MID: "Mid-level",
            ExperienceLevel.SENIOR: "Senior",
            ExperienceLevel.LEAD: "Lead",
            ExperienceLevel.PRINCIPAL: "Principal"
        }
        prefix = level_prefixes.get(level, "")
        return f"{prefix} {base_role}".strip()
    
    def _estimate_step_timeline(self, current_level: ExperienceLevel, next_level: ExperienceLevel) -> str:
        """Estimate timeline for career step"""
        timelines = {
            (ExperienceLevel.ENTRY, ExperienceLevel.JUNIOR): "6-12 months",
            (ExperienceLevel.JUNIOR, ExperienceLevel.MID): "1-2 years",
            (ExperienceLevel.MID, ExperienceLevel.SENIOR): "2-3 years",
            (ExperienceLevel.SENIOR, ExperienceLevel.LEAD): "3-5 years"
        }
        return timelines.get((current_level, next_level), "2-3 years")
    
    def _get_step_requirements(self, level: ExperienceLevel, role: str) -> List[str]:
        """Get requirements for career step"""
        requirements = {
            ExperienceLevel.JUNIOR: ["Basic technical skills", "1+ years experience", "Team collaboration"],
            ExperienceLevel.MID: ["Intermediate technical skills", "3+ years experience", "Project ownership"],
            ExperienceLevel.SENIOR: ["Advanced technical skills", "5+ years experience", "Mentoring abilities", "System design"],
            ExperienceLevel.LEAD: ["Expert technical skills", "8+ years experience", "Team leadership", "Strategic thinking"]
        }
        return requirements.get(level, ["Professional development", "Continuous learning"])
    
    def _get_skills_to_develop(self, current_level: ExperienceLevel, next_level: ExperienceLevel, role: str) -> List[str]:
        """Get skills to develop for next career step"""
        return [
            "Technical depth in core technologies",
            "Leadership and communication skills",
            "System design and architecture",
            "Project management",
            "Mentoring and coaching"
        ]
    
    def _generate_alternative_paths(self, profile: CandidateProfile) -> List[str]:
        """Generate alternative career paths"""
        return [
            "Technical Specialist Track",
            "Management Track",
            "Product Management",
            "Consulting",
            "Entrepreneurship"
        ]
    
    def _generate_industry_insights(self, industry: Optional[str]) -> List[str]:
        """Generate industry-specific insights"""
        return [
            "Industry is experiencing rapid growth in AI/ML roles",
            "Remote work opportunities are increasing",
            "Emphasis on cloud technologies and DevOps",
            "Soft skills becoming increasingly important"
        ]
    
    def _generate_networking_suggestions(self, profile: CandidateProfile) -> List[str]:
        """Generate networking suggestions"""
        return [
            "Join professional associations in your field",
            "Attend industry conferences and meetups",
            "Engage with professionals on LinkedIn",
            "Contribute to open source projects",
            "Participate in online communities and forums"
        ]
    
    def _identify_behavioral_focus_areas(self, profile: CandidateProfile) -> List[FocusArea]:
        """Identify behavioral focus areas"""
        return [
            FocusArea(
                area="Leadership Examples",
                importance=0.8,
                reason="Important for senior roles",
                preparation_time="1 week",
                resources=["STAR method examples", "Leadership scenarios"]
            ),
            FocusArea(
                area="Problem Solving",
                importance=0.7,
                reason="Core competency for technical roles",
                preparation_time="1 week",
                resources=["Technical problem examples", "Case studies"]
            )
        ]
    
    def _generate_interview_strategy(self, profile: CandidateProfile, skill_gaps: SkillGapAnalysis) -> str:
        """Generate overall interview strategy"""
        if skill_gaps.overall_readiness >= 0.7:
            return "Focus on highlighting your strengths and demonstrating deep knowledge in your core competencies."
        else:
            return "Prepare thoroughly for technical questions and be honest about areas you're still developing."
    
    def _get_technical_skills(self) -> List[str]:
        """Get list of technical skills"""
        return list(self.skill_mappings.keys())
    
    def _get_learning_resources(self, skill: str) -> List[str]:
        """Get learning resources for a skill"""
        resources = {
            "python": ["Python.org tutorials", "Codecademy Python course", "Real Python"],
            "javascript": ["MDN Web Docs", "JavaScript.info", "FreeCodeCamp"],
            "react": ["React official docs", "React tutorial", "Scrimba React course"],
            "sql": ["W3Schools SQL", "SQLBolt", "Mode Analytics SQL tutorial"]
        }
        return resources.get(skill, ["Online courses", "Official documentation", "Practice projects"])
    
    def _generate_general_tips(self, profile: CandidateProfile) -> List[PreparationTip]:
        """Generate general preparation tips"""
        return [
            PreparationTip(
                category="General",
                tip="Practice explaining your projects clearly and concisely",
                priority="high",
                estimated_time="1 week",
                resources=["STAR method", "Elevator pitch examples"]
            ),
            PreparationTip(
                category="General",
                tip="Research the company and role thoroughly",
                priority="high",
                estimated_time="2-3 hours per company",
                resources=["Company website", "Glassdoor", "LinkedIn"]
            ),
            PreparationTip(
                category="General",
                tip="Prepare thoughtful questions to ask the interviewer",
                priority="medium",
                estimated_time="30 minutes",
                resources=["Question examples", "Company research"]
            )
        ]
    
    def _generate_study_plan(self, focus_analysis: InterviewFocusAnalysis, profile: CandidateProfile) -> Dict[str, List[str]]:
        """Generate week-by-week study plan"""
        return {
            "Week 1": [
                "Review fundamental concepts",
                "Practice coding problems",
                "Prepare STAR method examples"
            ],
            "Week 2": [
                "Focus on weak areas identified in analysis",
                "Mock technical interviews",
                "Research target companies"
            ],
            "Week 3": [
                "Advanced topics and system design",
                "Behavioral interview practice",
                "Final preparation and review"
            ]
        }
    
    def _generate_mock_interview_suggestions(self, profile: CandidateProfile) -> List[str]:
        """Generate mock interview suggestions"""
        return [
            "Practice with peers or mentors",
            "Use online platforms like Pramp or InterviewBuddy",
            "Record yourself answering common questions",
            "Time yourself on coding problems",
            "Practice whiteboarding or screen sharing"
        ]
    
    def _get_achieved_milestones(self, profile: CandidateProfile, progress: float) -> List[str]:
        """Get achieved milestones based on progress"""
        milestones = []
        if progress >= 0.2:
            milestones.append("Completed profile assessment")
        if progress >= 0.4:
            milestones.append("Identified key skill gaps")
        if progress >= 0.6:
            milestones.append("Developed study plan")
        if progress >= 0.8:
            milestones.append("Ready for interviews")
        return milestones
    
    def _get_upcoming_milestones(self, profile: CandidateProfile, progress: float) -> List[str]:
        """Get upcoming milestones"""
        milestones = []
        if progress < 0.4:
            milestones.append("Complete skill gap analysis")
        if progress < 0.6:
            milestones.append("Finish technical preparation")
        if progress < 0.8:
            milestones.append("Complete mock interviews")
        if progress < 1.0:
            milestones.append("Schedule real interviews")
        return milestones
    
    def _generate_progress_recommendations(self, profile: CandidateProfile, progress: float) -> List[str]:
        """Generate progress-based recommendations"""
        recommendations = []
        
        if progress < 0.3:
            recommendations.append("Focus on addressing critical skill gaps first")
            recommendations.append("Set up a structured study schedule")
        elif progress < 0.6:
            recommendations.append("Continue with technical preparation")
            recommendations.append("Start practicing behavioral questions")
        elif progress < 0.8:
            recommendations.append("Schedule mock interviews")
            recommendations.append("Research target companies")
        else:
            recommendations.append("You're ready to start applying!")
            recommendations.append("Schedule real interviews")
        
        return recommendations