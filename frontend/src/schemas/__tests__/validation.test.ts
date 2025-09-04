// Unit tests for Zod validation schemas
import { describe, it, expect } from 'vitest';
import {
    personalInfoSchema,
    experienceInfoSchema,
    targetRoleInfoSchema,
    skillsInfoSchema,
    preferencesInfoSchema,
    candidateProfileSchema,
    documentUploadSchema,
    questionGenerationRequestSchema,
    questionSchema,
    searchRequestSchema
} from '../index';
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
    QuestionType
} from '../../types';

describe('Personal Info Schema', () => {
    it('should validate correct personal info', () => {
        const validData = {
            firstName: 'John',
            lastName: 'Doe',
            email: 'john.doe@example.com',
            phone: '+1-555-123-4567',
            location: 'San Francisco, CA',
            linkedinUrl: 'https://linkedin.com/in/johndoe',
            githubUrl: 'https://github.com/johndoe'
        };

        const result = personalInfoSchema.safeParse(validData);
        expect(result.success).toBe(true);
    });

    it('should reject invalid email', () => {
        const invalidData = {
            firstName: 'John',
            lastName: 'Doe',
            email: 'invalid-email'
        };

        const result = personalInfoSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
        if (!result.success) {
            expect(result.error.issues[0].path).toContain('email');
        }
    });

    it('should reject invalid phone number', () => {
        const invalidData = {
            firstName: 'John',
            lastName: 'Doe',
            email: 'john@example.com',
            phone: '123' // Too short
        };

        const result = personalInfoSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });

    it('should reject invalid LinkedIn URL', () => {
        const invalidData = {
            firstName: 'John',
            lastName: 'Doe',
            email: 'john@example.com',
            linkedinUrl: 'https://facebook.com/johndoe'
        };

        const result = personalInfoSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });

    it('should accept empty optional fields', () => {
        const validData = {
            firstName: 'John',
            lastName: 'Doe',
            email: 'john@example.com',
            phone: '',
            location: '',
            linkedinUrl: '',
            githubUrl: ''
        };

        const result = personalInfoSchema.safeParse(validData);
        expect(result.success).toBe(true);
    });
});

describe('Experience Info Schema', () => {
    it('should validate correct experience info', () => {
        const validData = {
            totalYears: 5,
            currentRole: 'Senior Software Engineer',
            currentCompany: 'Tech Corp',
            previousRoles: [
                {
                    title: 'Software Engineer',
                    company: 'StartupCo',
                    duration: '2 years',
                    description: 'Developed web applications',
                    technologies: ['Python', 'React']
                }
            ],
            educationLevel: EducationLevel.BACHELOR,
            certifications: ['AWS Certified', 'Scrum Master']
        };

        const result = experienceInfoSchema.safeParse(validData);
        expect(result.success).toBe(true);
    });

    it('should reject negative total years', () => {
        const invalidData = {
            totalYears: -1,
            educationLevel: EducationLevel.BACHELOR
        };

        const result = experienceInfoSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });

    it('should reject excessive total years', () => {
        const invalidData = {
            totalYears: 100,
            educationLevel: EducationLevel.BACHELOR
        };

        const result = experienceInfoSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });
});

describe('Target Role Info Schema', () => {
    it('should validate correct target role info', () => {
        const validData = {
            title: 'Senior Software Engineer',
            level: ExperienceLevel.SENIOR,
            industry: 'Technology',
            companySize: CompanySize.LARGE,
            workMode: WorkMode.REMOTE,
            expectedSalary: {
                min: 80000,
                max: 120000,
                currency: 'USD'
            }
        };

        const result = targetRoleInfoSchema.safeParse(validData);
        expect(result.success).toBe(true);
    });

    it('should reject invalid salary range', () => {
        const invalidData = {
            title: 'Senior Software Engineer',
            level: ExperienceLevel.SENIOR,
            workMode: WorkMode.REMOTE,
            expectedSalary: {
                min: 120000,
                max: 80000, // Max < Min
                currency: 'USD'
            }
        };

        const result = targetRoleInfoSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });
});

describe('Skills Info Schema', () => {
    it('should validate correct skills info', () => {
        const validData = {
            technical: [
                {
                    name: 'Python',
                    level: SkillLevel.ADVANCED,
                    yearsOfExperience: 5
                }
            ],
            soft: ['Leadership', 'Communication'],
            languages: [
                {
                    name: 'English',
                    proficiency: LanguageProficiency.NATIVE
                }
            ],
            frameworks: ['Django', 'React'],
            tools: ['Git', 'Docker']
        };

        const result = skillsInfoSchema.safeParse(validData);
        expect(result.success).toBe(true);
    });

    it('should reject invalid years of experience', () => {
        const invalidData = {
            technical: [
                {
                    name: 'Python',
                    level: SkillLevel.ADVANCED,
                    yearsOfExperience: -1 // Negative years
                }
            ]
        };

        const result = skillsInfoSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });
});

describe('Preferences Info Schema', () => {
    it('should validate correct preferences info', () => {
        const validData = {
            interviewTypes: [InterviewType.TECHNICAL, InterviewType.BEHAVIORAL],
            focusAreas: ['Python', 'System Design'],
            difficultyLevel: DifficultyLevel.MEDIUM,
            questionCount: 25,
            timeAllocation: 60
        };

        const result = preferencesInfoSchema.safeParse(validData);
        expect(result.success).toBe(true);
    });

    it('should reject empty interview types', () => {
        const invalidData = {
            interviewTypes: [], // Empty array
            difficultyLevel: DifficultyLevel.MEDIUM,
            questionCount: 25
        };

        const result = preferencesInfoSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });

    it('should reject invalid question count', () => {
        const invalidData = {
            interviewTypes: [InterviewType.TECHNICAL],
            difficultyLevel: DifficultyLevel.MEDIUM,
            questionCount: 200 // Too many
        };

        const result = preferencesInfoSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });
});

describe('Complete Candidate Profile Schema', () => {
    it('should validate complete candidate profile', () => {
        const validData = {
            personalInfo: {
                firstName: 'John',
                lastName: 'Doe',
                email: 'john.doe@example.com'
            },
            experience: {
                totalYears: 5,
                educationLevel: EducationLevel.BACHELOR,
                previousRoles: [],
                certifications: []
            },
            targetRole: {
                title: 'Senior Software Engineer',
                level: ExperienceLevel.SENIOR,
                workMode: WorkMode.REMOTE
            },
            skills: {
                technical: [],
                soft: [],
                languages: [],
                frameworks: [],
                tools: []
            },
            preferences: {
                interviewTypes: [InterviewType.TECHNICAL],
                focusAreas: [],
                difficultyLevel: DifficultyLevel.MEDIUM,
                questionCount: 20
            }
        };

        const result = candidateProfileSchema.safeParse(validData);
        expect(result.success).toBe(true);
    });
});

describe('Document Upload Schema', () => {
    it('should validate correct document upload', () => {
        const validData = {
            name: 'resume.pdf',
            type: DocumentType.RESUME,
            size: 1024 * 1024 // 1MB
        };

        const result = documentUploadSchema.safeParse(validData);
        expect(result.success).toBe(true);
    });

    it('should reject invalid document name', () => {
        const invalidData = {
            name: 'resume<>.pdf', // Invalid characters
            type: DocumentType.RESUME,
            size: 1024
        };

        const result = documentUploadSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });

    it('should reject oversized file', () => {
        const invalidData = {
            name: 'resume.pdf',
            type: DocumentType.RESUME,
            size: 100 * 1024 * 1024 // 100MB - too large
        };

        const result = documentUploadSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });
});

describe('Question Generation Request Schema', () => {
    it('should validate correct question generation request', () => {
        const validData = {
            categories: [QuestionCategory.TECHNICAL_KNOWLEDGE, QuestionCategory.BEHAVIORAL],
            questionCount: 25,
            difficultyDistribution: {
                [DifficultyLevel.EASY]: 0.3,
                [DifficultyLevel.MEDIUM]: 0.5,
                [DifficultyLevel.HARD]: 0.2
            },
            focusAreas: ['Python', 'Leadership'],
            useDocuments: true,
            regenerateExisting: false
        };

        const result = questionGenerationRequestSchema.safeParse(validData);
        expect(result.success).toBe(true);
    });

    it('should reject invalid difficulty distribution', () => {
        const invalidData = {
            categories: [QuestionCategory.TECHNICAL_KNOWLEDGE],
            questionCount: 25,
            difficultyDistribution: {
                [DifficultyLevel.EASY]: 0.3,
                [DifficultyLevel.MEDIUM]: 0.5,
                [DifficultyLevel.HARD]: 0.3 // Sum = 1.1, not 1.0
            }
        };

        const result = questionGenerationRequestSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });
});

describe('Question Schema', () => {
    it('should validate correct question', () => {
        const validData = {
            category: QuestionCategory.TECHNICAL_KNOWLEDGE,
            type: QuestionType.OPEN_ENDED,
            difficulty: DifficultyLevel.MEDIUM,
            content: 'Explain the difference between list and tuple in Python',
            context: 'Python data structures',
            rationale: 'Tests understanding of basic Python concepts',
            suggestedAnswer: 'Lists are mutable, tuples are immutable...',
            timeAllocation: 10,
            tags: ['python', 'data-structures'],
            relevanceScore: 0.9
        };

        const result = questionSchema.safeParse(validData);
        expect(result.success).toBe(true);
    });

    it('should reject short question content', () => {
        const invalidData = {
            category: QuestionCategory.TECHNICAL_KNOWLEDGE,
            type: QuestionType.OPEN_ENDED,
            difficulty: DifficultyLevel.MEDIUM,
            content: 'Short', // Too short
            relevanceScore: 0.9
        };

        const result = questionSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });

    it('should reject invalid relevance score', () => {
        const invalidData = {
            category: QuestionCategory.TECHNICAL_KNOWLEDGE,
            type: QuestionType.OPEN_ENDED,
            difficulty: DifficultyLevel.MEDIUM,
            content: 'What is the difference between list and tuple?',
            relevanceScore: 1.5 // > 1.0
        };

        const result = questionSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });
});

describe('Search Request Schema', () => {
    it('should validate correct search request', () => {
        const validData = {
            query: 'python developer',
            filters: { experience: 'senior' },
            sortBy: 'relevance',
            sortOrder: 'desc' as const,
            page: 1,
            pageSize: 20
        };

        const result = searchRequestSchema.safeParse(validData);
        expect(result.success).toBe(true);
    });

    it('should reject empty query', () => {
        const invalidData = {
            query: '', // Empty query
            page: 1,
            pageSize: 20
        };

        const result = searchRequestSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });

    it('should reject invalid page size', () => {
        const invalidData = {
            query: 'python developer',
            page: 1,
            pageSize: 200 // Too large
        };

        const result = searchRequestSchema.safeParse(invalidData);
        expect(result.success).toBe(false);
    });
});