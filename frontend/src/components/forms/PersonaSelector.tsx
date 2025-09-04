import React, { useState } from 'react';
import { clsx } from 'clsx';
import {
    GraduationCapIcon,
    BriefcaseIcon,
    ArrowPathIcon,
    HomeIcon,
    TrendingUpIcon,
    RocketLaunchIcon,
    UserIcon,
    CheckIcon
} from 'lucide-react';
import { PersonaType, PersonaConfig } from '../../types';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';

interface PersonaSelectorProps {
    selectedPersona?: PersonaType;
    onPersonaSelect: (persona: PersonaType) => void;
    onContinue: () => void;
    className?: string;
}

const personaConfigs: Record<PersonaType, PersonaConfig> = {
    [PersonaType.STUDENT]: {
        type: PersonaType.STUDENT,
        title: 'Student',
        description: 'Currently enrolled in a degree program, looking for internships or entry-level positions',
        icon: 'GraduationCapIcon',
        suggestedFields: ['education', 'projects', 'coursework', 'gpa'],
        requiredFields: ['personalInfo', 'education', 'targetRole'],
        templates: {
            experience: {
                totalYears: 0,
                previousRoles: [],
                educationLevel: 'bachelor' as any
            },
            targetRole: {
                level: 'entry' as any,
                workMode: 'hybrid' as any
            },
            preferences: {
                focusAreas: ['Technical Knowledge', 'Problem Solving', 'Learning Ability'],
                difficultyLevel: 'easy' as any,
                questionCount: 15
            }
        },
        validationRules: {
            maxExperience: 2,
            suggestedEducation: ['bachelor' as any, 'associate' as any],
            focusAreas: ['Technical Fundamentals', 'Academic Projects', 'Learning Potential']
        }
    },
    [PersonaType.RECENT_GRADUATE]: {
        type: PersonaType.RECENT_GRADUATE,
        title: 'Recent Graduate',
        description: 'Recently completed degree, seeking first full-time professional role',
        icon: 'UserIcon',
        suggestedFields: ['education', 'internships', 'projects', 'skills'],
        requiredFields: ['personalInfo', 'education', 'targetRole', 'skills'],
        templates: {
            experience: {
                totalYears: 1,
                previousRoles: [],
                educationLevel: 'bachelor' as any
            },
            targetRole: {
                level: 'entry' as any,
                workMode: 'hybrid' as any
            },
            preferences: {
                focusAreas: ['Technical Skills', 'Professional Communication', 'Industry Knowledge'],
                difficultyLevel: 'easy' as any,
                questionCount: 20
            }
        },
        validationRules: {
            maxExperience: 3,
            suggestedEducation: ['bachelor' as any, 'master' as any, 'bootcamp' as any],
            focusAreas: ['Entry-Level Skills', 'Professional Readiness', 'Growth Potential']
        }
    },
    [PersonaType.PROFESSIONAL]: {
        type: PersonaType.PROFESSIONAL,
        title: 'Professional',
        description: 'Experienced professional looking to advance or change roles within your field',
        icon: 'BriefcaseIcon',
        suggestedFields: ['experience', 'achievements', 'leadership', 'skills'],
        requiredFields: ['personalInfo', 'experience', 'targetRole', 'skills'],
        templates: {
            experience: {
                totalYears: 5,
                previousRoles: []
            },
            targetRole: {
                level: 'mid' as any,
                workMode: 'hybrid' as any
            },
            preferences: {
                focusAreas: ['Technical Expertise', 'Leadership', 'Strategic Thinking'],
                difficultyLevel: 'medium' as any,
                questionCount: 25
            }
        },
        validationRules: {
            minExperience: 2,
            maxExperience: 15,
            focusAreas: ['Professional Experience', 'Technical Depth', 'Team Collaboration']
        }
    },
    [PersonaType.CAREER_CHANGER]: {
        type: PersonaType.CAREER_CHANGER,
        title: 'Career Changer',
        description: 'Transitioning from a different field or industry into a new career path',
        icon: 'ArrowPathIcon',
        suggestedFields: ['transferableSkills', 'motivation', 'newSkills', 'training'],
        requiredFields: ['personalInfo', 'experience', 'targetRole', 'skills'],
        templates: {
            experience: {
                totalYears: 3,
                previousRoles: []
            },
            targetRole: {
                level: 'entry' as any,
                workMode: 'hybrid' as any
            },
            preferences: {
                focusAreas: ['Transferable Skills', 'Learning Agility', 'Motivation'],
                difficultyLevel: 'medium' as any,
                questionCount: 20
            }
        },
        validationRules: {
            minExperience: 1,
            focusAreas: ['Career Transition', 'Transferable Skills', 'Adaptability']
        }
    },
    [PersonaType.RETURNING_PROFESSIONAL]: {
        type: PersonaType.RETURNING_PROFESSIONAL,
        title: 'Returning Professional',
        description: 'Re-entering the workforce after a career break or gap',
        icon: 'HomeIcon',
        suggestedFields: ['careerGap', 'skillUpdates', 'continuousLearning', 'motivation'],
        requiredFields: ['personalInfo', 'experience', 'targetRole'],
        templates: {
            experience: {
                totalYears: 4,
                previousRoles: []
            },
            targetRole: {
                level: 'mid' as any,
                workMode: 'hybrid' as any
            },
            preferences: {
                focusAreas: ['Skill Currency', 'Professional Re-entry', 'Adaptability'],
                difficultyLevel: 'medium' as any,
                questionCount: 20
            }
        },
        validationRules: {
            minExperience: 2,
            focusAreas: ['Career Re-entry', 'Skill Updates', 'Professional Growth']
        }
    },
    [PersonaType.SENIOR_PROFESSIONAL]: {
        type: PersonaType.SENIOR_PROFESSIONAL,
        title: 'Senior Professional',
        description: 'Experienced leader seeking executive or senior-level positions',
        icon: 'TrendingUpIcon',
        suggestedFields: ['leadership', 'strategy', 'teamManagement', 'businessImpact'],
        requiredFields: ['personalInfo', 'experience', 'targetRole', 'skills'],
        templates: {
            experience: {
                totalYears: 10,
                previousRoles: []
            },
            targetRole: {
                level: 'senior' as any,
                workMode: 'hybrid' as any
            },
            preferences: {
                focusAreas: ['Leadership', 'Strategic Vision', 'Business Impact'],
                difficultyLevel: 'hard' as any,
                questionCount: 30
            }
        },
        validationRules: {
            minExperience: 8,
            focusAreas: ['Executive Leadership', 'Strategic Planning', 'Organizational Impact']
        }
    },
    [PersonaType.ENTREPRENEUR]: {
        type: PersonaType.ENTREPRENEUR,
        title: 'Entrepreneur',
        description: 'Business owner or startup founder looking to transition to corporate roles',
        icon: 'RocketLaunchIcon',
        suggestedFields: ['businessExperience', 'leadership', 'innovation', 'adaptability'],
        requiredFields: ['personalInfo', 'experience', 'targetRole', 'skills'],
        templates: {
            experience: {
                totalYears: 5,
                previousRoles: []
            },
            targetRole: {
                level: 'senior' as any,
                workMode: 'hybrid' as any
            },
            preferences: {
                focusAreas: ['Entrepreneurial Experience', 'Innovation', 'Business Acumen'],
                difficultyLevel: 'medium' as any,
                questionCount: 25
            }
        },
        validationRules: {
            minExperience: 3,
            focusAreas: ['Business Leadership', 'Innovation', 'Adaptability']
        }
    }
};

const iconMap = {
    GraduationCapIcon,
    UserIcon,
    BriefcaseIcon,
    ArrowPathIcon,
    HomeIcon,
    TrendingUpIcon,
    RocketLaunchIcon
};

export const PersonaSelector: React.FC<PersonaSelectorProps> = ({
    selectedPersona,
    onPersonaSelect,
    onContinue,
    className
}) => {
    const [hoveredPersona, setHoveredPersona] = useState<PersonaType | null>(null);

    const handlePersonaClick = (persona: PersonaType) => {
        onPersonaSelect(persona);
    };

    const getPersonaConfig = (persona: PersonaType) => personaConfigs[persona];

    return (
        <div className={clsx('space-y-8', className)}>
            {/* Header */}
            <div className="text-center">
                <h2 className="text-2xl font-bold text-gray-900 mb-4">
                    Choose Your Profile Type
                </h2>
                <p className="text-lg text-gray-600 max-w-3xl mx-auto">
                    Select the option that best describes your current situation. This helps us customize
                    the form fields and generate more relevant interview questions for your background.
                </p>
            </div>

            {/* Persona Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {Object.values(personaConfigs).map((config) => {
                    const IconComponent = iconMap[config.icon as keyof typeof iconMap];
                    const isSelected = selectedPersona === config.type;
                    const isHovered = hoveredPersona === config.type;

                    return (
                        <Card
                            key={config.type}
                            className={clsx(
                                'relative cursor-pointer transition-all duration-200 hover:shadow-lg',
                                'border-2 p-6',
                                isSelected
                                    ? 'border-blue-500 bg-blue-50 shadow-md'
                                    : 'border-gray-200 hover:border-blue-300',
                                isHovered && !isSelected && 'border-blue-300 shadow-md'
                            )}
                            onClick={() => handlePersonaClick(config.type)}
                            onMouseEnter={() => setHoveredPersona(config.type)}
                            onMouseLeave={() => setHoveredPersona(null)}
                        >
                            {/* Selection Indicator */}
                            {isSelected && (
                                <div className="absolute top-4 right-4">
                                    <div className="w-6 h-6 bg-blue-500 rounded-full flex items-center justify-center">
                                        <CheckIcon className="w-4 h-4 text-white" />
                                    </div>
                                </div>
                            )}

                            {/* Icon */}
                            <div className={clsx(
                                'w-12 h-12 rounded-lg flex items-center justify-center mb-4',
                                isSelected ? 'bg-blue-500' : 'bg-gray-100'
                            )}>
                                <IconComponent
                                    className={clsx(
                                        'w-6 h-6',
                                        isSelected ? 'text-white' : 'text-gray-600'
                                    )}
                                />
                            </div>

                            {/* Content */}
                            <div>
                                <h3 className={clsx(
                                    'text-lg font-semibold mb-2',
                                    isSelected ? 'text-blue-900' : 'text-gray-900'
                                )}>
                                    {config.title}
                                </h3>
                                <p className={clsx(
                                    'text-sm leading-relaxed',
                                    isSelected ? 'text-blue-700' : 'text-gray-600'
                                )}>
                                    {config.description}
                                </p>
                            </div>

                            {/* Focus Areas Preview */}
                            <div className="mt-4 pt-4 border-t border-gray-200">
                                <p className="text-xs font-medium text-gray-500 mb-2">
                                    Focus Areas:
                                </p>
                                <div className="flex flex-wrap gap-1">
                                    {config.validationRules.focusAreas?.slice(0, 2).map((area) => (
                                        <span
                                            key={area}
                                            className={clsx(
                                                'px-2 py-1 text-xs rounded-full',
                                                isSelected
                                                    ? 'bg-blue-100 text-blue-700'
                                                    : 'bg-gray-100 text-gray-600'
                                            )}
                                        >
                                            {area}
                                        </span>
                                    ))}
                                    {config.validationRules.focusAreas && config.validationRules.focusAreas.length > 2 && (
                                        <span className="text-xs text-gray-500">
                                            +{config.validationRules.focusAreas.length - 2} more
                                        </span>
                                    )}
                                </div>
                            </div>
                        </Card>
                    );
                })}
            </div>

            {/* Selected Persona Details */}
            {selectedPersona && (
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
                    <div className="flex items-start justify-between">
                        <div className="flex-1">
                            <h3 className="text-lg font-semibold text-blue-900 mb-2">
                                {getPersonaConfig(selectedPersona).title} Profile Selected
                            </h3>
                            <p className="text-blue-700 mb-4">
                                {getPersonaConfig(selectedPersona).description}
                            </p>

                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                <div>
                                    <h4 className="text-sm font-medium text-blue-900 mb-2">
                                        Suggested Form Fields:
                                    </h4>
                                    <ul className="text-sm text-blue-700 space-y-1">
                                        {getPersonaConfig(selectedPersona).suggestedFields.map((field) => (
                                            <li key={field} className="flex items-center">
                                                <CheckIcon className="w-3 h-3 mr-2" />
                                                {field.charAt(0).toUpperCase() + field.slice(1).replace(/([A-Z])/g, ' $1')}
                                            </li>
                                        ))}
                                    </ul>
                                </div>

                                <div>
                                    <h4 className="text-sm font-medium text-blue-900 mb-2">
                                        Interview Focus Areas:
                                    </h4>
                                    <ul className="text-sm text-blue-700 space-y-1">
                                        {getPersonaConfig(selectedPersona).validationRules.focusAreas?.map((area) => (
                                            <li key={area} className="flex items-center">
                                                <CheckIcon className="w-3 h-3 mr-2" />
                                                {area}
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* Continue Button */}
            <div className="flex justify-center">
                <Button
                    variant="primary"
                    size="lg"
                    onClick={onContinue}
                    disabled={!selectedPersona}
                    className="px-8"
                >
                    Continue with {selectedPersona ? getPersonaConfig(selectedPersona).title : 'Selected'} Profile
                </Button>
            </div>
        </div>
    );
};

export { personaConfigs };