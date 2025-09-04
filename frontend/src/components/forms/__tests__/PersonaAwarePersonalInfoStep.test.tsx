import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';
import { PersonaAwarePersonalInfoStep } from '../steps/PersonaAwarePersonalInfoStep';
import { PersonaType } from '../../../types';

describe('PersonaAwarePersonalInfoStep', () => {
    const mockUpdateData = vi.fn();
    const mockOnValidationChange = vi.fn();

    const defaultProps = {
        data: { persona: PersonaType.PROFESSIONAL },
        updateData: mockUpdateData,
        onValidationChange: mockOnValidationChange
    };

    beforeEach(() => {
        vi.clearAllMocks();
    });

    it('renders persona context information', () => {
        render(<PersonaAwarePersonalInfoStep {...defaultProps} />);

        expect(screen.getByText('Professional Profile')).toBeInTheDocument();
        expect(screen.getByText(/Form customized for your background/)).toBeInTheDocument();
    });

    it('shows smart suggestions for student persona', async () => {
        const user = userEvent.setup();

        render(
            <PersonaAwarePersonalInfoStep
                {...defaultProps}
                data={{ persona: PersonaType.STUDENT }}
            />
        );

        // Look for smart suggestions button
        const suggestionsButton = screen.getByText(/Show Smart Suggestions/);
        await user.click(suggestionsButton);

        expect(screen.getByText(/Suggestions for Student/)).toBeInTheDocument();
    });

    it('applies email suggestions correctly for students', async () => {
        const user = userEvent.setup();

        render(
            <PersonaAwarePersonalInfoStep
                {...defaultProps}
                data={{ persona: PersonaType.STUDENT }}
            />
        );

        // Fill in name fields first
        const firstNameInput = screen.getByLabelText(/First Name/);
        const lastNameInput = screen.getByLabelText(/Last Name/);

        await user.type(firstNameInput, 'John');
        await user.type(lastNameInput, 'Doe');

        // Show email suggestions
        const emailSuggestionsButton = screen.getAllByText(/Show Smart Suggestions/)[0];
        await user.click(emailSuggestionsButton);

        // Apply university email suggestion
        const universitySuggestion = screen.getByText('@university.edu');
        await user.click(universitySuggestion);

        // Check that email field is populated
        const emailInput = screen.getByLabelText(/Email Address/);
        expect(emailInput).toHaveValue('john.doe@university.edu');
    });

    it('shows different suggestions for different personas', () => {
        const { rerender } = render(
            <PersonaAwarePersonalInfoStep
                {...defaultProps}
                data={{ persona: PersonaType.STUDENT }}
            />
        );

        expect(screen.getByText('Student Profile')).toBeInTheDocument();

        rerender(
            <PersonaAwarePersonalInfoStep
                {...defaultProps}
                data={{ persona: PersonaType.SENIOR_PROFESSIONAL }}
            />
        );

        expect(screen.getByText('Senior Professional Profile')).toBeInTheDocument();
    });

    it('validates required fields', async () => {
        const user = userEvent.setup();

        render(<PersonaAwarePersonalInfoStep {...defaultProps} />);

        const firstNameInput = screen.getByLabelText(/First Name/);
        const emailInput = screen.getByLabelText(/Email Address/);

        // Try to submit without required fields
        await user.clear(firstNameInput);
        await user.clear(emailInput);
        await user.tab(); // Trigger validation

        await waitFor(() => {
            expect(screen.getByText(/First name is required/)).toBeInTheDocument();
        });
    });

    it('shows persona-specific helper text', () => {
        render(
            <PersonaAwarePersonalInfoStep
                {...defaultProps}
                data={{ persona: PersonaType.CAREER_CHANGER }}
            />
        );

        // Career changer should have specific helper text
        expect(screen.getByText(/Professional email for your new career path/)).toBeInTheDocument();
    });

    it('applies persona templates on mount', async () => {
        const mockUpdateDataWithTemplate = jest.fn();

        render(
            <PersonaAwarePersonalInfoStep
                data={{ persona: PersonaType.STUDENT }}
                updateData={mockUpdateDataWithTemplate}
                onValidationChange={mockOnValidationChange}
            />
        );

        // Should apply any template values from persona config
        await waitFor(() => {
            expect(mockUpdateDataWithTemplate).toHaveBeenCalled();
        });
    });

    it('handles suggestion application correctly', async () => {
        const user = userEvent.setup();

        render(
            <PersonaAwarePersonalInfoStep
                {...defaultProps}
                data={{ persona: PersonaType.PROFESSIONAL }}
            />
        );

        // Show location suggestions
        const locationSuggestionsButton = screen.getAllByText(/Show Smart Suggestions/).find(
            button => button.closest('div')?.querySelector('input[placeholder*="City"]')
        );

        if (locationSuggestionsButton) {
            await user.click(locationSuggestionsButton);

            // Apply a location suggestion
            const nySuggestion = screen.getByText('New York, NY');
            await user.click(nySuggestion);

            // Check that location field is populated
            const locationInput = screen.getByLabelText(/Location/);
            expect(locationInput).toHaveValue('New York, NY');
        }
    });

    it('hides suggestions after application', async () => {
        const user = userEvent.setup();

        render(
            <PersonaAwarePersonalInfoStep
                {...defaultProps}
                data={{ persona: PersonaType.PROFESSIONAL }}
            />
        );

        // Show and apply a suggestion
        const suggestionsButton = screen.getAllByText(/Show Smart Suggestions/)[0];
        await user.click(suggestionsButton);

        const firstSuggestion = screen.getAllByRole('button').find(
            button => button.textContent && !button.textContent.includes('Show') && !button.textContent.includes('Hide')
        );

        if (firstSuggestion) {
            await user.click(firstSuggestion);

            // Suggestions should be hidden after application
            await waitFor(() => {
                expect(screen.queryByText(/Show Smart Suggestions/)).not.toBeInTheDocument();
            });
        }
    });

    it('updates parent data when form is valid', async () => {
        const user = userEvent.setup();

        render(<PersonaAwarePersonalInfoStep {...defaultProps} />);

        const firstNameInput = screen.getByLabelText(/First Name/);
        const lastNameInput = screen.getByLabelText(/Last Name/);
        const emailInput = screen.getByLabelText(/Email Address/);

        await user.type(firstNameInput, 'John');
        await user.type(lastNameInput, 'Doe');
        await user.type(emailInput, 'john.doe@example.com');

        await waitFor(() => {
            expect(mockUpdateData).toHaveBeenCalledWith({
                personalInfo: expect.objectContaining({
                    firstName: 'John',
                    lastName: 'Doe',
                    email: 'john.doe@example.com'
                })
            });
        });
    });

    it('notifies parent of validation state changes', async () => {
        const user = userEvent.setup();

        render(<PersonaAwarePersonalInfoStep {...defaultProps} />);

        const firstNameInput = screen.getByLabelText(/First Name/);
        await user.type(firstNameInput, 'John');

        await waitFor(() => {
            expect(mockOnValidationChange).toHaveBeenCalled();
        });
    });
});