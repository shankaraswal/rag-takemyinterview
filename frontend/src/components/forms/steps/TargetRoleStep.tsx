import React, { useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { TargetIcon, TrendingUpIcon, BuildingIcon, MapPinIcon, DollarSignIcon } from 'lucide-react';
import { Input } from '../../ui/Input';
import { Select } from '../../ui/Select';
import { targetRoleInfoSchema, TargetRoleInfoFormData } from '../../../schemas';
import { TargetRoleInfo, ExperienceLevel, CompanySize, WorkMode } from '../../../types';

interface TargetRoleStepProps {
    data: { targetRole?: TargetRoleInfo };
    updateData: (data: { targetRole: TargetRoleInfo }) => void;
    onValidationChange?: (isValid: boolean) => void;
}

const experienceLevelOptions = [
    { value: ExperienceLevel.ENTRY, label: 'Entry Level (0-2 years)' },
    { value: ExperienceLevel.JUNIOR, label: 'Junior (2-4 years)' },
    { value: ExperienceLevel.MID, label: 'Mid-Level (4-7 years)' },
    { value: ExperienceLevel.SENIOR, label: 'Senior (7-10 years)' },
    { value: ExperienceLevel.LEAD, label: 'Lead (10+ years)' },
    { value: ExperienceLevel.PRINCIPAL, label: 'Principal (12+ years)' },
    { value: ExperienceLevel.EXECUTIVE, label: 'Executive (15+ years)' }
];

const companySizeOptions = [
    { value: CompanySize.STARTUP, label: 'Startup (1-50 employees)' },
    { value: CompanySize.SMALL, label: 'Small (51-200 employees)' },
    { value: CompanySize.MEDIUM, label: 'Medium (201-1000 employees)' },
    { value: CompanySize.LARGE, label: 'Large (1001-5000 employees)' },
    { value: CompanySize.ENTERPRISE, label: 'Enterprise (5000+ employees)' }
];

const workModeOptions = [
    { value: WorkMode.REMOTE, label: 'Remote' },
    { value: WorkMode.HYBRID, label: 'Hybrid' },
    { value: WorkMode.ONSITE, label: 'On-site' }
];

const currencyOptions = [
    { value: 'USD', label: 'USD ($)' },
    { value: 'EUR', label: 'EUR (€)' },
    { value: 'GBP', label: 'GBP (£)' },
    { value: 'CAD', label: 'CAD (C$)' },
    { value: 'AUD', label: 'AUD (A$)' }
];

export const TargetRoleStep: React.FC<TargetRoleStepProps> = ({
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
    } = useForm<TargetRoleInfoFormData>({
        resolver: zodResolver(targetRoleInfoSchema),
        mode: 'onChange',
        defaultValues: data.targetRole || {
            title: '',
            level: ExperienceLevel.MID,
            industry: '',
            companySize: CompanySize.MEDIUM,
            workMode: WorkMode.HYBRID,
            expectedSalary: {
                min: 0,
                max: 0,
                currency: 'USD'
            }
        }
    });

    // Watch all form values
    const formValues = watch();
    const watchSalary = watch('expectedSalary');

    // Update parent data when form changes
    useEffect(() => {
        if (isValid) {
            updateData({ targetRole: formValues });
        }
    }, [formValues, isValid, updateData]);

    // Notify parent about validation state
    useEffect(() => {
        onValidationChange?.(isValid);
    }, [isValid, onValidationChange]);

    // Set initial values if data exists
    useEffect(() => {
        if (data.targetRole) {
            Object.entries(data.targetRole).forEach(([key, value]) => {
                setValue(key as keyof TargetRoleInfoFormData, value);
            });
            trigger();
        }
    }, [data.targetRole, setValue, trigger]);

    return (
        <div className="space-y-8">
            {/* Role Information */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <TargetIcon className="w-5 h-5 mr-2" />
                    Target Role
                </h3>

                <div className="space-y-6">
                    <Input
                        label="Job Title *"
                        placeholder="Senior Software Engineer"
                        error={errors.title?.message}
                        helperText="Be specific about the role you're targeting"
                        {...register('title')}
                    />

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <Select
                            label="Experience Level *"
                            options={experienceLevelOptions}
                            placeholder="Select experience level"
                            error={errors.level?.message}
                            {...register('level')}
                        />

                        <Input
                            label="Industry"
                            placeholder="Technology, Healthcare, Finance, etc."
                            error={errors.industry?.message}
                            helperText="Optional - helps tailor questions to your field"
                            {...register('industry')}
                        />
                    </div>
                </div>
            </div>

            {/* Company Preferences */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <BuildingIcon className="w-5 h-5 mr-2" />
                    Company Preferences
                </h3>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <Select
                        label="Preferred Company Size"
                        options={companySizeOptions}
                        placeholder="Select company size"
                        error={errors.companySize?.message}
                        helperText="This helps us understand the work environment you prefer"
                        {...register('companySize')}
                    />

                    <Select
                        label="Work Mode *"
                        options={workModeOptions}
                        placeholder="Select work mode"
                        error={errors.workMode?.message}
                        {...register('workMode')}
                    />
                </div>
            </div>

            {/* Salary Expectations */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <DollarSignIcon className="w-5 h-5 mr-2" />
                    Salary Expectations
                </h3>

                <p className="text-sm text-gray-600 mb-4">
                    Optional - This information helps us understand your career level and generate appropriate questions.
                    Your salary expectations will not be shared.
                </p>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <Input
                        label="Minimum Salary"
                        type="number"
                        min="0"
                        placeholder="80000"
                        error={errors.expectedSalary?.min?.message}
                        {...register('expectedSalary.min', { valueAsNumber: true })}
                    />

                    <Input
                        label="Maximum Salary"
                        type="number"
                        min="0"
                        placeholder="120000"
                        error={errors.expectedSalary?.max?.message}
                        {...register('expectedSalary.max', { valueAsNumber: true })}
                    />

                    <Select
                        label="Currency"
                        options={currencyOptions}
                        error={errors.expectedSalary?.currency?.message}
                        {...register('expectedSalary.currency')}
                    />
                </div>

                {watchSalary?.min && watchSalary?.max && watchSalary.min > 0 && watchSalary.max > 0 && (
                    <div className="mt-4 p-4 bg-blue-50 rounded-lg">
                        <p className="text-sm text-blue-800">
                            <strong>Salary Range:</strong> {watchSalary.currency} {watchSalary.min.toLocaleString()} - {watchSalary.currency} {watchSalary.max.toLocaleString()}
                        </p>
                    </div>
                )}
            </div>

            {/* Career Goals */}
            <div className="bg-gray-50 p-6 rounded-lg">
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <TrendingUpIcon className="w-5 h-5 mr-2" />
                    Why This Information Matters
                </h3>

                <div className="space-y-3 text-sm text-gray-700">
                    <div className="flex items-start">
                        <div className="w-2 h-2 bg-blue-500 rounded-full mt-2 mr-3 flex-shrink-0"></div>
                        <p>
                            <strong>Targeted Questions:</strong> We'll generate interview questions specific to your target role and experience level.
                        </p>
                    </div>
                    <div className="flex items-start">
                        <div className="w-2 h-2 bg-blue-500 rounded-full mt-2 mr-3 flex-shrink-0"></div>
                        <p>
                            <strong>Industry Context:</strong> Questions will be tailored to your industry and company size preferences.
                        </p>
                    </div>
                    <div className="flex items-start">
                        <div className="w-2 h-2 bg-blue-500 rounded-full mt-2 mr-3 flex-shrink-0"></div>
                        <p>
                            <strong>Appropriate Difficulty:</strong> Question complexity will match your experience level and career goals.
                        </p>
                    </div>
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