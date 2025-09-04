import React, { useEffect, useState } from 'react';
import { useForm, useFieldArray } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { SettingsIcon, ClockIcon, TargetIcon, PlusIcon, TrashIcon } from 'lucide-react';
import { Input } from '../../ui/Input';
import { Select } from '../../ui/Select';
import { Button } from '../../ui/Button';
import { preferencesInfoSchema, PreferencesInfoFormData } from '../../../schemas';
import { PreferencesInfo, InterviewType, DifficultyLevel } from '../../../types';

interface PreferencesStepProps {
    data: { preferences?: PreferencesInfo };
    updateData: (data: { preferences: PreferencesInfo }) => void;
    onValidationChange?: (isValid: boolean) => void;
}

const interviewTypeOptions = [
    { value: InterviewType.TECHNICAL, label: 'Technical Interview' },
    { value: InterviewType.BEHAVIORAL, label: 'Behavioral Interview' },
    { value: InterviewType.SYSTEM_DESIGN, label: 'System Design' },
    { value: InterviewType.CODING, label: 'Coding Challenge' },
    { value: InterviewType.CASE_STUDY, label: 'Case Study' }
];

const difficultyLevelOptions = [
    { value: DifficultyLevel.EASY, label: 'Easy - Entry to Mid-level' },
    { value: DifficultyLevel.MEDIUM, label: 'Medium - Mid to Senior level' },
    { value: DifficultyLevel.HARD, label: 'Hard - Senior to Principal level' }
];

export const PreferencesStep: React.FC<PreferencesStepProps> = ({
    data,
    updateData,
    onValidationChange
}) => {
    const [focusAreaInput, setFocusAreaInput] = useState('');

    const {
        register,
        control,
        handleSubmit,
        watch,
        formState: { errors, isValid },
        setValue,
        trigger
    } = useForm<PreferencesInfoFormData>({
        resolver: zodResolver(preferencesInfoSchema),
        mode: 'onChange',
        defaultValues: data.preferences || {
            interviewTypes: [InterviewType.TECHNICAL],
            focusAreas: [],
            difficultyLevel: DifficultyLevel.MEDIUM,
            questionCount: 20,
            timeAllocation: 60
        }
    });

    const { fields: focusFields, append: appendFocus, remove: removeFocus } = useFieldArray({
        control,
        name: 'focusAreas'
    });

    // Watch all form values
    const formValues = watch();
    const watchQuestionCount = watch('questionCount');
    const watchTimeAllocation = watch('timeAllocation');
    const watchInterviewTypes = watch('interviewTypes');

    // Update parent data when form changes
    useEffect(() => {
        if (isValid) {
            updateData({ preferences: formValues });
        }
    }, [formValues, isValid, updateData]);

    // Notify parent about validation state
    useEffect(() => {
        onValidationChange?.(isValid);
    }, [isValid, onValidationChange]);

    // Set initial values if data exists
    useEffect(() => {
        if (data.preferences) {
            Object.entries(data.preferences).forEach(([key, value]) => {
                setValue(key as keyof PreferencesInfoFormData, value);
            });
            trigger();
        }
    }, [data.preferences, setValue, trigger]);

    const addFocusArea = () => {
        if (focusAreaInput.trim()) {
            appendFocus(focusAreaInput.trim());
            setFocusAreaInput('');
        }
    };

    const handleFocusAreaKeyPress = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            addFocusArea();
        }
    };

    const handleInterviewTypeChange = (type: InterviewType, checked: boolean) => {
        const currentTypes = formValues.interviewTypes || [];
        let newTypes: InterviewType[];

        if (checked) {
            newTypes = [...currentTypes, type];
        } else {
            newTypes = currentTypes.filter(t => t !== type);
        }

        setValue('interviewTypes', newTypes);
        trigger('interviewTypes');
    };

    const estimatedTimePerQuestion = watchTimeAllocation && watchQuestionCount
        ? Math.round(watchTimeAllocation / watchQuestionCount)
        : 0;

    return (
        <div className="space-y-8">
            {/* Interview Types */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <TargetIcon className="w-5 h-5 mr-2" />
                    Interview Types
                </h3>

                <p className="text-sm text-gray-600 mb-4">
                    Select the types of interviews you want to prepare for. We'll generate questions specific to each type.
                </p>

                <div className="space-y-3">
                    {interviewTypeOptions.map((option) => (
                        <label key={option.value} className="flex items-center">
                            <input
                                type="checkbox"
                                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                checked={watchInterviewTypes?.includes(option.value) || false}
                                onChange={(e) => handleInterviewTypeChange(option.value, e.target.checked)}
                            />
                            <span className="ml-3 text-sm text-gray-700">{option.label}</span>
                        </label>
                    ))}
                </div>

                {errors.interviewTypes && (
                    <p className="mt-2 text-sm text-red-600">{errors.interviewTypes.message}</p>
                )}
            </div>

            {/* Question Configuration */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <SettingsIcon className="w-5 h-5 mr-2" />
                    Question Configuration
                </h3>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                        <Input
                            label="Number of Questions *"
                            type="number"
                            min="5"
                            max="100"
                            placeholder="20"
                            error={errors.questionCount?.message}
                            helperText="Recommended: 15-30 questions for a comprehensive assessment"
                            {...register('questionCount', { valueAsNumber: true })}
                        />
                    </div>

                    <div>
                        <Select
                            label="Difficulty Level *"
                            options={difficultyLevelOptions}
                            placeholder="Select difficulty level"
                            error={errors.difficultyLevel?.message}
                            helperText="Choose based on your target role level"
                            {...register('difficultyLevel')}
                        />
                    </div>
                </div>
            </div>

            {/* Time Allocation */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <ClockIcon className="w-5 h-5 mr-2" />
                    Time Allocation
                </h3>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                        <Input
                            label="Total Time (minutes)"
                            type="number"
                            min="15"
                            max="300"
                            placeholder="60"
                            error={errors.timeAllocation?.message}
                            helperText="Optional - helps estimate time per question"
                            {...register('timeAllocation', { valueAsNumber: true })}
                        />
                    </div>

                    {estimatedTimePerQuestion > 0 && (
                        <div className="flex items-end">
                            <div className="bg-blue-50 p-4 rounded-lg w-full">
                                <p className="text-sm text-blue-800">
                                    <strong>Estimated time per question:</strong> {estimatedTimePerQuestion} minutes
                                </p>
                                <p className="text-xs text-blue-600 mt-1">
                                    This helps you pace yourself during practice
                                </p>
                            </div>
                        </div>
                    )}
                </div>
            </div>

            {/* Focus Areas */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <TargetIcon className="w-5 h-5 mr-2" />
                    Focus Areas
                </h3>

                <p className="text-sm text-gray-600 mb-4">
                    Specify particular topics, technologies, or skills you want to focus on. This helps us generate more targeted questions.
                </p>

                <div className="flex gap-2 mb-4">
                    <Input
                        placeholder="Python, Leadership, System Architecture, etc."
                        value={focusAreaInput}
                        onChange={(e) => setFocusAreaInput(e.target.value)}
                        onKeyPress={handleFocusAreaKeyPress}
                        className="flex-1"
                    />
                    <Button
                        type="button"
                        variant="outline"
                        onClick={addFocusArea}
                        disabled={!focusAreaInput.trim()}
                    >
                        <PlusIcon className="w-4 h-4" />
                    </Button>
                </div>

                {focusFields.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                        {focusFields.map((field, index) => (
                            <div key={field.id} className="flex items-center bg-blue-50 px-3 py-2 rounded-md">
                                <span className="text-sm text-blue-900">{field.value}</span>
                                <Button
                                    type="button"
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => removeFocus(index)}
                                    className="ml-2 p-0 h-auto text-red-600 hover:text-red-700"
                                >
                                    <TrashIcon className="w-3 h-3" />
                                </Button>
                            </div>
                        ))}
                    </div>
                ) : (
                    <p className="text-sm text-gray-500 italic">
                        No focus areas specified. Questions will be generated based on your general profile.
                    </p>
                )}
            </div>

            {/* Summary */}
            <div className="bg-gray-50 p-6 rounded-lg">
                <h3 className="text-lg font-medium text-gray-900 mb-4">
                    Assessment Summary
                </h3>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                    <div>
                        <p className="text-gray-600">Interview Types:</p>
                        <p className="font-medium text-gray-900">
                            {watchInterviewTypes?.length ?
                                watchInterviewTypes.map(type =>
                                    interviewTypeOptions.find(opt => opt.value === type)?.label
                                ).join(', ') :
                                'None selected'
                            }
                        </p>
                    </div>

                    <div>
                        <p className="text-gray-600">Question Count:</p>
                        <p className="font-medium text-gray-900">{watchQuestionCount || 0} questions</p>
                    </div>

                    <div>
                        <p className="text-gray-600">Difficulty Level:</p>
                        <p className="font-medium text-gray-900">
                            {difficultyLevelOptions.find(opt => opt.value === formValues.difficultyLevel)?.label || 'Not selected'}
                        </p>
                    </div>

                    <div>
                        <p className="text-gray-600">Total Time:</p>
                        <p className="font-medium text-gray-900">
                            {watchTimeAllocation ? `${watchTimeAllocation} minutes` : 'Not specified'}
                        </p>
                    </div>
                </div>

                {focusFields.length > 0 && (
                    <div className="mt-4">
                        <p className="text-gray-600 text-sm">Focus Areas:</p>
                        <p className="font-medium text-gray-900 text-sm">
                            {focusFields.map(field => field.value).join(', ')}
                        </p>
                    </div>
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