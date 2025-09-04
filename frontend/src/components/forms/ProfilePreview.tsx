import React from 'react';
import { clsx } from 'clsx';
import {
    UserIcon,
    BriefcaseIcon,
    MapPinIcon,
    MailIcon,
    PhoneIcon,
    LinkedinIcon,
    GithubIcon,
    GraduationCapIcon,
    AwardIcon,
    TargetIcon,
    SettingsIcon,
    CheckCircleIcon,
    AlertCircleIcon,
    SparklesIcon
} from 'lucide-react';
import { CandidateProfile, PersonaType } from '../../types';
import { personaConfigs } from './PersonaSelector';
import { Card } from '../ui/Card';
import { Button } from '../ui/Button';

interface ProfilePreviewProps {
    profile: Partial<CandidateProfile>;
    persona?: PersonaType;
    onEdit?: (section: string) => void;
    onComplete?: () => void;
    className?: string;
    showActions?: boolean;
}

export const ProfilePreview: React.FC<ProfilePreviewProps> = ({
    profile,
    persona,
    onEdit,
    onComplete,
    className,
    showActions = true
}) => {
    const personaConfig = persona ? personaConfigs[persona] : null;

    const getCompletionStatus = () => {
        const requiredSections = personaConfig?.requiredFields || ['personalInfo', 'experience', 'targetRole', 'skills'];
        const completedSections = requiredSections.filter(section => {
            switch (section) {
                case 'personalInfo':
                    return profile.personalInfo?.firstName && profile.personalInfo?.lastName && profile.personalInfo?.email;
                case 'experience':
                    return profile.experience?.totalYears !== undefined;
                case 'targetRole':
                    return profile.targetRole?.title;
                case 'skills':
                    return profile.skills?.technical && profile.skills.technical.length > 0;
                case 'preferences':
                    return profile.preferences?.focusAreas && profile.preferences.focusAreas.length > 0;
                default:
                    return false;
            }
        });

        return {
            completed: completedSections.length,
            total: requiredSections.length,
            percentage: Math.round((completedSections.length / requiredSections.length) * 100),
            isComplete: completedSections.length === requiredSections.length
        };
    };

    const completionStatus = getCompletionStatus();

    const renderPersonalInfo = () => {
        const info = profile.personalInfo;
        if (!info) return null;

        return (
            <Card className="p-6">
                <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-semibold text-gray-900 flex items-center">
                        <UserIcon className="w-5 h-5 mr-2" />
                        Personal Information
                    </h3>
                    {showActions && onEdit && (
                        <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => onEdit('personal-info')}
                        >
                            Edit
                        </Button>
                    )}
                </div>

                <div className="space-y-3">
                    <div className="flex items-center">
                        <UserIcon className="w-4 h-4 text-gray-400 mr-3" />
                        <span className="font-medium">{info.firstName} {info.lastName}</span>
                    </div>

                    {info.email && (
                        <div className="flex items-center">
                            <MailIcon className="w-4 h-4 text-gray-400 mr-3" />
                            <span className="text-gray-600">{info.email}</span>
                        </div>
                    )}

                    {info.phone && (
                        <div className="flex items-center">
                            <PhoneIcon className="w-4 h-4 text-gray-400 mr-3" />
                            <span className="text-gray-600">{info.phone}</span>
                        </div>
                    )}

                    {info.location && (
                        <div className="flex items-center">
                            <MapPinIcon className="w-4 h-4 text-gray-400 mr-3" />
                            <span className="text-gray-600">{info.location}</span>
                        </div>
                    )}

                    {info.linkedinUrl && (
                        <div className="flex items-center">
                            <LinkedinIcon className="w-4 h-4 text-gray-400 mr-3" />
                            <a
                                href={info.linkedinUrl}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-blue-600 hover:text-blue-700 truncate"
                            >
                                LinkedIn Profile
                            </a>
                        </div>
                    )}

                    {info.githubUrl && (
                        <div className="flex items-center">
                            <GithubIcon className="w-4 h-4 text-gray-400 mr-3" />
                            <a
                                href={info.githubUrl}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-blue-600 hover:text-blue-700 truncate"
                            >
                                GitHub Profile
                            </a>
                        </div>
                    )}
                </div>
            </Card>
        );
    };

    const renderExperience = () => {
        const exp = profile.experience;
        if (!exp) return null;

        return (
            <Card className="p-6">
                <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-semibold text-gray-900 flex items-center">
                        <BriefcaseIcon className="w-5 h-5 mr-2" />
                        Experience
                    </h3>
                    {showActions && onEdit && (
                        <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => onEdit('experience')}
                        >
                            Edit
                        </Button>
                    )}
                </div>

                <div className="space-y-4">
                    <div className="flex items-center justify-between">
                        <span className="text-gray-600">Total Experience:</span>
                        <span className="font-medium">{exp.totalYears} years</span>
                    </div>

                    <div className="flex items-center justify-between">
                        <span className="text-gray-600">Education Level:</span>
                        <span className="font-medium capitalize">{exp.educationLevel?.replace('_', ' ')}</span>
                    </div>

                    {exp.currentRole && (
                        <div className="flex items-center justify-between">
                            <span className="text-gray-600">Current Role:</span>
                            <span className="font-medium">{exp.currentRole}</span>
                        </div>
                    )}

                    {exp.currentCompany && (
                        <div className="flex items-center justify-between">
                            <span className="text-gray-600">Current Company:</span>
                            <span className="font-medium">{exp.currentCompany}</span>
                        </div>
                    )}

                    {exp.previousRoles && exp.previousRoles.length > 0 && (
                        <div>
                            <span className="text-gray-600 block mb-2">Previous Roles:</span>
                            <div className="space-y-2">
                                {exp.previousRoles.slice(0, 3).map((role, index) => (
                                    <div key={index} className="bg-gray-50 p-3 rounded-md">
                                        <div className="font-medium">{role.title}</div>
                                        <div className="text-sm text-gray-600">{role.company} • {role.duration}</div>
                                    </div>
                                ))}
                                {exp.previousRoles.length > 3 && (
                                    <div className="text-sm text-gray-500">
                                        +{exp.previousRoles.length - 3} more roles
                                    </div>
                                )}
                            </div>
                        </div>
                    )}

                    {exp.certifications && exp.certifications.length > 0 && (
                        <div>
                            <span className="text-gray-600 block mb-2">Certifications:</span>
                            <div className="flex flex-wrap gap-2">
                                {exp.certifications.slice(0, 4).map((cert, index) => (
                                    <span
                                        key={index}
                                        className="px-2 py-1 bg-blue-100 text-blue-800 text-sm rounded-full"
                                    >
                                        {cert}
                                    </span>
                                ))}
                                {exp.certifications.length > 4 && (
                                    <span className="px-2 py-1 bg-gray-100 text-gray-600 text-sm rounded-full">
                                        +{exp.certifications.length - 4} more
                                    </span>
                                )}
                            </div>
                        </div>
                    )}
                </div>
            </Card>
        );
    };

    const renderTargetRole = () => {
        const target = profile.targetRole;
        if (!target) return null;

        return (
            <Card className="p-6">
                <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-semibold text-gray-900 flex items-center">
                        <TargetIcon className="w-5 h-5 mr-2" />
                        Target Role
                    </h3>
                    {showActions && onEdit && (
                        <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => onEdit('target-role')}
                        >
                            Edit
                        </Button>
                    )}
                </div>

                <div className="space-y-3">
                    <div className="flex items-center justify-between">
                        <span className="text-gray-600">Position:</span>
                        <span className="font-medium">{target.title}</span>
                    </div>

                    <div className="flex items-center justify-between">
                        <span className="text-gray-600">Level:</span>
                        <span className="font-medium capitalize">{target.level}</span>
                    </div>

                    {target.industry && (
                        <div className="flex items-center justify-between">
                            <span className="text-gray-600">Industry:</span>
                            <span className="font-medium">{target.industry}</span>
                        </div>
                    )}

                    {target.workMode && (
                        <div className="flex items-center justify-between">
                            <span className="text-gray-600">Work Mode:</span>
                            <span className="font-medium capitalize">{target.workMode}</span>
                        </div>
                    )}
                </div>
            </Card>
        );
    };

    const renderSkills = () => {
        const skills = profile.skills;
        if (!skills) return null;

        return (
            <Card className="p-6">
                <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-semibold text-gray-900 flex items-center">
                        <AwardIcon className="w-5 h-5 mr-2" />
                        Skills
                    </h3>
                    {showActions && onEdit && (
                        <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => onEdit('skills')}
                        >
                            Edit
                        </Button>
                    )}
                </div>

                <div className="space-y-4">
                    {skills.technical && skills.technical.length > 0 && (
                        <div>
                            <span className="text-gray-600 block mb-2">Technical Skills:</span>
                            <div className="flex flex-wrap gap-2">
                                {skills.technical.slice(0, 6).map((skill, index) => (
                                    <span
                                        key={index}
                                        className="px-3 py-1 bg-green-100 text-green-800 text-sm rounded-full"
                                    >
                                        {skill.name} ({skill.level})
                                    </span>
                                ))}
                                {skills.technical.length > 6 && (
                                    <span className="px-3 py-1 bg-gray-100 text-gray-600 text-sm rounded-full">
                                        +{skills.technical.length - 6} more
                                    </span>
                                )}
                            </div>
                        </div>
                    )}

                    {skills.soft && skills.soft.length > 0 && (
                        <div>
                            <span className="text-gray-600 block mb-2">Soft Skills:</span>
                            <div className="flex flex-wrap gap-2">
                                {skills.soft.slice(0, 5).map((skill, index) => (
                                    <span
                                        key={index}
                                        className="px-3 py-1 bg-purple-100 text-purple-800 text-sm rounded-full"
                                    >
                                        {skill}
                                    </span>
                                ))}
                                {skills.soft.length > 5 && (
                                    <span className="px-3 py-1 bg-gray-100 text-gray-600 text-sm rounded-full">
                                        +{skills.soft.length - 5} more
                                    </span>
                                )}
                            </div>
                        </div>
                    )}
                </div>
            </Card>
        );
    };

    return (
        <div className={clsx('space-y-6', className)}>
            {/* Header with Persona and Completion Status */}
            <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-lg p-6">
                <div className="flex items-center justify-between">
                    <div className="flex items-center">
                        <SparklesIcon className="w-6 h-6 text-blue-600 mr-3" />
                        <div>
                            <h2 className="text-xl font-bold text-blue-900">
                                Profile Preview
                            </h2>
                            {personaConfig && (
                                <p className="text-blue-700">
                                    {personaConfig.title} • {personaConfig.description}
                                </p>
                            )}
                        </div>
                    </div>

                    <div className="text-right">
                        <div className="flex items-center mb-1">
                            {completionStatus.isComplete ? (
                                <CheckCircleIcon className="w-5 h-5 text-green-600 mr-2" />
                            ) : (
                                <AlertCircleIcon className="w-5 h-5 text-yellow-600 mr-2" />
                            )}
                            <span className="text-sm font-medium text-gray-900">
                                {completionStatus.percentage}% Complete
                            </span>
                        </div>
                        <div className="text-xs text-gray-600">
                            {completionStatus.completed} of {completionStatus.total} sections
                        </div>
                    </div>
                </div>

                {/* Progress Bar */}
                <div className="mt-4">
                    <div className="w-full bg-blue-200 rounded-full h-2">
                        <div
                            className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                            style={{ width: `${completionStatus.percentage}%` }}
                        />
                    </div>
                </div>
            </div>

            {/* Profile Sections */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {renderPersonalInfo()}
                {renderExperience()}
                {renderTargetRole()}
                {renderSkills()}
            </div>

            {/* Preferences */}
            {profile.preferences && (
                <Card className="p-6">
                    <div className="flex items-center justify-between mb-4">
                        <h3 className="text-lg font-semibold text-gray-900 flex items-center">
                            <SettingsIcon className="w-5 h-5 mr-2" />
                            Interview Preferences
                        </h3>
                        {showActions && onEdit && (
                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => onEdit('preferences')}
                            >
                                Edit
                            </Button>
                        )}
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {profile.preferences.focusAreas && profile.preferences.focusAreas.length > 0 && (
                            <div>
                                <span className="text-gray-600 block mb-2">Focus Areas:</span>
                                <div className="flex flex-wrap gap-2">
                                    {profile.preferences.focusAreas.map((area, index) => (
                                        <span
                                            key={index}
                                            className="px-2 py-1 bg-indigo-100 text-indigo-800 text-sm rounded-full"
                                        >
                                            {area}
                                        </span>
                                    ))}
                                </div>
                            </div>
                        )}

                        <div className="space-y-2">
                            <div className="flex justify-between">
                                <span className="text-gray-600">Difficulty Level:</span>
                                <span className="font-medium capitalize">{profile.preferences.difficultyLevel}</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-gray-600">Question Count:</span>
                                <span className="font-medium">{profile.preferences.questionCount}</span>
                            </div>
                        </div>
                    </div>
                </Card>
            )}

            {/* Actions */}
            {showActions && (
                <div className="flex justify-center space-x-4">
                    {!completionStatus.isComplete && (
                        <div className="text-center">
                            <p className="text-sm text-gray-600 mb-4">
                                Complete all required sections to generate your interview questions
                            </p>
                        </div>
                    )}

                    {onComplete && (
                        <Button
                            variant="primary"
                            size="lg"
                            onClick={onComplete}
                            disabled={!completionStatus.isComplete}
                            className="px-8"
                        >
                            {completionStatus.isComplete
                                ? 'Generate Interview Questions'
                                : `Complete Profile (${completionStatus.completed}/${completionStatus.total})`
                            }
                        </Button>
                    )}
                </div>
            )}
        </div>
    );
};