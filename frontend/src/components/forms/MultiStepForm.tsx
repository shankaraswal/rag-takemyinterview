import React from 'react';
import { clsx } from 'clsx';
import { ArrowLeftIcon, ArrowRightIcon, SaveIcon } from 'lucide-react';
import { ProgressIndicator } from '../ui/ProgressIndicator';
import { Button } from '../ui/Button';
import { useMultiStepForm, FormStep } from '../../hooks/useMultiStepForm';

interface MultiStepFormProps {
    steps: FormStep[];
    onComplete: (data: any) => void;
    onSave?: (data: any) => void;
    className?: string;
    showSaveButton?: boolean;
    autoSave?: boolean;
    storageKey?: string;
    loading?: boolean;
    initialData?: any;
}

export const MultiStepForm: React.FC<MultiStepFormProps> = ({
    steps,
    onComplete,
    onSave,
    className,
    showSaveButton = true,
    autoSave = true,
    storageKey = 'candidateProfileForm',
    loading = false,
    initialData
}) => {
    const {
        currentStep,
        currentStepIndex,
        completedSteps,
        isFirstStep,
        isLastStep,
        canGoNext,
        canGoPrevious,
        goToNext,
        goToPrevious,
        goToStep,
        formData,
        updateFormData,
        validateCurrentStep
    } = useMultiStepForm({
        steps,
        onComplete,
        autoSave,
        storageKey,
        initialData
    });

    const currentStepConfig = steps[currentStepIndex];
    const CurrentStepComponent = currentStepConfig?.component;

    const handleNext = async () => {
        await goToNext();
    };

    const handlePrevious = () => {
        goToPrevious();
    };

    const handleSave = () => {
        onSave?.(formData);
    };

    const handleStepClick = (stepId: string) => {
        // Only allow navigation to completed steps or the next step
        const stepIndex = steps.findIndex(s => s.id === stepId);
        const canNavigate = completedSteps.includes(stepId) || stepIndex <= currentStepIndex + 1;

        if (canNavigate) {
            goToStep(stepId);
        }
    };

    if (!CurrentStepComponent) {
        return (
            <div className="text-center py-8">
                <p className="text-gray-500">No steps configured</p>
            </div>
        );
    }

    return (
        <div className={clsx('max-w-4xl mx-auto', className)}>
            {/* Progress Indicator */}
            <ProgressIndicator
                steps={steps}
                currentStep={currentStep}
                completedSteps={completedSteps}
                onStepClick={handleStepClick}
            />

            {/* Form Content */}
            <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
                {/* Step Header */}
                <div className="mb-6">
                    <h2 className="text-2xl font-bold text-gray-900">
                        {currentStepConfig.title}
                    </h2>
                    {currentStepConfig.description && (
                        <p className="text-gray-600 mt-2">
                            {currentStepConfig.description}
                        </p>
                    )}
                </div>

                {/* Step Component */}
                <div className="mb-8">
                    <CurrentStepComponent
                        data={formData}
                        updateData={updateFormData}
                        onValidationChange={(isValid: boolean) => {
                            // Handle validation state if needed
                        }}
                    />
                </div>
            </div>

            {/* Navigation */}
            <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                    {/* Previous Button */}
                    <Button
                        variant="outline"
                        onClick={handlePrevious}
                        disabled={!canGoPrevious || loading}
                        className="flex items-center"
                    >
                        <ArrowLeftIcon className="w-4 h-4 mr-2" />
                        Previous
                    </Button>

                    {/* Save Button */}
                    {showSaveButton && onSave && (
                        <Button
                            variant="ghost"
                            onClick={handleSave}
                            disabled={loading}
                            className="flex items-center"
                        >
                            <SaveIcon className="w-4 h-4 mr-2" />
                            Save Progress
                        </Button>
                    )}
                </div>

                <div className="flex items-center space-x-3">
                    {/* Step Counter */}
                    <span className="text-sm text-gray-500">
                        Step {currentStepIndex + 1} of {steps.length}
                    </span>

                    {/* Next/Complete Button */}
                    <Button
                        variant="primary"
                        onClick={handleNext}
                        disabled={!canGoNext}
                        loading={loading}
                        className="flex items-center"
                    >
                        {isLastStep ? (
                            <>
                                Complete Assessment
                                <ArrowRightIcon className="w-4 h-4 ml-2" />
                            </>
                        ) : (
                            <>
                                Next
                                <ArrowRightIcon className="w-4 h-4 ml-2" />
                            </>
                        )}
                    </Button>
                </div>
            </div>

            {/* Auto-save indicator */}
            {autoSave && (
                <div className="mt-4 text-center">
                    <p className="text-xs text-gray-500">
                        Your progress is automatically saved
                    </p>
                </div>
            )}
        </div>
    );
};