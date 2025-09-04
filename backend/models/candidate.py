"""
Pydantic models for candidate profile data validation
"""
from datetime import datetime
from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, EmailStr, Field, field_validator, validator


class EducationLevel(str, Enum):
    HIGH_SCHOOL = "high_school"
    ASSOCIATE = "associate"
    BACHELOR = "bachelor"
    MASTER = "master"
    PHD = "phd"
    BOOTCAMP = "bootcamp"
    SELF_TAUGHT = "self_taught"


class ExperienceLevel(str, Enum):
    ENTRY = "entry"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    PRINCIPAL = "principal"
    EXECUTIVE = "executive"


class CompanySize(str, Enum):
    STARTUP = "startup"
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    ENTERPRISE = "enterprise"


class WorkMode(str, Enum):
    REMOTE = "remote"
    HYBRID = "hybrid"
    ONSITE = "onsite"


class SkillLevel(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class LanguageProficiency(str, Enum):
    BASIC = "basic"
    CONVERSATIONAL = "conversational"
    FLUENT = "fluent"
    NATIVE = "native"


class InterviewType(str, Enum):
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"
    SYSTEM_DESIGN = "system_design"
    CODING = "coding"
    CASE_STUDY = "case_study"


class DifficultyLevel(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class PersonalInfo(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(None, pattern=r'^\+?[\d\s\-\(\)]+$')
    location: Optional[str] = Field(None, max_length=200)
    linkedin_url: Optional[str] = Field(None, pattern=r'^https?://.*linkedin\.com/.*')
    github_url: Optional[str] = Field(None, pattern=r'^https?://.*github\.com/.*')

    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v):
        if v and len(v.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')) < 10:
            raise ValueError('Phone number must be at least 10 digits')
        return v


class PreviousRole(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    company: str = Field(..., min_length=1, max_length=200)
    duration: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=2000)
    technologies: List[str] = Field(default_factory=list)

    @field_validator('technologies')
    @classmethod
    def validate_technologies(cls, v):
        return [tech.strip() for tech in v if tech.strip()]


class ExperienceInfo(BaseModel):
    total_years: int = Field(..., ge=0, le=50)
    current_role: Optional[str] = Field(None, max_length=200)
    current_company: Optional[str] = Field(None, max_length=200)
    previous_roles: List[PreviousRole] = Field(default_factory=list)
    education_level: EducationLevel
    certifications: List[str] = Field(default_factory=list)

    @field_validator('certifications')
    @classmethod
    def validate_certifications(cls, v):
        return [cert.strip() for cert in v if cert.strip()]


class SalaryRange(BaseModel):
    min: int = Field(..., ge=0)
    max: int = Field(..., ge=0)
    currency: str = Field(..., min_length=3, max_length=3)

    @field_validator('max')
    @classmethod
    def validate_salary_range(cls, v, info):
        if info.data.get('min') is not None and v < info.data['min']:
            raise ValueError('Maximum salary must be greater than or equal to minimum salary')
        return v


class TargetRoleInfo(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    level: ExperienceLevel
    industry: Optional[str] = Field(None, max_length=100)
    company_size: Optional[CompanySize] = None
    work_mode: WorkMode
    expected_salary: Optional[SalaryRange] = None


class TechnicalSkill(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    level: SkillLevel
    years_of_experience: int = Field(..., ge=0, le=50)


class LanguageSkill(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    proficiency: LanguageProficiency


class SkillsInfo(BaseModel):
    technical: List[TechnicalSkill] = Field(default_factory=list)
    soft: List[str] = Field(default_factory=list)
    languages: List[LanguageSkill] = Field(default_factory=list)
    frameworks: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)

    @field_validator('soft', 'frameworks', 'tools')
    @classmethod
    def validate_string_lists(cls, v):
        return [item.strip() for item in v if item.strip()]


class PreferencesInfo(BaseModel):
    interview_types: List[InterviewType] = Field(..., min_items=1)
    focus_areas: List[str] = Field(default_factory=list)
    difficulty_level: DifficultyLevel
    question_count: int = Field(..., ge=5, le=100)
    time_allocation: Optional[int] = Field(None, ge=15, le=300)  # minutes

    @field_validator('focus_areas')
    @classmethod
    def validate_focus_areas(cls, v):
        return [area.strip() for area in v if area.strip()]


class CandidateProfile(BaseModel):
    id: Optional[str] = None
    personal_info: PersonalInfo
    experience: ExperienceInfo
    target_role: TargetRoleInfo
    skills: SkillsInfo
    preferences: PreferencesInfo
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class CandidateProfileCreate(BaseModel):
    personal_info: PersonalInfo
    experience: ExperienceInfo
    target_role: TargetRoleInfo
    skills: SkillsInfo
    preferences: PreferencesInfo


class PersonalInfoUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, pattern=r'^\+?[\d\s\-\(\)]+$')
    location: Optional[str] = Field(None, max_length=200)
    linkedin_url: Optional[str] = Field(None, pattern=r'^https?://.*linkedin\.com/.*')
    github_url: Optional[str] = Field(None, pattern=r'^https?://.*github\.com/.*')


class ExperienceInfoUpdate(BaseModel):
    total_years: Optional[int] = Field(None, ge=0, le=50)
    current_role: Optional[str] = Field(None, max_length=200)
    current_company: Optional[str] = Field(None, max_length=200)
    previous_roles: Optional[List[PreviousRole]] = None
    education_level: Optional[EducationLevel] = None
    certifications: Optional[List[str]] = None


class TargetRoleInfoUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    level: Optional[ExperienceLevel] = None
    industry: Optional[str] = Field(None, max_length=100)
    company_size: Optional[CompanySize] = None
    work_mode: Optional[WorkMode] = None
    expected_salary: Optional[SalaryRange] = None


class SkillsInfoUpdate(BaseModel):
    technical: Optional[List[TechnicalSkill]] = None
    soft: Optional[List[str]] = None
    languages: Optional[List[LanguageSkill]] = None
    frameworks: Optional[List[str]] = None
    tools: Optional[List[str]] = None


class PreferencesInfoUpdate(BaseModel):
    interview_types: Optional[List[InterviewType]] = None
    focus_areas: Optional[List[str]] = None
    difficulty_level: Optional[DifficultyLevel] = None
    question_count: Optional[int] = Field(None, ge=5, le=100)
    time_allocation: Optional[int] = Field(None, ge=15, le=300)


class CandidateProfileUpdate(BaseModel):
    personal_info: Optional[PersonalInfoUpdate] = None
    experience: Optional[ExperienceInfoUpdate] = None
    target_role: Optional[TargetRoleInfoUpdate] = None
    skills: Optional[SkillsInfoUpdate] = None
    preferences: Optional[PreferencesInfoUpdate] = None


class CandidateProfileResponse(BaseModel):
    id: str
    personal_info: PersonalInfo
    experience: ExperienceInfo
    target_role: TargetRoleInfo
    skills: SkillsInfo
    preferences: PreferencesInfo
    created_at: datetime
    updated_at: datetime

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }