import { renderHook, act } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { useMultiStepForm, FormStep } from '../useMultiStepForm';

// Mock React components for testing
const MockComponent1 = () => null;
const MockComponent2 = () => null;
const MockComponent3 = () => null;

const mockSteps: FormStep[] = [
    {
        id: 'step1',
        title: 'Step 1',
        component: MockComponent1,
        validation: async (data) => !!data.field1
    },
    {
        id: 'step2',
        title: 'Step 2',
        component: MockComponent2,
        validation: async (data) => !!data.field2
    },
    {
        id: 'step3',
        title: 'Step 3',
        component: MockComponent3
    }
];

describe('useMultiStepForm', () => {
    const mockOnComplete = vi.fn();
    const mockOnStepChange = vi.fn();

    beforeEach(() => {
        vi.clearAllMocks();
        localStorage.clear();
    });

    it('initializes with first step', () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                onComplete: mockOnComplete
            })
        );

        expect(result.current.currentStep).toBe('step1');
        expect(result.current.currentStepIndex).toBe(0);
        expect(result.current.isFirstStep).toBe(true);
        expect(result.current.isLastStep).toBe(false);
    });

    it('initializes with custom initial step', () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                initialStep: 'step2',
                onComplete: mockOnComplete
            })
        );

        expect(result.current.currentStep).toBe('step2');
        expect(result.current.currentStepIndex).toBe(1);
    });

    it('updates form data correctly', () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                onComplete: mockOnComplete
            })
        );

        act(() => {
            result.current.updateFormData({ field1: 'value1' });
        });

        expect(result.current.formData).toEqual({ field1: 'value1' });

        act(() => {
            result.current.updateFormData({ field2: 'value2' });
        });

        expect(result.current.formData).toEqual({ field1: 'value1', field2: 'value2' });
    });

    it('navigates to next step when validation passes', async () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                onComplete: mockOnComplete,
                onStepChange: mockOnStepChange
            })
        );

        // Set data that will pass validation
        act(() => {
            result.current.updateFormData({ field1: 'value1' });
        });

        await act(async () => {
            await result.current.goToNext();
        });

        expect(result.current.currentStep).toBe('step2');
        expect(result.current.currentStepIndex).toBe(1);
        expect(result.current.completedSteps).toContain('step1');
        expect(mockOnStepChange).toHaveBeenCalledWith('step2', 'next');
    });

    it('does not navigate when validation fails', async () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                onComplete: mockOnComplete
            })
        );

        // Don't set data (validation will fail)
        await act(async () => {
            await result.current.goToNext();
        });

        expect(result.current.currentStep).toBe('step1');
        expect(result.current.currentStepIndex).toBe(0);
        expect(result.current.completedSteps).not.toContain('step1');
    });

    it('navigates to previous step', () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                initialStep: 'step2',
                onComplete: mockOnComplete,
                onStepChange: mockOnStepChange
            })
        );

        act(() => {
            result.current.goToPrevious();
        });

        expect(result.current.currentStep).toBe('step1');
        expect(result.current.currentStepIndex).toBe(0);
        expect(mockOnStepChange).toHaveBeenCalledWith('step1', 'previous');
    });

    it('jumps to specific step', () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                onComplete: mockOnComplete,
                onStepChange: mockOnStepChange
            })
        );

        act(() => {
            result.current.goToStep('step3');
        });

        expect(result.current.currentStep).toBe('step3');
        expect(result.current.currentStepIndex).toBe(2);
        expect(mockOnStepChange).toHaveBeenCalledWith('step3', 'jump');
    });

    it('marks steps as complete/incomplete', () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                onComplete: mockOnComplete
            })
        );

        act(() => {
            result.current.markStepComplete('step1');
        });

        expect(result.current.isStepComplete('step1')).toBe(true);
        expect(result.current.completedSteps).toContain('step1');

        act(() => {
            result.current.markStepIncomplete('step1');
        });

        expect(result.current.isStepComplete('step1')).toBe(false);
        expect(result.current.completedSteps).not.toContain('step1');
    });

    it('calls onComplete when on last step with valid data', async () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                initialStep: 'step3',
                onComplete: mockOnComplete
            })
        );

        const testData = { field1: 'value1', field2: 'value2' };

        act(() => {
            result.current.updateFormData(testData);
        });

        await act(async () => {
            await result.current.goToNext();
        });

        expect(mockOnComplete).toHaveBeenCalledWith(testData);
    });

    it('validates current step correctly', async () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                onComplete: mockOnComplete
            })
        );

        // Without required data
        let isValid = await act(async () => {
            return await result.current.validateCurrentStep();
        });
        expect(isValid).toBe(false);

        // With required data
        act(() => {
            result.current.updateFormData({ field1: 'value1' });
        });

        isValid = await act(async () => {
            return await result.current.validateCurrentStep();
        });
        expect(isValid).toBe(true);
    });

    it('resets form state', () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                onComplete: mockOnComplete,
                autoSave: true,
                storageKey: 'test-form'
            })
        );

        // Set some state
        act(() => {
            result.current.updateFormData({ field1: 'value1' });
            result.current.markStepComplete('step1');
            result.current.goToStep('step2');
        });

        // Reset
        act(() => {
            result.current.reset();
        });

        expect(result.current.currentStep).toBe('step1');
        expect(result.current.completedSteps).toEqual([]);
        expect(result.current.formData).toEqual({});
        expect(localStorage.getItem('test-form')).toBeNull();
    });

    it('saves and loads data from localStorage', () => {
        // First render - save data
        const { result: result1, unmount } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                onComplete: mockOnComplete,
                autoSave: true,
                storageKey: 'test-form'
            })
        );

        act(() => {
            result1.current.updateFormData({ field1: 'saved value' });
            result1.current.markStepComplete('step1');
            result1.current.goToStep('step2');
        });

        unmount();

        // Second render - load data
        const { result: result2 } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                onComplete: mockOnComplete,
                autoSave: true,
                storageKey: 'test-form'
            })
        );

        expect(result2.current.formData).toEqual({ field1: 'saved value' });
        expect(result2.current.completedSteps).toContain('step1');
        expect(result2.current.currentStep).toBe('step2');
    });

    it('handles navigation state correctly', () => {
        const { result } = renderHook(() =>
            useMultiStepForm({
                steps: mockSteps,
                onComplete: mockOnComplete
            })
        );

        // First step
        expect(result.current.canGoNext).toBe(true);
        expect(result.current.canGoPrevious).toBe(false);

        // Middle step
        act(() => {
            result.current.goToStep('step2');
        });

        expect(result.current.canGoNext).toBe(true);
        expect(result.current.canGoPrevious).toBe(true);

        // Last step
        act(() => {
            result.current.goToStep('step3');
        });

        expect(result.current.canGoNext).toBe(false);
        expect(result.current.canGoPrevious).toBe(true);
    });
});