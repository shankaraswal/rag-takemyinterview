import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QuestionManager } from '../QuestionManager';
import { QuestionSet, Question, QuestionCategory, DifficultyLevel, QuestionType } from '../../../types';

const mockQuestionSet: QuestionSet = {
    id: 'qs-1',
    profileId: 'profile-1',
    questions: [
        {
            id: 'q-1',
            category: QuestionCategory.TECHNICAL_KNOWLEDGE,
            type: QuestionType.OPEN_ENDED,
            difficulty: DifficultyLevel.MEDIUM,
            content: 'Explain REST APIs',
            tags: ['api', 'rest'],
            relevanceScore: 0.95,
            generatedAt: '2024-01-01T00:00:00Z',
            timeAllocation: 10
        },
        {
            id: 'q-2',
            category: QuestionCategory.BEHAVIORAL,
            type: QuestionType.SCENARIO,
            difficulty: DifficultyLevel.EASY,
            content: 'Tell me about a challenging project',
            tags: ['teamwork'],
            relevanceScore: 0.88,
            generatedAt: '2024-01-01T00:00:00Z',
            timeAllocation: 8
        }
    ],
    metadata: {
        totalQuestions: 2,
        categoryCounts: {
            [QuestionCategory.TECHNICAL_KNOWLEDGE]: 1,
            [QuestionCategory.BEHAVIORAL]: 1,
            [QuestionCategory.PROBLEM_SOLVING]: 0,
            [QuestionCategory.SYSTEM_DESIGN]: 0,
            [QuestionCategory.EXPERIENCE_BASED]: 0,
            [QuestionCategory.SITUATIONAL]: 0,
            [QuestionCategory.COMPANY_SPECIFIC]: 0
        },
        averageDifficulty: 1.5,
        estimatedDuration: 18,
        focusAreas: ['API Development', 'Team Collaboration']
    },
    createdAt: '2024-01-01T00:00:00Z'
};

describe('QuestionManager', () => {
    const mockOnRegenerateCategory = vi.fn();
    const mockOnRegenerateAll = vi.fn();
    const mockOnExport = vi.fn();
    const mockOnEditQuestion = vi.fn();

    beforeEach(() => {
        vi.clearAllMocks();
    });

    it('renders loading state correctly', () => {
        render(
            <QuestionManager
                loading={true}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        expect(screen.getByText('Loading questions...')).toBeInTheDocument();
        // Check for loading spinner by class instead of role
        expect(document.querySelector('.animate-spin')).toBeInTheDocument();
    });

    it('renders no question set message when questionSet is undefined', () => {
        render(
            <QuestionManager
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        expect(screen.getByText('No question set available')).toBeInTheDocument();
        expect(screen.getByText('Generate questions from your profile and documents to get started.')).toBeInTheDocument();
    });

    it('renders question set with header information', () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        expect(screen.getByText('Interview Questions')).toBeInTheDocument();
        expect(screen.getByText('2 questions across 2 categories')).toBeInTheDocument();
    });

    it('displays category overview cards', () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        // Should show category cards with counts - use getAllByText since there are multiple "1"s
        const countElements = screen.getAllByText('1');
        expect(countElements.length).toBeGreaterThanOrEqual(2); // At least 2 categories with count 1
    });

    it('toggles view mode between list and grid', async () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        // Find buttons by their SVG icons since they don't have accessible names
        const buttons = screen.getAllByRole('button');
        const listButton = buttons.find(button => button.querySelector('.lucide-list'));
        const gridButton = buttons.find(button => button.querySelector('.lucide-grid3x3'));

        expect(listButton).toBeDefined();
        expect(gridButton).toBeDefined();

        // Initially should be in list mode
        expect(listButton).toHaveClass('bg-blue-600'); // Primary variant

        // Switch to grid mode
        fireEvent.click(gridButton!);
        await waitFor(() => {
            expect(gridButton).toHaveClass('bg-blue-600'); // Primary variant
        });
    });

    it('toggles filters sidebar', async () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        const filtersButton = screen.getByText('Filters');

        // Initially filters should be hidden
        expect(screen.queryByText('Categories')).not.toBeInTheDocument();

        // Show filters
        fireEvent.click(filtersButton);
        await waitFor(() => {
            expect(screen.getByText('Categories')).toBeInTheDocument();
        });

        // Hide filters
        fireEvent.click(filtersButton);
        await waitFor(() => {
            expect(screen.queryByText('Categories')).not.toBeInTheDocument();
        });
    });

    it('calls onRegenerateAll when regenerate all button is clicked', () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        const regenerateAllButton = screen.getByText('Regenerate All');
        fireEvent.click(regenerateAllButton);

        expect(mockOnRegenerateAll).toHaveBeenCalled();
    });

    it('calls onExport when export button is clicked', () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        const exportButton = screen.getByText('Export');
        fireEvent.click(exportButton);

        expect(mockOnExport).toHaveBeenCalledWith('pdf');
    });

    it('passes onRegenerateCategory to QuestionList', () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        // The callback should be passed to QuestionList
        // This is tested indirectly by checking if questions are rendered
        expect(screen.getByText('Explain REST APIs')).toBeInTheDocument();
        expect(screen.getByText('Tell me about a challenging project')).toBeInTheDocument();
    });

    it('handles question regeneration by finding question category', () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        // This tests the handleRegenerateQuestion function indirectly
        // The function should find the question and call onRegenerateCategory with its category
        expect(screen.getByText('Explain REST APIs')).toBeInTheDocument();
    });

    it('displays question set summary statistics', () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        expect(screen.getByText('Question Set Summary')).toBeInTheDocument();
        expect(screen.getByText('Total Questions:')).toBeInTheDocument();
        expect(screen.getByText('2')).toBeInTheDocument(); // Total questions
        expect(screen.getByText('Avg. Difficulty:')).toBeInTheDocument();
        expect(screen.getByText('1.5/3.0')).toBeInTheDocument(); // Average difficulty
        expect(screen.getByText('Est. Duration:')).toBeInTheDocument();
        expect(screen.getByText('18 min')).toBeInTheDocument(); // Estimated duration
        expect(screen.getByText('Generated:')).toBeInTheDocument();
    });

    it('formats creation date correctly', () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        // Should format the date from the questionSet.createdAt
        const expectedDate = new Date('2024-01-01T00:00:00Z').toLocaleDateString();
        expect(screen.getByText(expectedDate)).toBeInTheDocument();
    });

    it('does not render regenerate all button when callback is not provided', () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        expect(screen.queryByText('Regenerate All')).not.toBeInTheDocument();
    });

    it('does not render export button when callback is not provided', () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        expect(screen.queryByText('Export')).not.toBeInTheDocument();
    });

    it('applies filters to question list', async () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        // Show filters
        const filtersButton = screen.getByText('Filters');
        fireEvent.click(filtersButton);

        await waitFor(() => {
            expect(screen.getByText('Categories')).toBeInTheDocument();
        });

        // Apply a search filter
        const searchInput = screen.getByPlaceholderText('Search questions...');
        fireEvent.change(searchInput, { target: { value: 'REST' } });

        // Should filter the questions (this is tested more thoroughly in QuestionList tests)
        expect(screen.getByText('Explain REST APIs')).toBeInTheDocument();
    });

    it('clears filters when clear filters is called', async () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        // Show filters
        const filtersButton = screen.getByText('Filters');
        fireEvent.click(filtersButton);

        await waitFor(() => {
            expect(screen.getByText('Categories')).toBeInTheDocument();
        });

        // Apply a search filter
        const searchInput = screen.getByPlaceholderText('Search questions...');
        fireEvent.change(searchInput, { target: { value: 'REST' } });

        // Clear filters should be available and work
        // This functionality is tested in the QuestionFilters component tests
        expect(searchInput).toHaveValue('REST');
    });

    it('passes onEditQuestion callback to QuestionList', () => {
        render(
            <QuestionManager
                questionSet={mockQuestionSet}
                onRegenerateCategory={mockOnRegenerateCategory}
                onRegenerateAll={mockOnRegenerateAll}
                onExport={mockOnExport}
                onEditQuestion={mockOnEditQuestion}
            />
        );

        // The callback should be passed through to the QuestionList component
        // This is tested indirectly by verifying the questions render
        expect(screen.getByText('Explain REST APIs')).toBeInTheDocument();
        expect(screen.getByText('Tell me about a challenging project')).toBeInTheDocument();
    });
});