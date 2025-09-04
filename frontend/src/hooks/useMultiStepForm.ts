import { useState, useCallback, useEffect } from 'react';

export interface FormStep {
    id: string;
    title: string;
    description?: string;
    component: React.ComponentType<any>;
    validation?: (data: any) => boolean | Promise<boolean>;
}

export interface UseMultiStepFormOptions {
    steps: FormStep[];
    initialStep?: string;
    onStepChange?: (stepId: string, direction: 'next' | 'previous' | 'jump') => void;
    onComplete?: (data: any) => void;
    autoSave?: boolean;
    storageKey?: string;
    initialData?: any;
}

export interface UseMultiStepFormReturn {
    currentStep: string;
    currentStepIndex: number;
    completedSteps: string[];
    isFirstStep: boolean;
    isLastStep: boolean;
    canGoNext: boolean;
    canGoPrevious: boolean;
    goToNext: () => Promise<void>;
    goToPrevious: () => void;
    goToStep: (stepId: string) => void;
    markStepComplete: (stepId: string) => void;
    markStepIncomplete: (stepId: string) => void;
    isStepComplete: (stepId: string) => boolean;
    validateCurrentStep: () => Promise<boolean>;
    reset: () => void;
    formData: any;
    updateFormData: (data: Partial<any>) => void;
}

export const useMultiStepForm = ({
    steps,
    initialStep,
    onStepChange,
    onComplete,
    autoSave = true,
    storageKey = 'multiStepFormData',
    initialData = {}
}: UseMultiStepFormOptions): UseMultiStepFormReturn => {
    const [currentStep, setCurrentStep] = useState(initialStep || steps[0]?.id || '');
    const [completedSteps, setCompletedSteps] = useState<string[]>([]);
    const [formData, setFormData] = useState<any>(initialData);

    // Load saved data from localStorage
    useEffect(() => {
        if (autoSave && storageKey) {
            try {
                const savedData = localStorage.getItem(storageKey);
                if (savedData) {
                    const parsed = JSON.parse(savedData);
                    // Merge saved data with initial data, giving priority to saved data
                    setFormData({ ...initialData, ...parsed.formData });
                    setCompletedSteps(parsed.completedSteps || []);
                    if (parsed.currentStep && steps.find(s => s.id === parsed.currentStep)) {
                        setCurrentStep(parsed.currentStep);
                    }
                } else {
                    // No saved data, use initial data
                    setFormData(initialData);
                }
            } catch (error) {
                console.warn('Failed to load form data from localStorage:', error);
                setFormData(initialData);
            }
        } else {
            setFormData(initialData);
        }
    }, [autoSave, storageKey, steps, initialData]);

    // Save data to localStorage
    useEffect(() => {
        if (autoSave && storageKey) {
            try {
                const dataToSave = {
                    currentStep,
                    completedSteps,
                    formData,
                    timestamp: Date.now()
                };
                localStorage.setItem(storageKey, JSON.stringify(dataToSave));
            } catch (error) {
                console.warn('Failed to save form data to localStorage:', error);
            }
        }
    }, [currentStep, completedSteps, formData, autoSave, storageKey]);

    const currentStepIndex = steps.findIndex(step => step.id === currentStep);
    const isFirstStep = currentStepIndex === 0;
    const isLastStep = currentStepIndex === steps.length - 1;

    const validateCurrentStep = useCallback(async (): Promise<boolean> => {
        const step = steps[currentStepIndex];
        if (!step?.validation) return true;

        try {
            const isValid = await step.validation(formData);
            return isValid;
        } catch (error) {
            console.error('Step validation error:', error);
            return false;
        }
    }, [steps, currentStepIndex, formData]);

    const markStepComplete = useCallback((stepId: string) => {
        setCompletedSteps(prev => {
            if (!prev.includes(stepId)) {
                return [...prev, stepId];
            }
            return prev;
        });
    }, []);

    const markStepIncomplete = useCallback((stepId: string) => {
        setCompletedSteps(prev => prev.filter(id => id !== stepId));
    }, []);

    const isStepComplete = useCallback((stepId: string) => {
        return completedSteps.includes(stepId);
    }, [completedSteps]);

    const goToStep = useCallback((stepId: string) => {
        const stepIndex = steps.findIndex(step => step.id === stepId);
        if (stepIndex === -1) return;

        setCurrentStep(stepId);
        onStepChange?.(stepId, 'jump');
    }, [steps, onStepChange]);

    const goToNext = useCallback(async () => {
        if (isLastStep) {
            // Complete the form
            const isValid = await validateCurrentStep();
            if (isValid) {
                markStepComplete(currentStep);
                onComplete?.(formData);
            }
            return;
        }

        const isValid = await validateCurrentStep();
        if (isValid) {
            markStepComplete(currentStep);
            const nextStep = steps[currentStepIndex + 1];
            if (nextStep) {
                setCurrentStep(nextStep.id);
                onStepChange?.(nextStep.id, 'next');
            }
        }
    }, [
        isLastStep,
        validateCurrentStep,
        currentStep,
        markStepComplete,
        onComplete,
        formData,
        steps,
        currentStepIndex,
        onStepChange
    ]);

    const goToPrevious = useCallback(() => {
        if (isFirstStep) return;

        const previousStep = steps[currentStepIndex - 1];
        if (previousStep) {
            setCurrentStep(previousStep.id);
            onStepChange?.(previousStep.id, 'previous');
        }
    }, [isFirstStep, steps, currentStepIndex, onStepChange]);

    const updateFormData = useCallback((data: Partial<any>) => {
        setFormData(prev => ({ ...prev, ...data }));
    }, []);

    const reset = useCallback(() => {
        setCurrentStep(initialStep || steps[0]?.id || '');
        setCompletedSteps([]);
        setFormData({});

        if (autoSave && storageKey) {
            localStorage.removeItem(storageKey);
        }
    }, [initialStep, steps, autoSave, storageKey]);

    // Determine if navigation is allowed
    const canGoNext = !isLastStep || currentStepIndex < steps.length - 1;
    const canGoPrevious = !isFirstStep;

    return {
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
        markStepComplete,
        markStepIncomplete,
        isStepComplete,
        validateCurrentStep,
        reset,
        formData,
        updateFormData
    };
};