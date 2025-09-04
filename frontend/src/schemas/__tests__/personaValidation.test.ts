import { personaAwareProfileSchema } from '../index';
import { PersonaType, EducationLevel, ExperienceLevel, WorkMode, DifficultyLevel } from '../../types';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';
import { expect } from 'vitest';

describe('Persona-aware Profile Validation', () => {
    const baseProfile = {
        personalInfo: {
            firstName: 'John',
            lastName: 'Doe',
            email: 'john.doe@example.com',
            phone: '',
            location: '',
            linkedinUrl: '',
            githubUrl: ''
        },
        experience: {
            totalYears: 5,
            currentRole: 'Software Engineer',
            currentCompany: 'Tech Corp',
            previousRoles: [],
            educationLevel: EducationLevel.BACHELOR,
            certifications: []
        },
        targetRole: {
            title: 'Senior Software Engineer',
            level: ExperienceLevel.SENIOR,
            workMode: WorkMode.HYBRID
        },
        skills: {
            technical: [],
            soft: [],
            languages: [],
            frameworks: [],
            tools: []
        },
        preferences: {
            interviewTypes: ['technical' as any],
            focusAreas: [],
            difficultyLevel: DifficultyLevel.MEDIUM,
            questionCount: 20
        }
    };

    describe('Student Persona Validation', () => {
        it('accepts valid student profile with low experience', () => {
            const studentProfile = {
                ...baseProfile,
                persona: PersonaType.STUDENT,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 1
                }
            };

            const result = personaAwareProfileSchema.safeParse(studentProfile);
            expect(result.success).toBe(true);
        });

        it('rejects student profile with too much experience', () => {
            const studentProfile = {
                ...baseProfile,
                persona: PersonaType.STUDENT,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 5
                }
            };

            const result = personaAwareProfileSchema.safeParse(studentProfile);
            expect(result.success).toBe(false);
            if (!result.success) {
                expect(result.error.issues[0].message).toContain('Experience level does not match selected persona');
            }
        });

        it('accepts student profile with 0 experience', () => {
            const studentProfile = {
                ...baseProfile,
                persona: PersonaType.STUDENT,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 0
                }
            };

            const result = personaAwareProfileSchema.safeParse(studentProfile);
            expect(result.success).toBe(true);
        });
    });

    describe('Recent Graduate Persona Validation', () => {
        it('accepts valid recent graduate profile', () => {
            const graduateProfile = {
                ...baseProfile,
                persona: PersonaType.RECENT_GRADUATE,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 2
                }
            };

            const result = personaAwareProfileSchema.safeParse(graduateProfile);
            expect(result.success).toBe(true);
        });

        it('rejects recent graduate with too much experience', () => {
            const graduateProfile = {
                ...baseProfile,
                persona: PersonaType.RECENT_GRADUATE,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 5
                }
            };

            const result = personaAwareProfileSchema.safeParse(graduateProfile);
            expect(result.success).toBe(false);
        });
    });

    describe('Professional Persona Validation', () => {
        it('accepts valid professional profile', () => {
            const professionalProfile = {
                ...baseProfile,
                persona: PersonaType.PROFESSIONAL,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 5
                }
            };

            const result = personaAwareProfileSchema.safeParse(professionalProfile);
            expect(result.success).toBe(true);
        });

        it('accepts professional with any reasonable experience level', () => {
            const professionalProfile = {
                ...baseProfile,
                persona: PersonaType.PROFESSIONAL,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 10
                }
            };

            const result = personaAwareProfileSchema.safeParse(professionalProfile);
            expect(result.success).toBe(true);
        });
    });

    describe('Career Changer Persona Validation', () => {
        it('accepts valid career changer profile', () => {
            const careerChangerProfile = {
                ...baseProfile,
                persona: PersonaType.CAREER_CHANGER,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 3
                }
            };

            const result = personaAwareProfileSchema.safeParse(careerChangerProfile);
            expect(result.success).toBe(true);
        });

        it('rejects career changer with no experience', () => {
            const careerChangerProfile = {
                ...baseProfile,
                persona: PersonaType.CAREER_CHANGER,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 0
                }
            };

            const result = personaAwareProfileSchema.safeParse(careerChangerProfile);
            expect(result.success).toBe(false);
        });
    });

    describe('Returning Professional Persona Validation', () => {
        it('accepts valid returning professional profile', () => {
            const returningProfessionalProfile = {
                ...baseProfile,
                persona: PersonaType.RETURNING_PROFESSIONAL,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 5
                }
            };

            const result = personaAwareProfileSchema.safeParse(returningProfessionalProfile);
            expect(result.success).toBe(true);
        });

        it('rejects returning professional with insufficient experience', () => {
            const returningProfessionalProfile = {
                ...baseProfile,
                persona: PersonaType.RETURNING_PROFESSIONAL,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 1
                }
            };

            const result = personaAwareProfileSchema.safeParse(returningProfessionalProfile);
            expect(result.success).toBe(false);
        });
    });

    describe('Senior Professional Persona Validation', () => {
        it('accepts valid senior professional profile', () => {
            const seniorProfessionalProfile = {
                ...baseProfile,
                persona: PersonaType.SENIOR_PROFESSIONAL,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 12
                }
            };

            const result = personaAwareProfileSchema.safeParse(seniorProfessionalProfile);
            expect(result.success).toBe(true);
        });

        it('rejects senior professional with insufficient experience', () => {
            const seniorProfessionalProfile = {
                ...baseProfile,
                persona: PersonaType.SENIOR_PROFESSIONAL,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 5
                }
            };

            const result = personaAwareProfileSchema.safeParse(seniorProfessionalProfile);
            expect(result.success).toBe(false);
        });
    });

    describe('Entrepreneur Persona Validation', () => {
        it('accepts valid entrepreneur profile', () => {
            const entrepreneurProfile = {
                ...baseProfile,
                persona: PersonaType.ENTREPRENEUR,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 5
                }
            };

            const result = personaAwareProfileSchema.safeParse(entrepreneurProfile);
            expect(result.success).toBe(true);
        });

        it('rejects entrepreneur with insufficient experience', () => {
            const entrepreneurProfile = {
                ...baseProfile,
                persona: PersonaType.ENTREPRENEUR,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 1
                }
            };

            const result = personaAwareProfileSchema.safeParse(entrepreneurProfile);
            expect(result.success).toBe(false);
        });
    });

    describe('No Persona Validation', () => {
        it('accepts profile without persona', () => {
            const profileWithoutPersona = {
                ...baseProfile
                // No persona field
            };

            const result = personaAwareProfileSchema.safeParse(profileWithoutPersona);
            expect(result.success).toBe(true);
        });

        it('accepts any experience level when no persona is specified', () => {
            const profileWithoutPersona = {
                ...baseProfile,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 0
                }
            };

            const result = personaAwareProfileSchema.safeParse(profileWithoutPersona);
            expect(result.success).toBe(true);
        });
    });

    describe('Edge Cases', () => {
        it('handles boundary experience values correctly', () => {
            // Test exact boundary for student (2 years max)
            const studentAtBoundary = {
                ...baseProfile,
                persona: PersonaType.STUDENT,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 2
                }
            };

            const result = personaAwareProfileSchema.safeParse(studentAtBoundary);
            expect(result.success).toBe(true);
        });

        it('handles minimum experience requirements correctly', () => {
            // Test exact boundary for senior professional (8 years min)
            const seniorAtBoundary = {
                ...baseProfile,
                persona: PersonaType.SENIOR_PROFESSIONAL,
                experience: {
                    ...baseProfile.experience,
                    totalYears: 8
                }
            };

            const result = personaAwareProfileSchema.safeParse(seniorAtBoundary);
            expect(result.success).toBe(true);
        });
    });
});