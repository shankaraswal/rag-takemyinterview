import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { MultiStepForm } from '../MultiStepForm';
import { FormStep } from '../../../hooks/useMultiStepForm';

// Mock components for testing
const MockStep1: React.FC<any> = ({ data, updateData }) => (
    <div>
        <h3>Step 1</h3>
        <input
            data-testid="step1-input"
            value={data.step1Value || ''}
            onChange={(e) => updateData({ step1Value: e.target.value })}
        />
    </div>
);

const MockStep2: React.FC<any> = ({ data, updateData }) => (
    <div>
        <h3>Step 2</h3>
        <input
            data-testid="step2-input"
            value={data.step2Value || ''}
            onChange={(e) => updateData({ step2Value: e.target.value })}
        />
    </div>
);

const mockSteps: FormStep[] = [
    {
        id: 'step1',
        title: 'Step 1',
        description: 'First step',
        component: MockStep1,
        validation: async (data) => !!data.step1Value
    },
    {
        id: 'step2',
        title: 'Step 2',
        description: 'Second step',
        component: MockStep2,
        validation: async (data) => !!data.step2Value
    }
];

describe('MultiStepForm', () => {
    const mockOnComplete = vi.fn();
    const mockOnSave = vi.fn();

    beforeEach(() => {
        vi.clearAllMocks();
        // Clear localStorage
        localStorage.clear();
    });

    it('renders the first step initially', () => {
        render(
            <MultiStepForm
                steps={mockSteps}
                onComplete={mockOnComplete}
            />
        );

        expect(screen.getByText('Step 1')).toBeInTheDocument();
        expect(screen.getByTestId('step1-input')).toBeInTheDocument();
    });

    it('shows progress indicator with correct steps', () => {
        render(
            <MultiStepForm
                steps={mockSteps}
                onComplete={mockOnComplete}
            />
        );

        expect(screen.getByText('Step 1')).toBeInTheDocument();
        expect(screen.getByText('Step 2')).toBeInTheDocument();
        expect(screen.getByText('Step 1 of 2')).toBeInTheDocument();
    });

    it('navigates to next step when validation passes', async () => {
        render(
            <MultiStepForm
                steps={mockSteps}
                onComplete={mockOnComplete}
            />
        );

        // Fill in step 1
        const step1Input = screen.getByTestId('step1-input');
        fireEvent.change(step1Input, { target: { value: 'test value' } });

        // Click next
        const nextButton = screen.getByText('Next');
        fireEvent.click(nextButton);

        await waitFor(() => {
            expect(screen.getByText('Step 2')).toBeInTheDocument();
            expect(screen.getByTestId('step2-input')).toBeInTheDocument();
        });
    });

    it('does not navigate when validation fails', async () => {
        render(
            <MultiStepForm
                steps={mockSteps}
                onComplete={mockOnComplete}
            />
        );

        // Don't fill in step 1 (validation should fail)
        const nextButton = screen.getByText('Next');
        fireEvent.click(nextButton);

        // Should still be on step 1
        await waitFor(() => {
            expect(screen.getByText('Step 1')).toBeInTheDocument();
            expect(screen.getByTestId('step1-input')).toBeInTheDocument();
        });
    });

    it('navigates back to previous step', async () => {
        render(
            <MultiStepForm
                steps={mockSteps}
                onComplete={mockOnComplete}
            />
        );

        // Navigate to step 2
        const step1Input = screen.getByTestId('step1-input');
        fireEvent.change(step1Input, { target: { value: 'test value' } });

        const nextButton = screen.getByText('Next');
        fireEvent.click(nextButton);

        await waitFor(() => {
            expect(screen.getByText('Step 2')).toBeInTheDocument();
        });

        // Navigate back
        const previousButton = screen.getByText('Previous');
        fireEvent.click(previousButton);

        await waitFor(() => {
            expect(screen.getByText('Step 1')).toBeInTheDocument();
            expect(screen.getByTestId('step1-input')).toBeInTheDocument();
        });
    });

    it('calls onComplete when form is completed', async () => {
        render(
            <MultiStepForm
                steps={mockSteps}
                onComplete={mockOnComplete}
            />
        );

        // Fill step 1
        const step1Input = screen.getByTestId('step1-input');
        fireEvent.change(step1Input, { target: { value: 'step1 value' } });

        // Navigate to step 2
        fireEvent.click(screen.getByText('Next'));

        await waitFor(() => {
            expect(screen.getByText('Step 2')).toBeInTheDocument();
        });

        // Fill step 2
        const step2Input = screen.getByTestId('step2-input');
        fireEvent.change(step2Input, { target: { value: 'step2 value' } });

        // Complete form
        const completeButton = screen.getByText('Complete Assessment');
        fireEvent.click(completeButton);

        await waitFor(() => {
            expect(mockOnComplete).toHaveBeenCalledWith({
                step1Value: 'step1 value',
                step2Value: 'step2 value'
            });
        });
    });

    it('calls onSave when save button is clicked', async () => {
        render(
            <MultiStepForm
                steps={mockSteps}
                onComplete={mockOnComplete}
                onSave={mockOnSave}
            />
        );

        // Fill in some data
        const step1Input = screen.getByTestId('step1-input');
        fireEvent.change(step1Input, { target: { value: 'test value' } });

        // Click save
        const saveButton = screen.getByText('Save Progress');
        fireEvent.click(saveButton);

        await waitFor(() => {
            expect(mockOnSave).toHaveBeenCalledWith({
                step1Value: 'test value'
            });
        });
    });

    it('persists data in localStorage when autoSave is enabled', async () => {
        render(
            <MultiStepForm
                steps={mockSteps}
                onComplete={mockOnComplete}
                autoSave={true}
                storageKey="test-form"
            />
        );

        // Fill in data
        const step1Input = screen.getByTestId('step1-input');
        fireEvent.change(step1Input, { target: { value: 'persisted value' } });

        await waitFor(() => {
            const savedData = localStorage.getItem('test-form');
            expect(savedData).toBeTruthy();

            if (savedData) {
                const parsed = JSON.parse(savedData);
                expect(parsed.formData.step1Value).toBe('persisted value');
            }
        });
    });

    it('loads data from localStorage on mount', () => {
        // Pre-populate localStorage
        const savedData = {
            currentStep: 'step1',
            completedSteps: [],
            formData: { step1Value: 'loaded value' },
            timestamp: Date.now()
        };
        localStorage.setItem('test-form', JSON.stringify(savedData));

        render(
            <MultiStepForm
                steps={mockSteps}
                onComplete={mockOnComplete}
                autoSave={true}
                storageKey="test-form"
            />
        );

        // Check that the value was loaded
        const step1Input = screen.getByTestId('step1-input') as HTMLInputElement;
        expect(step1Input.value).toBe('loaded value');
    });

    it('disables navigation buttons appropriately', () => {
        render(
            <MultiStepForm
                steps={mockSteps}
                onComplete={mockOnComplete}
            />
        );

        // Previous button should be disabled on first step
        const previousButton = screen.getByText('Previous');
        expect(previousButton).toBeDisabled();

        // Next button should be enabled
        const nextButton = screen.getByText('Next');
        expect(nextButton).not.toBeDisabled();
    });

    it('shows loading state correctly', () => {
        render(
            <MultiStepForm
                steps={mockSteps}
                onComplete={mockOnComplete}
                loading={true}
            />
        );

        const nextButton = screen.getByText('Next');
        const previousButton = screen.getByText('Previous');

        expect(nextButton).toBeDisabled();
        expect(previousButton).toBeDisabled();
    });
});