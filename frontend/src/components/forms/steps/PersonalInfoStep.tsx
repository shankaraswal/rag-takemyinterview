import React, { useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { UserIcon, MailIcon, PhoneIcon, MapPinIcon, LinkedinIcon, GithubIcon } from 'lucide-react';
import { Input } from '../../ui/Input';
import { personalInfoSchema, PersonalInfoFormData } from '../../../schemas';
import { PersonalInfo } from '../../../types';

interface PersonalInfoStepProps {
    data: { personalInfo?: PersonalInfo };
    updateData: (data: { personalInfo: PersonalInfo }) => void;
    onValidationChange?: (isValid: boolean) => void;
}

export const PersonalInfoStep: React.FC<PersonalInfoStepProps> = ({
    data,
    updateData,
    onValidationChange
}) => {
    const {
        register,
        handleSubmit,
        watch,
        formState: { errors, isValid },
        setValue,
        trigger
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
            trigger(); // Trigger validation
        }
    }, [data.personalInfo, setValue, trigger]);

    return (
        <div className="space-y-6">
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

            {/* Email */}
            <Input
                label="Email Address *"
                type="email"
                placeholder="Enter your email address"
                leftIcon={<MailIcon />}
                error={errors.email?.message}
                helperText="We'll use this to send you your interview questions"
                {...register('email')}
            />

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Phone */}
                <Input
                    label="Phone Number"
                    type="tel"
                    placeholder="+1 (555) 123-4567"
                    leftIcon={<PhoneIcon />}
                    error={errors.phone?.message}
                    helperText="Optional - for contact purposes"
                    {...register('phone')}
                />

                {/* Location */}
                <Input
                    label="Location"
                    placeholder="City, State/Country"
                    leftIcon={<MapPinIcon />}
                    error={errors.location?.message}
                    helperText="Optional - helps with role matching"
                    {...register('location')}
                />
            </div>

            <div className="border-t pt-6">
                <h3 className="text-lg font-medium text-gray-900 mb-4">
                    Professional Profiles
                </h3>
                <p className="text-sm text-gray-600 mb-4">
                    Adding your professional profiles helps us better understand your background and generate more relevant questions.
                </p>

                <div className="space-y-4">
                    {/* LinkedIn URL */}
                    <Input
                        label="LinkedIn Profile"
                        type="url"
                        placeholder="https://linkedin.com/in/yourprofile"
                        leftIcon={<LinkedinIcon />}
                        error={errors.linkedinUrl?.message}
                        helperText="Optional - helps us understand your professional network"
                        {...register('linkedinUrl')}
                    />

                    {/* GitHub URL */}
                    <Input
                        label="GitHub Profile"
                        type="url"
                        placeholder="https://github.com/yourusername"
                        leftIcon={<GithubIcon />}
                        error={errors.githubUrl?.message}
                        helperText="Optional - for technical roles, helps assess coding experience"
                        {...register('githubUrl')}
                    />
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