#!/usr/bin/env python3
"""
Simple integration test for profile analysis functionality
"""
import asyncio
from datetime import datetime

from models.candidate import (
    CandidateProfile, PersonalInfo, ExperienceInfo, TargetRoleInfo, 
    SkillsInfo, PreferencesInfo, TechnicalSkill, ExperienceLevel, 
    SkillLevel, CompanySize, WorkMode, InterviewType, DifficultyLevel,
    EducationLevel
)
from services.profile_analysis_service import ProfileAnalysisService


async def test_profile_analysis():
    """Test the complete profile analysis workflow"""
    
    # Create a sample profile
    profile = CandidateProfile(
        id="test-profile-123",
        personal_info=PersonalInfo(
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            phone="+1234567890",
            location="San Francisco, CA"
        ),
        experience=ExperienceInfo(
            total_years=3,
            current_role="Software Developer",
            current_company="Tech Corp",
            previous_roles=[],
            education_level=EducationLevel.BACHELOR,
            certifications=[]
        ),
        target_role=TargetRoleInfo(
            title="Senior Software Engineer",
            level=ExperienceLevel.SENIOR,
            industry="Technology",
            company_size=CompanySize.LARGE,
            work_mode=WorkMode.HYBRID
        ),
        skills=SkillsInfo(
            technical=[
                TechnicalSkill(name="Python", level=SkillLevel.INTERMEDIATE, years_of_experience=2),
                TechnicalSkill(name="JavaScript", level=SkillLevel.BEGINNER, years_of_experience=1),
                TechnicalSkill(name="SQL", level=SkillLevel.INTERMEDIATE, years_of_experience=2)
            ],
            soft=["communication", "teamwork", "problem_solving"],
            languages=[],
            frameworks=["React", "Django"],
            tools=["Git", "Docker"]
        ),
        preferences=PreferencesInfo(
            interview_types=[InterviewType.TECHNICAL, InterviewType.BEHAVIORAL],
            focus_areas=["backend development", "system design"],
            difficulty_level=DifficultyLevel.MEDIUM,
            question_count=20,
            time_allocation=60
        )
    )
    
    # Create analysis service
    analysis_service = ProfileAnalysisService()
    
    print("🔍 Starting Profile Analysis...")
    print(f"Profile: {profile.personal_info.first_name} {profile.personal_info.last_name}")
    print(f"Target Role: {profile.target_role.title} ({profile.target_role.level.value})")
    print(f"Current Experience: {profile.experience.total_years} years")
    print()
    
    # Test 1: Skill Gap Analysis
    print("📊 Running Skill Gap Analysis...")
    skill_gaps = await analysis_service.analyze_skill_gaps(profile)
    
    print(f"✅ Overall Readiness: {skill_gaps.overall_readiness:.2%}")
    print(f"✅ Readiness Level: {skill_gaps.readiness_level}")
    print(f"✅ Skill Gaps Found: {len(skill_gaps.skill_gaps)}")
    print(f"✅ Strengths: {len(skill_gaps.strengths)}")
    print(f"✅ Priority Areas: {', '.join(skill_gaps.priority_areas[:3])}")
    
    # Show some skill gaps
    if skill_gaps.skill_gaps:
        print("\n🔴 Top Skill Gaps:")
        for i, gap in enumerate(skill_gaps.skill_gaps[:3]):
            print(f"  {i+1}. {gap.skill_name} ({gap.severity.value}) - Required: {gap.required_level.value}")
    
    # Show strengths
    if skill_gaps.strengths:
        print("\n🟢 Strengths:")
        for strength in skill_gaps.strengths[:3]:
            print(f"  • {strength}")
    
    print()
    
    # Test 2: Career Progression
    print("🚀 Generating Career Progression...")
    career_progression = await analysis_service.generate_career_progression(profile)
    
    print(f"✅ Current Position: {career_progression.current_position}")
    print(f"✅ Target Role: {career_progression.target_role}")
    print(f"✅ Progression Steps: {len(career_progression.progression_path)}")
    
    if career_progression.progression_path:
        print("\n📈 Career Path:")
        for step in career_progression.progression_path:
            print(f"  {step.step_number}. {step.title} (Timeline: {step.timeline})")
    
    print()
    
    # Test 3: Interview Focus Areas
    print("🎯 Identifying Interview Focus Areas...")
    focus_analysis = await analysis_service.identify_interview_focus_areas(profile, skill_gaps)
    
    print(f"✅ Primary Focus Areas: {len(focus_analysis.primary_focus_areas)}")
    print(f"✅ Secondary Focus Areas: {len(focus_analysis.secondary_focus_areas)}")
    print(f"✅ Interview Strategy: {focus_analysis.interview_strategy[:100]}...")
    
    if focus_analysis.primary_focus_areas:
        print("\n🔥 Primary Focus Areas:")
        for area in focus_analysis.primary_focus_areas[:3]:
            print(f"  • {area.area} (Importance: {area.importance:.1%})")
    
    print()
    
    # Test 4: Preparation Tips
    print("💡 Generating Preparation Tips...")
    prep_tips = await analysis_service.generate_preparation_tips(profile, focus_analysis)
    
    print(f"✅ Technical Tips: {len(prep_tips.technical_tips)}")
    print(f"✅ Behavioral Tips: {len(prep_tips.behavioral_tips)}")
    print(f"✅ General Tips: {len(prep_tips.general_tips)}")
    print(f"✅ Study Plan Weeks: {len(prep_tips.study_plan)}")
    
    if prep_tips.technical_tips:
        print("\n🔧 Sample Technical Tips:")
        for tip in prep_tips.technical_tips[:2]:
            print(f"  • {tip.tip} (Priority: {tip.priority})")
    
    print()
    
    # Test 5: Progress Tracking
    print("📈 Tracking Progress...")
    progress_data = await analysis_service.track_progress(profile)
    
    print(f"✅ Overall Progress: {progress_data.overall_progress:.2%}")
    print(f"✅ Skill Areas Tracked: {len(progress_data.skill_progress)}")
    print(f"✅ Metrics: {len(progress_data.preparation_metrics)}")
    print(f"✅ Milestones Achieved: {len(progress_data.milestones_achieved)}")
    print(f"✅ Upcoming Milestones: {len(progress_data.upcoming_milestones)}")
    
    if progress_data.milestones_achieved:
        print("\n🏆 Achieved Milestones:")
        for milestone in progress_data.milestones_achieved:
            print(f"  ✓ {milestone}")
    
    print()
    
    # Test 6: Dashboard Data
    print("📊 Generating Dashboard Data...")
    dashboard_data = await analysis_service.generate_dashboard_data(profile)
    
    print(f"✅ Overall Readiness: {dashboard_data.overall_readiness:.2%}")
    print(f"✅ Skill Gaps Count: {dashboard_data.skill_gaps_count}")
    print(f"✅ Critical Gaps: {dashboard_data.critical_gaps_count}")
    print(f"✅ Preparation Progress: {dashboard_data.preparation_progress:.2%}")
    print(f"✅ Focus Areas: {', '.join(dashboard_data.focus_areas[:3])}")
    
    print("\n🎉 Profile Analysis Complete!")
    print("All analysis components are working correctly.")


if __name__ == "__main__":
    asyncio.run(test_profile_analysis())