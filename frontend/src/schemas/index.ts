// Zod validation schemas for form validation
import { z } from 'zod';
import {
    EducationLevel,
    ExperienceLevel,
    CompanySize,
    WorkMode,
    SkillLevel,
    LanguageProficiency,
    InterviewType,
    DifficultyLevel,
    DocumentType,
    QuestionCategory,
    QuestionType,
    PersonaType
} from '../types';

// Personal Info Schema
export const personalInfoSchema = z.object({
    firstName: z.string()
        .min(1, 'First name is required')
        .max(100, 'First name must be less than 100 characters')
        .regex(/^[a-zA-Z\s'-]+$/, 'First name can only contain letters, spaces, hyphens, and apostrophes'),

    lastName: z.string()
        .min(1, 'Last name is required')
        .max(100, 'Last name must be less than 100 characters')
        .regex(/^[a-zA-Z\s'-]+$/, 'Last name can only contain letters, spaces, hyphens, and apostrophes'),

    email: z.string()
        .email('Please enter a valid email address')
        .max(254, 'Email must be less than 254 characters'),

    phone: z.string()
        .regex(/^\+?[\d\s\-\(\)]+$/, 'Please enter a valid phone number')
        .min(10, 'Phone number must be at least 10 digits')
        .optional()
        .or(z.literal('')),

    location: z.string()
        .max(200, 'Location must be less than 200 characters')
        .optional()
        .or(z.literal('')),

    linkedinUrl: z.string()
        .url('Please enter a valid LinkedIn URL')
        .regex(/linkedin\.com/, 'Must be a LinkedIn URL')
        .optional()
        .or(z.literal('')),

    githubUrl: z.string()
        .url('Please enter a valid GitHub URL')
        .regex(/github\.com/, 'Must be a GitHub URL')
        .optional()
        .or(z.literal(''))
});

// Previous Role Schema
export const previousRoleSchema = z.object({
    title: z.string()
        .min(1, 'Job title is required')
        .max(200, 'Job title must be less than 200 characters'),

    company: z.string()
        .min(1, 'Company name is required')
        .max(200, 'Company name must be less than 200 characters'),

    duration: z.string()
        .min(1, 'Duration is required')
        .max(100, 'Duration must be less than 100 characters'),

    description: z.string()
        .max(2000, 'Description must be less than 2000 characters')
        .optional()
        .or(z.literal('')),

    technologies: z.array(z.string().min(1)).default([])
});

// Experience Info Schema
export const experienceInfoSchema = z.object({
    totalYears: z.number()
        .min(0, 'Total years must be 0 or greater')
        .max(50, 'Total years must be 50 or less')
        .int('Total years must be a whole number'),

    currentRole: z.string()
        .max(200, 'Current role must be less than 200 characters')
        .optional()
        .or(z.literal('')),

    currentCompany: z.string()
        .max(200, 'Current company must be less than 200 characters')
        .optional()
        .or(z.literal('')),

    previousRoles: z.array(previousRoleSchema).default([]),

    educationLevel: z.nativeEnum(EducationLevel, {
        errorMap: () => ({ message: 'Please select a valid education level' })
    }),

    certifications: z.array(z.string().min(1)).default([])
});

// Salary Range Schema
export const salaryRangeSchema = z.object({
    min: z.number()
        .min(0, 'Minimum salary must be 0 or greater')
        .int('Minimum salary must be a whole number'),

    max: z.number()
        .min(0, 'Maximum salary must be 0 or greater')
        .int('Maximum salary must be a whole number'),

    currency: z.string()
        .length(3, 'Currency code must be 3 characters')
        .regex(/^[A-Z]{3}$/, 'Currency code must be uppercase letters')
}).refine(data => data.max >= data.min, {
    message: 'Maximum salary must be greater than or equal to minimum salary',
    path: ['max']
});

// Target Role Info Schema
export const targetRoleInfoSchema = z.object({
    title: z.string()
        .min(1, 'Target role title is required')
        .max(200, 'Target role title must be less than 200 characters'),

    level: z.nativeEnum(ExperienceLevel, {
        errorMap: () => ({ message: 'Please select a valid experience level' })
    }),

    industry: z.string()
        .max(100, 'Industry must be less than 100 characters')
        .optional()
        .or(z.literal('')),

    companySize: z.nativeEnum(CompanySize).optional(),

    workMode: z.nativeEnum(WorkMode, {
        errorMap: () => ({ message: 'Please select a valid work mode' })
    }),

    expectedSalary: salaryRangeSchema.optional()
});

// Technical Skill Schema
export const technicalSkillSchema = z.object({
    name: z.string()
        .min(1, 'Skill name is required')
        .max(100, 'Skill name must be less than 100 characters'),

    level: z.nativeEnum(SkillLevel, {
        errorMap: () => ({ message: 'Please select a valid skill level' })
    }),

    yearsOfExperience: z.number()
        .min(0, 'Years of experience must be 0 or greater')
        .max(50, 'Years of experience must be 50 or less')
        .int('Years of experience must be a whole number')
});

// Language Skill Schema
export const languageSkillSchema = z.object({
    name: z.string()
        .min(1, 'Language name is required')
        .max(50, 'Language name must be less than 50 characters'),

    proficiency: z.nativeEnum(LanguageProficiency, {
        errorMap: () => ({ message: 'Please select a valid proficiency level' })
    })
});

// Skills Info Schema
export const skillsInfoSchema = z.object({
    technical: z.array(technicalSkillSchema).default([]),
    soft: z.array(z.string().min(1)).default([]),
    languages: z.array(languageSkillSchema).default([]),
    frameworks: z.array(z.string().min(1)).default([]),
    tools: z.array(z.string().min(1)).default([])
});

// Preferences Info Schema
export const preferencesInfoSchema = z.object({
    interviewTypes: z.array(z.nativeEnum(InterviewType))
        .min(1, 'Please select at least one interview type'),

    focusAreas: z.array(z.string().min(1)).default([]),

    difficultyLevel: z.nativeEnum(DifficultyLevel, {
        errorMap: () => ({ message: 'Please select a valid difficulty level' })
    }),

    questionCount: z.number()
        .min(5, 'Question count must be at least 5')
        .max(100, 'Question count must be 100 or less')
        .int('Question count must be a whole number'),

    timeAllocation: z.number()
        .min(15, 'Time allocation must be at least 15 minutes')
        .max(300, 'Time allocation must be 300 minutes or less')
        .int('Time allocation must be a whole number')
        .optional()
});

// Persona-aware validation schema
export const personaAwareProfileSchema = z.object({
    persona: z.nativeEnum(PersonaType).optional(),
    personalInfo: personalInfoSchema,
    experience: experienceInfoSchema,
    targetRole: targetRoleInfoSchema,
    skills: skillsInfoSchema,
    preferences: preferencesInfoSchema
}).refine((data) => {
    // Persona-specific validation rules
    if (!data.persona) return true;

    switch (data.persona) {
        case PersonaType.STUDENT:
            return data.experience.totalYears <= 2;
        case PersonaType.RECENT_GRADUATE:
            return data.experience.totalYears <= 3;
        case PersonaType.CAREER_CHANGER:
            return data.experience.totalYears >= 1;
        case PersonaType.RETURNING_PROFESSIONAL:
            return data.experience.totalYears >= 2;
        case PersonaType.SENIOR_PROFESSIONAL:
            return data.experience.totalYears >= 8;
        case PersonaType.ENTREPRENEUR:
            return data.experience.totalYears >= 3;
        default:
            return true;
    }
}, {
    message: 'Experience level does not match selected persona',
    path: ['experience', 'totalYears']
});

// Complete Candidate Profile Schema (backward compatibility)
export const candidateProfileSchema = z.object({
    personalInfo: personalInfoSchema,
    experience: experienceInfoSchema,
    targetRole: targetRoleInfoSchema,
    skills: skillsInfoSchema,
    preferences: preferencesInfoSchema
});

// Document Upload Schema
export const documentUploadSchema = z.object({
    name: z.string()
        .min(1, 'Document name is required')
        .max(255, 'Document name must be less than 255 characters')
        .refine(
            (name) => !/[<>:"|?*]/.test(name),
            'Document name contains invalid characters'
        ),

    type: z.nativeEnum(DocumentType, {
        errorMap: () => ({ message: 'Please select a valid document type' })
    }),

    size: z.number()
        .min(1, 'File must not be empty')
        .max(50 * 1024 * 1024, 'File size must be less than 50MB')
});

// Question Generation Request Schema
export const questionGenerationRequestSchema = z.object({
    categories: z.array(z.nativeEnum(QuestionCategory))
        .min(1, 'Please select at least one question category'),

    questionCount: z.number()
        .min(5, 'Question count must be at least 5')
        .max(100, 'Question count must be 100 or less')
        .int('Question count must be a whole number'),

    difficultyDistribution: z.record(
        z.nativeEnum(DifficultyLevel),
        z.number().min(0).max(1)
    ).optional().refine(
        (dist) => {
            if (!dist) return true;
            const total = Object.values(dist).reduce((sum, val) => sum + val, 0);
            return Math.abs(total - 1.0) < 0.01; // Allow small floating point errors
        },
        'Difficulty distribution percentages must sum to 1.0'
    ),

    focusAreas: z.array(z.string().min(1)).default([]),
    useDocuments: z.boolean().default(true),
    regenerateExisting: z.boolean().default(false)
});

// Question Create/Update Schema
export const questionSchema = z.object({
    category: z.nativeEnum(QuestionCategory, {
        errorMap: () => ({ message: 'Please select a valid question category' })
    }),

    type: z.nativeEnum(QuestionType, {
        errorMap: () => ({ message: 'Please select a valid question type' })
    }),

    difficulty: z.nativeEnum(DifficultyLevel, {
        errorMap: () => ({ message: 'Please select a valid difficulty level' })
    }),

    content: z.string()
        .min(10, 'Question content must be at least 10 characters')
        .max(2000, 'Question content must be less than 2000 characters'),

    context: z.string()
        .max(1000, 'Context must be less than 1000 characters')
        .optional()
        .or(z.literal('')),

    rationale: z.string()
        .max(1000, 'Rationale must be less than 1000 characters')
        .optional()
        .or(z.literal('')),

    suggestedAnswer: z.string()
        .max(2000, 'Suggested answer must be less than 2000 characters')
        .optional()
        .or(z.literal('')),

    timeAllocation: z.number()
        .min(1, 'Time allocation must be at least 1 minute')
        .max(120, 'Time allocation must be 120 minutes or less')
        .int('Time allocation must be a whole number')
        .optional(),

    tags: z.array(z.string().min(1)).default([]),

    relevanceScore: z.number()
        .min(0, 'Relevance score must be between 0 and 1')
        .max(1, 'Relevance score must be between 0 and 1')
        .default(1.0)
});

// Search and Filter Schemas
export const searchRequestSchema = z.object({
    query: z.string()
        .min(1, 'Search query is required')
        .max(500, 'Search query must be less than 500 characters'),

    filters: z.record(z.any()).optional(),
    sortBy: z.string().optional(),
    sortOrder: z.enum(['asc', 'desc']).optional(),
    page: z.number().min(1).int().default(1),
    pageSize: z.number().min(1).max(100).int().default(20)
});

export const questionFilterSchema = z.object({
    categories: z.array(z.nativeEnum(QuestionCategory)).optional(),
    types: z.array(z.nativeEnum(QuestionType)).optional(),
    difficulties: z.array(z.nativeEnum(DifficultyLevel)).optional(),
    tags: z.array(z.string().min(1)).optional(),
    minRelevanceScore: z.number().min(0).max(1).optional(),
    searchQuery: z.string().min(1).max(200).optional()
});

// Export request schema
export const exportRequestSchema = z.object({
    format: z.enum(['pdf', 'docx', 'json', 'csv'], {
        errorMap: () => ({ message: 'Please select a valid export format' })
    }),

    includeMetadata: z.boolean().default(true),
    filters: z.record(z.any()).optional(),
    template: z.string().optional()
});

// Form validation helper types
export type PersonalInfoFormData = z.infer<typeof personalInfoSchema>;
export type ExperienceInfoFormData = z.infer<typeof experienceInfoSchema>;
export type TargetRoleInfoFormData = z.infer<typeof targetRoleInfoSchema>;
export type SkillsInfoFormData = z.infer<typeof skillsInfoSchema>;
export type PreferencesInfoFormData = z.infer<typeof preferencesInfoSchema>;
export type CandidateProfileFormData = z.infer<typeof candidateProfileSchema>;
export type DocumentUploadFormData = z.infer<typeof documentUploadSchema>;
export type QuestionGenerationRequestFormData = z.infer<typeof questionGenerationRequestSchema>;
export type QuestionFormData = z.infer<typeof questionSchema>;
export type SearchRequestFormData = z.infer<typeof searchRequestSchema>;
export type QuestionFilterFormData = z.infer<typeof questionFilterSchema>;
export type ExportRequestFormData = z.infer<typeof exportRequestSchema>;