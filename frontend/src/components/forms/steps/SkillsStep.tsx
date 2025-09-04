import React, { useEffect, useState } from 'react';
import { useForm, useFieldArray } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { PlusIcon, TrashIcon, CodeIcon, UsersIcon, LanguagesIcon, WrenchIcon, LayersIcon } from 'lucide-react';
import { Input } from '../../ui/Input';
import { Select } from '../../ui/Select';
import { Button } from '../../ui/Button';
import { skillsInfoSchema, SkillsInfoFormData } from '../../../schemas';
import { SkillsInfo, SkillLevel, LanguageProficiency } from '../../../types';

interface SkillsStepProps {
    data: { skills?: SkillsInfo };
    updateData: (data: { skills: SkillsInfo }) => void;
    onValidationChange?: (isValid: boolean) => void;
}

const skillLevelOptions = [
    { value: SkillLevel.BEGINNER, label: 'Beginner (0-1 years)' },
    { value: SkillLevel.INTERMEDIATE, label: 'Intermediate (1-3 years)' },
    { value: SkillLevel.ADVANCED, label: 'Advanced (3-5 years)' },
    { value: SkillLevel.EXPERT, label: 'Expert (5+ years)' }
];

const languageProficiencyOptions = [
    { value: LanguageProficiency.BASIC, label: 'Basic' },
    { value: LanguageProficiency.CONVERSATIONAL, label: 'Conversational' },
    { value: LanguageProficiency.FLUENT, label: 'Fluent' },
    { value: LanguageProficiency.NATIVE, label: 'Native' }
];

export const SkillsStep: React.FC<SkillsStepProps> = ({
    data,
    updateData,
    onValidationChange
}) => {
    const [softSkillInput, setSoftSkillInput] = useState('');
    const [frameworkInput, setFrameworkInput] = useState('');
    const [toolInput, setToolInput] = useState('');

    const {
        register,
        control,
        handleSubmit,
        watch,
        formState: { errors, isValid },
        setValue,
        trigger
    } = useForm<SkillsInfoFormData>({
        resolver: zodResolver(skillsInfoSchema),
        mode: 'onChange',
        defaultValues: data.skills || {
            technical: [],
            soft: [],
            languages: [],
            frameworks: [],
            tools: []
        }
    });

    const { fields: techFields, append: appendTech, remove: removeTech } = useFieldArray({
        control,
        name: 'technical'
    });

    const { fields: langFields, append: appendLang, remove: removeLang } = useFieldArray({
        control,
        name: 'languages'
    });

    const { fields: softFields, append: appendSoft, remove: removeSoft } = useFieldArray({
        control,
        name: 'soft'
    });

    const { fields: frameworkFields, append: appendFramework, remove: removeFramework } = useFieldArray({
        control,
        name: 'frameworks'
    });

    const { fields: toolFields, append: appendTool, remove: removeTool } = useFieldArray({
        control,
        name: 'tools'
    });

    // Watch all form values
    const formValues = watch();

    // Update parent data when form changes
    useEffect(() => {
        if (isValid) {
            updateData({ skills: formValues });
        }
    }, [formValues, isValid, updateData]);

    // Notify parent about validation state
    useEffect(() => {
        onValidationChange?.(isValid);
    }, [isValid, onValidationChange]);

    // Set initial values if data exists
    useEffect(() => {
        if (data.skills) {
            Object.entries(data.skills).forEach(([key, value]) => {
                setValue(key as keyof SkillsInfoFormData, value);
            });
            trigger();
        }
    }, [data.skills, setValue, trigger]);

    const addTechnicalSkill = () => {
        appendTech({
            name: '',
            level: SkillLevel.INTERMEDIATE,
            yearsOfExperience: 1
        });
    };

    const addLanguageSkill = () => {
        appendLang({
            name: '',
            proficiency: LanguageProficiency.CONVERSATIONAL
        });
    };

    const addSoftSkill = () => {
        if (softSkillInput.trim()) {
            appendSoft(softSkillInput.trim());
            setSoftSkillInput('');
        }
    };

    const addFramework = () => {
        if (frameworkInput.trim()) {
            appendFramework(frameworkInput.trim());
            setFrameworkInput('');
        }
    };

    const addTool = () => {
        if (toolInput.trim()) {
            appendTool(toolInput.trim());
            setToolInput('');
        }
    };

    const handleKeyPress = (e: React.KeyboardEvent, action: () => void) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            action();
        }
    };

    return (
        <div className="space-y-8">
            {/* Technical Skills */}
            <div>
                <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-medium text-gray-900 flex items-center">
                        <CodeIcon className="w-5 h-5 mr-2" />
                        Technical Skills
                    </h3>
                    <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={addTechnicalSkill}
                        className="flex items-center"
                    >
                        <PlusIcon className="w-4 h-4 mr-2" />
                        Add Skill
                    </Button>
                </div>

                {techFields.length === 0 ? (
                    <div className="text-center py-8 bg-gray-50 rounded-lg border-2 border-dashed border-gray-300">
                        <CodeIcon className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                        <p className="text-gray-500 mb-4">No technical skills added yet</p>
                        <Button
                            type="button"
                            variant="outline"
                            onClick={addTechnicalSkill}
                        >
                            <PlusIcon className="w-4 h-4 mr-2" />
                            Add Your First Technical Skill
                        </Button>
                    </div>
                ) : (
                    <div className="space-y-4">
                        {techFields.map((field, index) => (
                            <div key={field.id} className="bg-gray-50 p-4 rounded-lg border">
                                <div className="flex items-center justify-between mb-4">
                                    <h4 className="text-md font-medium text-gray-900">
                                        Technical Skill #{index + 1}
                                    </h4>
                                    <Button
                                        type="button"
                                        variant="ghost"
                                        size="sm"
                                        onClick={() => removeTech(index)}
                                        className="text-red-600 hover:text-red-700"
                                    >
                                        <TrashIcon className="w-4 h-4" />
                                    </Button>
                                </div>

                                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                    <Input
                                        label="Skill Name *"
                                        placeholder="Python, JavaScript, etc."
                                        error={errors.technical?.[index]?.name?.message}
                                        {...register(`technical.${index}.name`)}
                                    />

                                    <Select
                                        label="Skill Level *"
                                        options={skillLevelOptions}
                                        error={errors.technical?.[index]?.level?.message}
                                        {...register(`technical.${index}.level`)}
                                    />

                                    <Input
                                        label="Years of Experience *"
                                        type="number"
                                        min="0"
                                        max="50"
                                        placeholder="3"
                                        error={errors.technical?.[index]?.yearsOfExperience?.message}
                                        {...register(`technical.${index}.yearsOfExperience`, { valueAsNumber: true })}
                                    />
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Language Skills */}
            <div>
                <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-medium text-gray-900 flex items-center">
                        <LanguagesIcon className="w-5 h-5 mr-2" />
                        Language Skills
                    </h3>
                    <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={addLanguageSkill}
                        className="flex items-center"
                    >
                        <PlusIcon className="w-4 h-4 mr-2" />
                        Add Language
                    </Button>
                </div>

                {langFields.length === 0 ? (
                    <div className="text-center py-6 bg-gray-50 rounded-lg border-2 border-dashed border-gray-300">
                        <p className="text-gray-500 mb-4">No languages added yet</p>
                        <Button
                            type="button"
                            variant="outline"
                            onClick={addLanguageSkill}
                        >
                            <PlusIcon className="w-4 h-4 mr-2" />
                            Add Language
                        </Button>
                    </div>
                ) : (
                    <div className="space-y-4">
                        {langFields.map((field, index) => (
                            <div key={field.id} className="bg-gray-50 p-4 rounded-lg border">
                                <div className="flex items-center justify-between mb-4">
                                    <h4 className="text-md font-medium text-gray-900">
                                        Language #{index + 1}
                                    </h4>
                                    <Button
                                        type="button"
                                        variant="ghost"
                                        size="sm"
                                        onClick={() => removeLang(index)}
                                        className="text-red-600 hover:text-red-700"
                                    >
                                        <TrashIcon className="w-4 h-4" />
                                    </Button>
                                </div>

                                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                    <Input
                                        label="Language *"
                                        placeholder="English, Spanish, etc."
                                        error={errors.languages?.[index]?.name?.message}
                                        {...register(`languages.${index}.name`)}
                                    />

                                    <Select
                                        label="Proficiency *"
                                        options={languageProficiencyOptions}
                                        error={errors.languages?.[index]?.proficiency?.message}
                                        {...register(`languages.${index}.proficiency`)}
                                    />
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Soft Skills */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <UsersIcon className="w-5 h-5 mr-2" />
                    Soft Skills
                </h3>

                <div className="flex gap-2 mb-4">
                    <Input
                        placeholder="Leadership, Communication, etc."
                        value={softSkillInput}
                        onChange={(e) => setSoftSkillInput(e.target.value)}
                        onKeyPress={(e) => handleKeyPress(e, addSoftSkill)}
                        className="flex-1"
                    />
                    <Button
                        type="button"
                        variant="outline"
                        onClick={addSoftSkill}
                        disabled={!softSkillInput.trim()}
                    >
                        <PlusIcon className="w-4 h-4" />
                    </Button>
                </div>

                {softFields.length > 0 && (
                    <div className="flex flex-wrap gap-2">
                        {softFields.map((field, index) => (
                            <div key={field.id} className="flex items-center bg-blue-50 px-3 py-1 rounded-full">
                                <span className="text-sm text-blue-900">{field.value}</span>
                                <Button
                                    type="button"
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => removeSoft(index)}
                                    className="ml-2 p-0 h-auto text-red-600 hover:text-red-700"
                                >
                                    <TrashIcon className="w-3 h-3" />
                                </Button>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Frameworks */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <LayersIcon className="w-5 h-5 mr-2" />
                    Frameworks & Libraries
                </h3>

                <div className="flex gap-2 mb-4">
                    <Input
                        placeholder="React, Django, Spring Boot, etc."
                        value={frameworkInput}
                        onChange={(e) => setFrameworkInput(e.target.value)}
                        onKeyPress={(e) => handleKeyPress(e, addFramework)}
                        className="flex-1"
                    />
                    <Button
                        type="button"
                        variant="outline"
                        onClick={addFramework}
                        disabled={!frameworkInput.trim()}
                    >
                        <PlusIcon className="w-4 h-4" />
                    </Button>
                </div>

                {frameworkFields.length > 0 && (
                    <div className="flex flex-wrap gap-2">
                        {frameworkFields.map((field, index) => (
                            <div key={field.id} className="flex items-center bg-green-50 px-3 py-1 rounded-full">
                                <span className="text-sm text-green-900">{field.value}</span>
                                <Button
                                    type="button"
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => removeFramework(index)}
                                    className="ml-2 p-0 h-auto text-red-600 hover:text-red-700"
                                >
                                    <TrashIcon className="w-3 h-3" />
                                </Button>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            {/* Tools */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4 flex items-center">
                    <WrenchIcon className="w-5 h-5 mr-2" />
                    Tools & Technologies
                </h3>

                <div className="flex gap-2 mb-4">
                    <Input
                        placeholder="Git, Docker, AWS, etc."
                        value={toolInput}
                        onChange={(e) => setToolInput(e.target.value)}
                        onKeyPress={(e) => handleKeyPress(e, addTool)}
                        className="flex-1"
                    />
                    <Button
                        type="button"
                        variant="outline"
                        onClick={addTool}
                        disabled={!toolInput.trim()}
                    >
                        <PlusIcon className="w-4 h-4" />
                    </Button>
                </div>

                {toolFields.length > 0 && (
                    <div className="flex flex-wrap gap-2">
                        {toolFields.map((field, index) => (
                            <div key={field.id} className="flex items-center bg-purple-50 px-3 py-1 rounded-full">
                                <span className="text-sm text-purple-900">{field.value}</span>
                                <Button
                                    type="button"
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => removeTool(index)}
                                    className="ml-2 p-0 h-auto text-red-600 hover:text-red-700"
                                >
                                    <TrashIcon className="w-3 h-3" />
                                </Button>
                            </div>
                        ))}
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