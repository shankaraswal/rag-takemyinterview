import React, { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import {
    UserIcon,
    MailIcon,
    PhoneIcon,
    MapPinIcon,
    LinkedinIcon,
    GithubIcon,
    LightBulbIcon,
    SparklesIcon
} from 'lucide-react';
import { Input } from '../../ui/Input';
import { Button } from '../../ui/Button';
import { personalInfoSchema, PersonalInfoFormData } from '../../../schemas';
import { PersonalInfo, PersonaType } from '../../../types';
import { personaConfigs } from '../PersonaSelector';

interface PersonaAwarePersonalInfoStepProps {
    data: { personalInfo?: PersonalInfo; persona?: PersonaType };
    updateData: (data: { personalInfo: PersonalInfo }) => void;
    onValidationChange?: (isValid: boolean) => void;
}

interface FieldSuggestion {
    field: string;
    suggestions: string[];
    placeholder: string;
    helperText: string;
}

const getPersonaSuggestions = (persona: PersonaType): Record<string, FieldSuggestion> => {
    const config = personaConfigs[persona];

    const baseSuggestions: Record<string, FieldSuggestion> = {
        location: {
            field: 'location',
            suggestions: ['New York, NY', 'San Francisco, CA', 'Austin, TX', 'Seattle, WA', 'Remote'],
            placeholder: 'City, State/Country',
            helperText: 'Your preferred work location'
        }
    };

    switch (persona) {
        case PersonaType.STUDENT:
            return {
                ...baseSuggestions,
                email: {
                    field: 'email',
                    suggestions: ['@university.edu', '@student.university.edu'],
                    placeholder: 'your.name@university.edu',
                    helperText: 'Use your university email if available'
                },
                linkedinUrl: {
                    field: 'linkedinUrl',
                    suggestions: [],
                    placeholder: 'https://linkedin.com/in/yourname',
                    helperText: 'Build your professional network early'
                },
                githubUrl: {
                    field: 'githubUrl',
                    suggestions: [],
                    placeholder: 'https://github.com/yourusername',
                    helperText: 'Showcase your academic and personal projects'
                }
            };

        case PersonaType.RECENT_GRADUATE:
            return {
                ...baseSuggestions,
                email: {
                    field: 'email',
                    suggestions: ['@gmail.com', '@outlook.com'],
                    placeholder: 'your.professional.email@domain.com',
                    helperText: 'Use a professional email address'
                },
                linkedinUrl: {
                    field: 'linkedinUrl',
                    suggestions: [],
                    placeholder: 'https://linkedin.com/in/yourname',
                    helperText: 'Essential for job searching and networking'
                },
                githubUrl: {
                    field: 'githubUrl',
                    suggestions: [],
                    placeholder: 'https://github.com/yourusername',
                    helperText: 'Show your coding projects and contributions'
                }
            };

        case PersonaType.PROFESSIONAL:
            return {
                ...baseSuggestions,
                email: {
                    field: 'email',
                    suggestions: ['@company.com', '@gmail.com'],
                    placeholder: 'your.name@domain.com',
                    helperText: 'Professional email for career opportunities'
                },
                phone: {
                    field: 'phone',
                    suggestions: ['+1 (555) 123-4567'],
                    placeholder: '+1 (555) 123-4567',
                    helperText: 'Direct contact for recruiters and hiring managers'
                },
                linkedinUrl: {
                    field: 'linkedinUrl',
                    suggestions: [],
                    placeholder: 'https://linkedin.com/in/yourname',
                    helperText: 'Maintain an active professional presence'
                }
            };

        case PersonaType.CAREER_CHANGER:
            return {
                ...baseSuggestions,
                email: {
                    field: 'email',
                    suggestions: ['@gmail.com', '@outlook.com'],
                    placeholder: 'your.name@domain.com',
                    helperText: 'Professional email for your new career path'
                },
                linkedinUrl: {
                    field: 'linkedinUrl',
                    suggestions: [],
                    placeholder: 'https://linkedin.com/in/yourname',
                    helperText: 'Highlight your transferable skills and career transition'
                },
                githubUrl: {
                    field: 'githubUrl',
                    suggestions: [],
                    placeholder: 'https://github.com/yourusername',
                    helperText: 'Show new technical skills you\'ve acquired'
                }
            };

        case PersonaType.RETURNING_PROFESSIONAL:
            return {
                ...baseSuggestions,
                email: {
                    field: 'email',
                    suggestions: ['@gmail.com', '@outlook.com'],
                    placeholder: 'your.name@domain.com',
                    helperText: 'Updated professional email address'
                },
                linkedinUrl: {
                    field: 'linkedinUrl',
                    suggestions: [],
                    placeholder: 'https://linkedin.com/in/yourname',
                    helperText: 'Refresh your profile to reflect current goals'
                },
                phone: {
                    field: 'phone',
                    suggestions: ['+1 (555) 123-4567'],
                    placeholder: '+1 (555) 123-4567',
                    helperText: 'Current contact number for opportunities'
                }
            };

        case PersonaType.SENIOR_PROFESSIONAL:
            return {
                ...baseSuggestions,
                email: {
                    field: 'email',
                    suggestions: ['@company.com', '@executive.com'],
                    placeholder: 'your.name@domain.com',
                    helperText: 'Executive-level professional email'
                },
                phone: {
                    field: 'phone',
                    suggestions: ['+1 (555) 123-4567'],
                    placeholder: '+1 (555) 123-4567',
                    helperText: 'Direct line for executive opportunities'
                },
                linkedinUrl: {
                    field: 'linkedinUrl',
                    suggestions: [],
                    placeholder: 'https://linkedin.com/in/yourname',
                    helperText: 'Showcase leadership experience and thought leadership'
                }
            };

        case PersonaType.ENTREPRENEUR:
            return {
                ...baseSuggestions,
                email: {
                    field: 'email',
                    suggestions: ['@yourcompany.com', '@gmail.com'],
                    placeholder: 'founder@yourcompany.com',
                    helperText: 'Business email or professional contact'
                },
                linkedinUrl: {
                    field: 'linkedinUrl',
                    suggestions: [],
                    placeholder: 'https://linkedin.com/in/yourname',
                    helperText: 'Highlight entrepreneurial achievements and leadership'
                },
                githubUrl: {
                    field: 'githubUrl',
                    suggestions: [],
                    placeholder: 'https://github.com/yourusername',
                    helperText: 'Show technical projects and open source contributions'
                }
            };

        default:
            return baseSuggestions;
    }
};

export const PersonaAwarePersonalInfoStep: React.FC<PersonaAwarePersonalInfoStepProps> = ({
    data,
    updateData,
    onValidationChange
}) => {
    const [showSuggestions, setShowSuggestions] = useState<Record<string, boolean>>({});
    const [appliedSuggestions, setAppliedSuggestions] = useState<string[]>([]);

    const persona = data.persona || PersonaType.PROFESSIONAL;
    const suggestions = getPersonaSuggestions(persona);
    const personaConfig = personaConfigs[persona];

    const {
        register,
        handleSubmit,
        watch,
        formState: { errors, isValid },
        setValue,
        trigger,
        getValues
    } = useForm<PersonalInfoFormData>({
        resolver: zodResolver(personalInfoSchema),
        mode: 'onChange',
        defaultValues: data.personalInfo || {
            firstName: '',
            lastName: '',
            email: '',
            phone: '',
            location: '',
            linkedinUrl: '',
            githubUrl: ''
        }
    });

    // Watch all form values
    const formValues = watch();

    // Update parent data when form changes
    useEffect(() => {
        if (isValid) {
            updateData({ personalInfo: formValues });
        }
    }, [formValues, isValid, updateData]);

    // Notify parent about validation state
    useEffect(() => {
        onValidationChange?.(isValid);
    }, [isValid, onValidationChange]);

    // Set initial values if data exists
    useEffect(() => {
        if (data.personalInfo) {
            Object.entries(data.personalInfo).forEach(([key, value]) => {
                setValue(key as keyof PersonalInfoFormData, value || '');
            });
            trigger();
        }
    }, [data.personalInfo, setValue, trigger]);

    // Apply persona template suggestions
    useEffect(() => {
        if (personaConfig.templates.personalInfo && !data.personalInfo) {
            const template = personaConfig.templates.personalInfo;
            Object.entries(template).forEach(([key, value]) => {
                if (value) {
                    setValue(key as keyof PersonalInfoFormData, value);
                }
            });
            trigger();
        }
    }, [personaConfig, data.personalInfo, setValue, trigger]);

    const applySuggestion = (field: string, suggestion: string) => {
        const currentValue = getValues(field as keyof PersonalInfoFormData) || '';
        let newValue = suggestion;

        // Smart suggestion application
        if (field === 'email' && suggestion.startsWith('@')) {
            const namePart = `${formValues.firstName?.toLowerCase() || 'your'}.${formValues.lastName?.toLowerCase() || 'name'}`;
            newValue = `${namePart}${suggestion}`;
        }

        setValue(field as keyof PersonalInfoFormData, newValue);
        setAppliedSuggestions(prev => [...prev, field]);
        setShowSuggestions(prev => ({ ...prev, [field]: false }));
        trigger();
    };

    const toggleSuggestions = (field: string) => {
        setShowSuggestions(prev => ({ ...prev, [field]: !prev[field] }));
    };

    const renderFieldWithSuggestions = (
        fieldName: string,
        inputElement: React.ReactNode,
        suggestion?: FieldSuggestion
    ) => {
        const hasSuggestions = suggestion && suggestion.suggestions.length > 0;
        const showFieldSuggestions = showSuggestions[fieldName];
        const hasAppliedSuggestion = appliedSuggestions.includes(fieldName);

        return (
            <div className="relative">
                {inputElement}

                {hasSuggestions && !hasAppliedSuggestion && (
                    <div className="mt-2">
                        <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            onClick={() => toggleSuggestions(fieldName)}
                            className="text-blue-600 hover:text-blue-700 flex items-center text-sm"
                        >
                            <SparklesIcon className="w-4 h-4 mr-1" />
                            {showFieldSuggestions ? 'Hide' : 'Show'} Smart Suggestions
                        </Button>

                        {showFieldSuggestions && (
                            <div className="mt-2 p-3 bg-blue-50 border border-blue-200 rounded-md">
                                <p className="text-sm text-blue-700 mb-2 flex items-center">
                                    <LightBulbIcon className="w-4 h-4 mr-1" />
                                    Suggestions for {personaConfig.title}:
                                </p>
                                <div className="space-y-1">
                                    {suggestion.suggestions.map((sugg, index) => (
                                        <button
                                            key={index}
                                            type="button"
                                            onClick={() => applySuggestion(fieldName, sugg)}
                                            className="block w-full text-left px-2 py-1 text-sm text-blue-600 hover:bg-blue-100 rounded"
                                        >
                                            {sugg}
                                        </button>
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                )}
            </div>
        );
    };

    return (
        <div className="space-y-6">
            {/* Persona Context */}
            <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-lg p-4">
                <div className="flex items-center">
                    <SparklesIcon className="w-5 h-5 text-blue-600 mr-2" />
                    <div>
                        <h3 className="text-sm font-medium text-blue-900">
                            {personaConfig.title} Profile
                        </h3>
                        <p className="text-sm text-blue-700">
                            Form customized for your background. Smart suggestions available below.
                        </p>
                    </div>
                </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* First Name */}
                <Input
                    label="First Name *"
                    placeholder="Enter your first name"
                    leftIcon={<UserIcon />}
                    error={errors.firstName?.message}
                    {...register('firstName')}
                />

                {/* Last Name */}
                <Input
                    label="Last Name *"
                    placeholder="Enter your last name"
                    leftIcon={<UserIcon />}
                    error={errors.lastName?.message}
                    {...register('lastName')}
                />
            </div>

            {/* Email with suggestions */}
            {renderFieldWithSuggestions(
                'email',
                <Input
                    label="Email Address *"
                    type="email"
                    placeholder={suggestions.email?.placeholder || "Enter your email address"}
                    leftIcon={<MailIcon />}
                    error={errors.email?.message}
                    helperText={suggestions.email?.helperText || "We'll use this to send you your interview questions"}
                    {...register('email')}
                />,
                suggestions.email
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Phone with suggestions */}
                {renderFieldWithSuggestions(
                    'phone',
                    <Input
                        label="Phone Number"
                        type="tel"
                        placeholder={suggestions.phone?.placeholder || "+1 (555) 123-4567"}
                        leftIcon={<PhoneIcon />}
                        error={errors.phone?.message}
                        helperText={suggestions.phone?.helperText || "Optional - for contact purposes"}
                        {...register('phone')}
                    />,
                    suggestions.phone
                )}

                {/* Location with suggestions */}
                {renderFieldWithSuggestions(
                    'location',
                    <Input
                        label="Location"
                        placeholder={suggestions.location?.placeholder || "City, State/Country"}
                        leftIcon={<MapPinIcon />}
                        error={errors.location?.message}
                        helperText={suggestions.location?.helperText || "Optional - helps with role matching"}
                        {...register('location')}
                    />,
                    suggestions.location
                )}
            </div>

            <div className="border-t pt-6">
                <h3 className="text-lg font-medium text-gray-900 mb-4">
                    Professional Profiles
                </h3>
                <p className="text-sm text-gray-600 mb-4">
                    Adding your professional profiles helps us better understand your background and generate more relevant questions.
                </p>

                <div className="space-y-4">
                    {/* LinkedIn URL with suggestions */}
                    {renderFieldWithSuggestions(
                        'linkedinUrl',
                        <Input
                            label="LinkedIn Profile"
                            type="url"
                            placeholder={suggestions.linkedinUrl?.placeholder || "https://linkedin.com/in/yourprofile"}
                            leftIcon={<LinkedinIcon />}
                            error={errors.linkedinUrl?.message}
                            helperText={suggestions.linkedinUrl?.helperText || "Optional - helps us understand your professional network"}
                            {...register('linkedinUrl')}
                        />,
                        suggestions.linkedinUrl
                    )}

                    {/* GitHub URL with suggestions */}
                    {renderFieldWithSuggestions(
                        'githubUrl',
                        <Input
                            label="GitHub Profile"
                            type="url"
                            placeholder={suggestions.githubUrl?.placeholder || "https://github.com/yourusername"}
                            leftIcon={<GithubIcon />}
                            error={errors.githubUrl?.message}
                            helperText={suggestions.githubUrl?.helperText || "Optional - for technical roles, helps assess coding experience"}
                            {...register('githubUrl')}
                        />,
                        suggestions.githubUrl
                    )}
                </div>
            </div>

            {/* Validation Summary */}
            {Object.keys(errors).length > 0 && (
                <div className="bg-red-50 border border-red-200 rounded-md p-4">
                    <h4 className="text-sm font-medium text-red-800 mb-2">
                        Please fix the following errors:
                    </h4>
                    <ul className="text-sm text-red-700 space-y-1">
                        {Object.entries(errors).map(([field, error]) => (
                            <li key={field}>• {error?.message}</li>
                        ))}
                    </ul>
                </div>
            )}
        </div>
    );
};