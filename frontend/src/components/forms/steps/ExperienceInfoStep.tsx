import React, { useEffect, useState } from 'react';
import { useForm, useFieldArray } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { PlusIcon, TrashIcon, BriefcaseIcon, GraduationCapIcon, AwardIcon } from 'lucide-react';
import { Input } from '../../ui/Input';
import { Select } from '../../ui/Select';
import { Textarea } from '../../ui/Textarea';
import { Button } from '../../ui/Button';
import { experienceInfoSchema, ExperienceInfoFormData } from '../../../schemas';
import { ExperienceInfo, EducationLevel } from '../../../types';

interface ExperienceInfoStepProps {
    data: { experienceInfo?: ExperienceInfo };
    updateData: (data: { experienceInfo: ExperienceInfo }) => void;
    onValidationChange?: (isValid: boolean) => void;
}

const educationLevelOptions = [
    { value: EducationLevel.HIGH_SCHOOL, label: 'High School' },
    { value: EducationLevel.ASSOCIATE, label: 'Associate Degree' },
    { value: EducationLevel.BACHELOR, label: 'Bachelor\'s Degree' },
    { value: EducationLevel.MASTER, label: 'Master\'s Degree' },
    { value: EducationLevel.PHD, label: 'PhD' },
    { value: EducationLevel.BOOTCAMP, label: 'Bootcamp' },
    { value: EducationLevel.SELF_TAUGHT, label: 'Self-Taught' }
];

export const ExperienceInfoStep: React.FC<ExperienceInfoStepProps> = ({
    data,
    updateData,
    onValidationChange
}) => {
    const [certificationInput, setCertificationInput] = useState('');

    const {
        register,
        control,
        handleSubmit,
        watch,
        formState: { errors, isValid },
        setValue,
        trigger,
        getValues
    } = useForm<ExperienceInfoFormData>({
        resolver: zodResolver(experienceInfoSchema),
        mode: 'onChange',
        defaultValues: data.experienceInfo || {
            totalYears: 0,
            currentRole: '',
            currentCompany: '',
            previousRoles: [],
            educationLevel: EducationLevel.BACHELOR,
            certifications: []
        }
    });

    const { fields: roleFields, append: appendRole, remove: removeRole } = useFieldArray({
        control,
        name: 'previousRoles'
    });

    const { fields: certFields, append: appendCert, remove: removeCert } = useFieldArray({
        control,
        name: 'certifications'
    });

    // Watch all form values
    const formValues = watch();

    // Update parent data when form changes
    useEffect(() => {
        if (isValid) {
            updateData({ experienceInfo: formValues });
        }
    }, [formValues, isValid, updateData]);

    // Notify parent about validation state
    useEffect(() => {
        onValidationChange?.(isValid);
    }, [isValid, onValidationChange]);

    // Set initial values if data exists
    useEffect(() => {
        if (data.experienceInfo) {
            Object.entries(data.experienceInfo).forEach(([key, value]) => {
                setValue(key as keyof ExperienceInfoFormData, value);
            });
            trigger();
        }
    }, [data.experienceInfo, setValue, trigger]);

    const addPreviousRole = () => {
        appendRole({
            title: '',
            company: '',
            duration: '',
            description: '',
            technologies: []
        });
    };

    const addCertification = () => {
        if (certificationInput.trim()) {
            appendCert(certificationInput.trim());
            setCertificationInput('');
        }
    };

    const handleCertificationKeyPress = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            addCertification();
        }
    };

    return (
        <div className="space-y-8">
            {/* Current Experience */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <BriefcaseIcon className="w-5 h-5 mr-2" />
                    Current Experience
                </h3>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <Input
                        label="Total Years of Experience *"
                        type="number"
                        min="0"
                        max="50"
                        placeholder="5"
                        error={errors.totalYears?.message}
                        helperText="Include all relevant professional experience"
                        {...register('totalYears', { valueAsNumber: true })}
                    />

                    <Select
                        label="Education Level *"
                        options={educationLevelOptions}
                        placeholder="Select your education level"
                        error={errors.educationLevel?.message}
                        {...register('educationLevel')}
                    />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-6">
                    <Input
                        label="Current Role"
                        placeholder="Senior Software Engineer"
                        error={errors.currentRole?.message}
                        helperText="Leave blank if not currently employed"
                        {...register('currentRole')}
                    />

                    <Input
                        label="Current Company"
                        placeholder="Tech Corp Inc."
                        error={errors.currentCompany?.message}
                        {...register('currentCompany')}
                    />
                </div>
            </div>

            {/* Previous Roles */}
            <div>
                <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-medium text-gray-900 flex items-center">
                        <BriefcaseIcon className="w-5 h-5 mr-2" />
                        Previous Roles
                    </h3>
                    <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={addPreviousRole}
                        className="flex items-center"
                    >
                        <PlusIcon className="w-4 h-4 mr-2" />
                        Add Role
                    </Button>
                </div>

                {roleFields.length === 0 ? (
                    <div className="text-center py-8 bg-gray-50 rounded-lg border-2 border-dashed border-gray-300">
                        <BriefcaseIcon className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                        <p className="text-gray-500 mb-4">No previous roles added yet</p>
                        <Button
                            type="button"
                            variant="outline"
                            onClick={addPreviousRole}
                            className="flex items-center"
                        >
                            <PlusIcon className="w-4 h-4 mr-2" />
                            Add Your First Role
                        </Button>
                    </div>
                ) : (
                    <div className="space-y-6">
                        {roleFields.map((field, index) => (
                            <div key={field.id} className="bg-gray-50 p-6 rounded-lg border">
                                <div className="flex items-center justify-between mb-4">
                                    <h4 className="text-md font-medium text-gray-900">
                                        Role #{index + 1}
                                    </h4>
                                    <Button
                                        type="button"
                                        variant="ghost"
                                        size="sm"
                                        onClick={() => removeRole(index)}
                                        className="text-red-600 hover:text-red-700"
                                    >
                                        <TrashIcon className="w-4 h-4" />
                                    </Button>
                                </div>

                                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                                    <Input
                                        label="Job Title *"
                                        placeholder="Software Engineer"
                                        error={errors.previousRoles?.[index]?.title?.message}
                                        {...register(`previousRoles.${index}.title`)}
                                    />

                                    <Input
                                        label="Company *"
                                        placeholder="Previous Company Inc."
                                        error={errors.previousRoles?.[index]?.company?.message}
                                        {...register(`previousRoles.${index}.company`)}
                                    />
                                </div>

                                <div className="mb-4">
                                    <Input
                                        label="Duration *"
                                        placeholder="Jan 2020 - Dec 2022 (2 years)"
                                        error={errors.previousRoles?.[index]?.duration?.message}
                                        helperText="Include start and end dates"
                                        {...register(`previousRoles.${index}.duration`)}
                                    />
                                </div>

                                <div className="mb-4">
                                    <Textarea
                                        label="Description"
                                        placeholder="Describe your key responsibilities and achievements..."
                                        rows={3}
                                        error={errors.previousRoles?.[index]?.description?.message}
                                        {...register(`previousRoles.${index}.description`)}
                                    />
                                </div>

                                <div>
                                    <Input
                                        label="Technologies Used"
                                        placeholder="Python, React, PostgreSQL (comma-separated)"
                                        error={errors.previousRoles?.[index]?.technologies?.message}
                                        helperText="List the main technologies you worked with"
                                        {...register(`previousRoles.${index}.technologies`)}
                                    />
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Certifications */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <AwardIcon className="w-5 h-5 mr-2" />
                    Certifications
                </h3>

                <div className="flex gap-2 mb-4">
                    <Input
                        placeholder="Enter certification name"
                        value={certificationInput}
                        onChange={(e) => setCertificationInput(e.target.value)}
                        onKeyPress={handleCertificationKeyPress}
                        className="flex-1"
                    />
                    <Button
                        type="button"
                        variant="outline"
                        onClick={addCertification}
                        disabled={!certificationInput.trim()}
                    >
                        <PlusIcon className="w-4 h-4" />
                    </Button>
                </div>

                {certFields.length > 0 && (
                    <div className="space-y-2">
                        {certFields.map((field, index) => (
                            <div key={field.id} className="flex items-center justify-between bg-blue-50 px-3 py-2 rounded-md">
                                <span className="text-sm text-blue-900">{field.value}</span>
                                <Button
                                    type="button"
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => removeCert(index)}
                                    className="text-red-600 hover:text-red-700"
                                >
                                    <TrashIcon className="w-4 h-4" />
                                </Button>
                            </div>
                        ))}
                    </div>
                )}

                {certFields.length === 0 && (
                    <p className="text-sm text-gray-500 italic">
                        No certifications added yet. Add relevant professional certifications to strengthen your profile.
                    </p>
                )}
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