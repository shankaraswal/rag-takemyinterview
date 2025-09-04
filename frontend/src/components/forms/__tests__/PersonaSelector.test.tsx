import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { vi } from 'vitest';
import { PersonaSelector, personaConfigs } from '../PersonaSelector';
import { PersonaType } from '../../../types';

describe('PersonaSelector', () => {
    const mockOnPersonaSelect = vi.fn();
    const mockOnContinue = vi.fn();

    beforeEach(() => {
        vi.clearAllMocks();
    });

    it('renders all persona options', () => {
        render(
            <PersonaSelector
                onPersonaSelect={mockOnPersonaSelect}
                onContinue={mockOnContinue}
            />
        );

        // Check that all persona types are rendered
        Object.values(PersonaType).forEach(persona => {
            const config = personaConfigs[persona];
            expect(screen.getByText(config.title)).toBeInTheDocument();
            expect(screen.getByText(config.description)).toBeInTheDocument();
        });
    });

    it('displays header and instructions', () => {
        render(
            <PersonaSelector
                onPersonaSelect={mockOnPersonaSelect}
                onContinue={mockOnContinue}
            />
        );

        expect(screen.getByText('Choose Your Profile Type')).toBeInTheDocument();
        expect(screen.getByText(/Select the option that best describes/)).toBeInTheDocument();
    });

    it('handles persona selection', async () => {
        render(
            <PersonaSelector
                onPersonaSelect={mockOnPersonaSelect}
                onContinue={mockOnContinue}
            />
        );

        const studentCard = screen.getByText('Student').closest('div');
        fireEvent.click(studentCard!);

        await waitFor(() => {
            expect(mockOnPersonaSelect).toHaveBeenCalledWith(PersonaType.STUDENT);
        });
    });

    it('shows selected persona details', () => {
        render(
            <PersonaSelector
                selectedPersona={PersonaType.PROFESSIONAL}
                onPersonaSelect={mockOnPersonaSelect}
                onContinue={mockOnContinue}
            />
        );

        expect(screen.getByText('Professional Profile Selected')).toBeInTheDocument();
        expect(screen.getByText('Suggested Form Fields:')).toBeInTheDocument();
        expect(screen.getByText('Interview Focus Areas:')).toBeInTheDocument();
    });

    it('enables continue button when persona is selected', () => {
        render(
            <PersonaSelector
                selectedPersona={PersonaType.STUDENT}
                onPersonaSelect={mockOnPersonaSelect}
                onContinue={mockOnContinue}
            />
        );

        const continueButton = screen.getByText(/Continue with Student Profile/);
        expect(continueButton).not.toBeDisabled();

        fireEvent.click(continueButton);
        expect(mockOnContinue).toHaveBeenCalled();
    });

    it('disables continue button when no persona is selected', () => {
        render(
            <PersonaSelector
                onPersonaSelect={mockOnPersonaSelect}
                onContinue={mockOnContinue}
            />
        );

        const continueButton = screen.getByText(/Continue with Selected Profile/);
        expect(continueButton).toBeDisabled();
    });

    it('highlights selected persona card', () => {
        render(
            <PersonaSelector
                selectedPersona={PersonaType.CAREER_CHANGER}
                onPersonaSelect={mockOnPersonaSelect}
                onContinue={mockOnContinue}
            />
        );

        const careerChangerCard = screen.getByText('Career Changer').closest('div');
        expect(careerChangerCard).toHaveClass('border-blue-500', 'bg-blue-50');
    });

    it('shows focus areas preview for each persona', () => {
        render(
            <PersonaSelector
                onPersonaSelect={mockOnPersonaSelect}
                onContinue={mockOnContinue}
            />
        );

        // Check that focus areas are shown for at least one persona
        const config = personaConfigs[PersonaType.STUDENT];
        if (config.validationRules.focusAreas) {
            const firstFocusArea = config.validationRules.focusAreas[0];
            expect(screen.getByText(firstFocusArea)).toBeInTheDocument();
        }
    });

    it('handles hover states correctly', async () => {
        render(
            <PersonaSelector
                onPersonaSelect={mockOnPersonaSelect}
                onContinue={mockOnContinue}
            />
        );

        const professionalCard = screen.getByText('Professional').closest('div');

        fireEvent.mouseEnter(professionalCard!);
        await waitFor(() => {
            expect(professionalCard).toHaveClass('border-blue-300');
        });

        fireEvent.mouseLeave(professionalCard!);
        await waitFor(() => {
            expect(professionalCard).not.toHaveClass('border-blue-300');
        });
    });

    it('displays correct persona configurations', () => {
        // Test that persona configs are properly structured
        Object.values(PersonaType).forEach(persona => {
            const config = personaConfigs[persona];

            expect(config.type).toBe(persona);
            expect(config.title).toBeTruthy();
            expect(config.description).toBeTruthy();
            expect(config.suggestedFields).toBeInstanceOf(Array);
            expect(config.requiredFields).toBeInstanceOf(Array);
            expect(config.templates).toBeTruthy();
            expect(config.validationRules).toBeTruthy();
        });
    });

    it('shows appropriate validation rules for each persona', () => {
        Object.values(PersonaType).forEach(persona => {
            const config = personaConfigs[persona];
            const rules = config.validationRules;

            // Check that validation rules make sense for the persona
            switch (persona) {
                case PersonaType.STUDENT:
                    expect(rules.maxExperience).toBeLessThanOrEqual(2);
                    break;
                case PersonaType.SENIOR_PROFESSIONAL:
                    expect(rules.minExperience).toBeGreaterThanOrEqual(8);
                    break;
                case PersonaType.CAREER_CHANGER:
                    expect(rules.minExperience).toBeGreaterThanOrEqual(1);
                    break;
            }
        });
    });
});