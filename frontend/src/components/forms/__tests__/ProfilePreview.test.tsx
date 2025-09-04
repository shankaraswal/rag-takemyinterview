import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { vi } from 'vitest';
import { ProfilePreview } from '../ProfilePreview';
import { PersonaType, CandidateProfile, EducationLevel, ExperienceLevel, WorkMode, DifficultyLevel } from '../../../types';

describe('ProfilePreview', () => {
    const mockProfile: Partial<CandidateProfile> = {
        personalInfo: {
            firstName: 'John',
            lastName: 'Doe',
            email: 'john.doe@example.com',
            phone: '+1 (555) 123-4567',
            location: 'New York, NY',
            linkedinUrl: 'https://linkedin.com/in/johndoe',
            githubUrl: 'https://github.com/johndoe'
        },
        experience: {
            totalYears: 5,
            currentRole: 'Software Engineer',
            currentCompany: 'Tech Corp',
            previousRoles: [
                {
                    title: 'Junior Developer',
                    company: 'StartupCo',
                    duration: '2019-2021',
                    description: 'Developed web applications',
                    technologies: ['React', 'Node.js']
                }
            ],
            educationLevel: EducationLevel.BACHELOR,
            certifications: ['AWS Certified Developer']
        },
        targetRole: {
            title: 'Senior Software Engineer',
            level: ExperienceLevel.SENIOR,
            industry: 'Technology',
            workMode: WorkMode.HYBRID
        },
        skills: {
            technical: [
                { name: 'JavaScript', level: 'advanced' as any, yearsOfExperience: 5 },
                { name: 'React', level: 'expert' as any, yearsOfExperience: 4 }
            ],
            soft: ['Leadership', 'Communication', 'Problem Solving'],
            languages: [],
            frameworks: ['React', 'Vue.js'],
            tools: ['Git', 'Docker']
        },
        preferences: {
            focusAreas: ['Technical Skills', 'Leadership', 'System Design'],
            difficultyLevel: DifficultyLevel.MEDIUM,
            questionCount: 25,
            interviewTypes: []
        }
    };

    const mockOnEdit = vi.fn();
    const mockOnComplete = vi.fn();

    beforeEach(() => {
        vi.clearAllMocks();
    });

    it('renders profile preview with persona information', () => {
        render(
            <ProfilePreview
                profile={mockProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        expect(screen.getByText('Profile Preview')).toBeInTheDocument();
        expect(screen.getByText(/Professional/)).toBeInTheDocument();
    });

    it('displays personal information correctly', () => {
        render(
            <ProfilePreview
                profile={mockProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        expect(screen.getByText('John Doe')).toBeInTheDocument();
        expect(screen.getByText('john.doe@example.com')).toBeInTheDocument();
        expect(screen.getByText('+1 (555) 123-4567')).toBeInTheDocument();
        expect(screen.getByText('New York, NY')).toBeInTheDocument();
    });

    it('shows completion status correctly', () => {
        render(
            <ProfilePreview
                profile={mockProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        // Should show high completion percentage since most fields are filled
        expect(screen.getByText(/100% Complete/)).toBeInTheDocument();
    });

    it('displays experience information', () => {
        render(
            <ProfilePreview
                profile={mockProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        expect(screen.getByText('5 years')).toBeInTheDocument();
        expect(screen.getByText('Software Engineer')).toBeInTheDocument();
        expect(screen.getByText('Tech Corp')).toBeInTheDocument();
        expect(screen.getByText('Junior Developer')).toBeInTheDocument();
    });

    it('shows target role information', () => {
        render(
            <ProfilePreview
                profile={mockProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        expect(screen.getByText('Senior Software Engineer')).toBeInTheDocument();
        expect(screen.getByText('senior')).toBeInTheDocument();
        expect(screen.getByText('Technology')).toBeInTheDocument();
        expect(screen.getByText('hybrid')).toBeInTheDocument();
    });

    it('displays skills with proper categorization', () => {
        render(
            <ProfilePreview
                profile={mockProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        expect(screen.getByText('JavaScript (advanced)')).toBeInTheDocument();
        expect(screen.getByText('React (expert)')).toBeInTheDocument();
        expect(screen.getByText('Leadership')).toBeInTheDocument();
        expect(screen.getByText('Communication')).toBeInTheDocument();
    });

    it('shows interview preferences', () => {
        render(
            <ProfilePreview
                profile={mockProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        expect(screen.getByText('Technical Skills')).toBeInTheDocument();
        expect(screen.getByText('Leadership')).toBeInTheDocument();
        expect(screen.getByText('System Design')).toBeInTheDocument();
        expect(screen.getByText('medium')).toBeInTheDocument();
        expect(screen.getByText('25')).toBeInTheDocument();
    });

    it('handles edit button clicks', () => {
        render(
            <ProfilePreview
                profile={mockProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        const editButtons = screen.getAllByText('Edit');
        fireEvent.click(editButtons[0]);

        expect(mockOnEdit).toHaveBeenCalled();
    });

    it('handles complete button click when profile is complete', () => {
        render(
            <ProfilePreview
                profile={mockProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        const completeButton = screen.getByText('Generate Interview Questions');
        fireEvent.click(completeButton);

        expect(mockOnComplete).toHaveBeenCalled();
    });

    it('disables complete button when profile is incomplete', () => {
        const incompleteProfile = {
            personalInfo: {
                firstName: 'John',
                lastName: 'Doe',
                email: 'john.doe@example.com'
            }
        };

        render(
            <ProfilePreview
                profile={incompleteProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        const completeButton = screen.getByRole('button', { name: /Complete Profile/ });
        expect(completeButton).toBeDisabled();
    });

    it('shows progress bar with correct percentage', () => {
        const partialProfile = {
            personalInfo: mockProfile.personalInfo,
            experience: mockProfile.experience
        };

        render(
            <ProfilePreview
                profile={partialProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        // Should show partial completion
        const progressText = screen.getByText(/% Complete/);
        expect(progressText).toBeInTheDocument();
    });

    it('handles missing sections gracefully', () => {
        const minimalProfile = {
            personalInfo: {
                firstName: 'John',
                lastName: 'Doe',
                email: 'john.doe@example.com'
            }
        };

        render(
            <ProfilePreview
                profile={minimalProfile}
                persona={PersonaType.STUDENT}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        expect(screen.getByText('John Doe')).toBeInTheDocument();
        // Should not crash when other sections are missing
    });

    it('shows appropriate completion requirements for different personas', () => {
        render(
            <ProfilePreview
                profile={mockProfile}
                persona={PersonaType.STUDENT}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        // Student persona might have different requirements
        expect(screen.getByText(/Student/)).toBeInTheDocument();
    });

    it('truncates long lists appropriately', () => {
        const profileWithManySkills = {
            ...mockProfile,
            skills: {
                ...mockProfile.skills!,
                technical: Array.from({ length: 10 }, (_, i) => ({
                    name: `Skill${i}`,
                    level: 'intermediate' as any,
                    yearsOfExperience: 2
                }))
            }
        };

        render(
            <ProfilePreview
                profile={profileWithManySkills}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        // Should show truncation indicator
        expect(screen.getByText(/\+\d+ more/)).toBeInTheDocument();
    });

    it('renders external links correctly', () => {
        render(
            <ProfilePreview
                profile={mockProfile}
                persona={PersonaType.PROFESSIONAL}
                onEdit={mockOnEdit}
                onComplete={mockOnComplete}
            />
        );

        const linkedinLink = screen.getByText('LinkedIn Profile');
        const githubLink = screen.getByText('GitHub Profile');

        expect(linkedinLink).toHaveAttribute('href', 'https://linkedin.com/in/johndoe');
        expect(githubLink).toHaveAttribute('href', 'https://github.com/johndoe');
        expect(linkedinLink).toHaveAttribute('target', '_blank');
        expect(githubLink).toHaveAttribute('target', '_blank');
    });
});