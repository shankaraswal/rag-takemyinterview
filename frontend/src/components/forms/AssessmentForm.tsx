import React, { useState } from 'react';
import { MultiStepForm } from './MultiStepForm';
import { PersonaSelector } from './PersonaSelector';
import { PersonaAwarePersonalInfoStep } from './steps/PersonaAwarePersonalInfoStep';
import { ExperienceInfoStep } from './steps/ExperienceInfoStep';
import { TargetRoleStep } from './steps/TargetRoleStep';
import { SkillsStep } from './steps/SkillsStep';
import { PreferencesStep } from './steps/PreferencesStep';
import { ProfilePreview } from './ProfilePreview';
import { FormStep } from '../../hooks/useMultiStepForm';
import { CandidateProfile, PersonaType } from '../../types';
import { candidateProfileSchema } from '../../schemas';

interface AssessmentFormProps {
    onComplete: (profile: CandidateProfile) => void;
    onSave?: (profile: Partial<CandidateProfile>) => void;
    initialData?: Partial<CandidateProfile>;
    loading?: boolean;
    className?: string;
}

export const AssessmentForm: React.FC<AssessmentFormProps> = ({
    onComplete,
    onSave,
    initialData,
    loading = false,
    className
}) => {
    const [selectedPersona, setSelectedPersona] = useState<PersonaType | undefined>(
        initialData?.persona
    );
    const [showPersonaSelector, setShowPersonaSelector] = useState(!selectedPersona);
    const [showPreview, setShowPreview] = useState(false);
    const [formData, setFormData] = useState<Partial<CandidateProfile>>(initialData || {});

    const handlePersonaSelect = (persona: PersonaType) => {
        setSelectedPersona(persona);
        setFormData(prev => ({ ...prev, persona }));
    };

    const handlePersonaContinue = () => {
        setShowPersonaSelector(false);
    };

    const handleFormSave = (data: Partial<CandidateProfile>) => {
        const updatedData = { ...data, persona: selectedPersona };
        setFormData(updatedData);
        onSave?.(updatedData);
    };

    const handleFormComplete = (data: CandidateProfile) => {
        const completeData = { ...data, persona: selectedPersona };
        setFormData(completeData);
        setShowPreview(true);
    };

    const handlePreviewComplete = () => {
        if (formData) {
            onComplete(formData as CandidateProfile);
        }
    };

    const handleEditSection = (sectionId: string) => {
        setShowPreview(false);
        // Logic to jump to specific section would go here
    };

    if (showPersonaSelector) {
        return (
            <div className={className}>
                <PersonaSelector
                    selectedPersona={selectedPersona}
                    onPersonaSelect={handlePersonaSelect}
                    onContinue={handlePersonaContinue}
                />
            </div>
        );
    }

    if (showPreview) {
        return (
            <div className={className}>
                <ProfilePreview
                    profile={formData}
                    persona={selectedPersona}
                    onEdit={handleEditSection}
                    onComplete={handlePreviewComplete}
                />
            </div>
        );
    }

    const steps: FormStep[] = [
        {
            id: 'personal-info',
            title: 'Personal Information',
            description: 'Tell us about yourself',
            component: PersonaAwarePersonalInfoStep,
            validation: async (data) => {
                try {
                    candidateProfileSchema.shape.personalInfo.parse(data.personalInfo);
                    return true;
                } catch {
                    return false;
                }
            }
        },
        {
            id: 'experience',
            title: 'Experience & Education',
            description: 'Share your professional background',
            component: ExperienceInfoStep,
            validation: async (data) => {
                try {
                    candidateProfileSchema.shape.experience.parse(data.experienceInfo);
                    return true;
                } catch {
                    return false;
                }
            }
        },
        {
            id: 'target-role',
            title: 'Target Role',
            description: 'What role are you preparing for?',
            component: TargetRoleStep,
            validation: async (data) => {
                try {
                    candidateProfileSchema.shape.targetRole.parse(data.targetRole);
                    return true;
                } catch {
                    return false;
                }
            }
        },
        {
            id: 'skills',
            title: 'Skills & Expertise',
            description: 'Showcase your technical and soft skills',
            component: SkillsStep,
            validation: async (data) => {
                try {
                    candidateProfileSchema.shape.skills.parse(data.skills);
                    return true;
                } catch {
                    return false;
                }
            }
        },
        {
            id: 'preferences',
            title: 'Interview Preferences',
            description: 'Customize your interview preparation',
            component: PreferencesStep,
            validation: async (data) => {
                try {
                    candidateProfileSchema.shape.preferences.parse(data.preferences);
                    return true;
                } catch {
                    return false;
                }
            }
        }
    ];

    const handleComplete = (formData: any) => {
        try {
            // Validate the complete profile
            const validatedProfile = candidateProfileSchema.parse({
                personalInfo: formData.personalInfo,
                experience: formData.experienceInfo,
                targetRole: formData.targetRole,
                skills: formData.skills,
                preferences: formData.preferences
            });

            onComplete(validatedProfile);
        } catch (error) {
            console.error('Form validation failed:', error);
            // Handle validation error - could show a toast or error message
        }
    };

    const handleSave = (formData: any) => {
        if (onSave) {
            // Save partial data - no validation required
            const partialProfile: Partial<CandidateProfile> = {};

            if (formData.personalInfo) partialProfile.personalInfo = formData.personalInfo;
            if (formData.experienceInfo) partialProfile.experience = formData.experienceInfo;
            if (formData.targetRole) partialProfile.targetRole = formData.targetRole;
            if (formData.skills) partialProfile.skills = formData.skills;
            if (formData.preferences) partialProfile.preferences = formData.preferences;

            onSave(partialProfile);
        }
    };

    return (
        <div className={className}>
            <div className="mb-8 text-center">
                <h1 className="text-3xl font-bold text-gray-900 mb-4">
                    Interview Assessment Setup
                </h1>
                <p className="text-lg text-gray-600 max-w-2xl mx-auto">
                    Help us understand your background and goals so we can generate personalized interview questions
                    that match your experience level and target role.
                </p>
            </div>

            <MultiStepForm
                steps={steps}
                onComplete={handleFormComplete}
                onSave={handleFormSave}
                loading={loading}
                storageKey={`candidateProfileForm_${selectedPersona}`}
                autoSave={true}
                showSaveButton={!!onSave}
                initialData={{ ...initialData, persona: selectedPersona }}
            />
        </div>
    );
};