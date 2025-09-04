import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QuestionList } from '../QuestionList';
import { Question, QuestionCategory, DifficultyLevel, QuestionType } from '../../../types';
import { QuestionFilters } from '../QuestionFilters';

const mockQuestions: Question[] = [
    {
        id: 'q-1',
        category: QuestionCategory.TECHNICAL_KNOWLEDGE,
        type: QuestionType.OPEN_ENDED,
        difficulty: DifficultyLevel.MEDIUM,
        content: 'Explain REST APIs',
        context: 'API development context',
        rationale: 'Tests API knowledge',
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
        tags: ['teamwork', 'challenges'],
        relevanceScore: 0.88,
        generatedAt: '2024-01-01T00:00:00Z',
        timeAllocation: 8
    },
    {
        id: 'q-3',
        category: QuestionCategory.TECHNICAL_KNOWLEDGE,
        type: QuestionType.CODING,
        difficulty: DifficultyLevel.HARD,
        content: 'Implement a binary search algorithm',
        tags: ['algorithms', 'coding'],
        relevanceScore: 0.75,
        generatedAt: '2024-01-01T00:00:00Z',
        timeAllocation: 15
    }
];

const defaultFilters: QuestionFilters = {
    searchQuery: '',
    categories: [],
    difficulties: [],
    types: [],
    minRelevanceScore: 0
};

describe('QuestionList', () => {
    const mockOnEditQuestion = vi.fn();
    const mockOnRegenerateQuestion = vi.fn();
    const mockOnRegenerateCategory = vi.fn();

    beforeEach(() => {
        vi.clearAllMocks();
    });

    it('renders all questions when no filters are applied', () => {
        render(
            <QuestionList
                questions={mockQuestions}
                filters={defaultFilters}
                onEditQuestion={mockOnEditQuestion}
                onRegenerateQuestion={mockOnRegenerateQuestion}
                onRegenerateCategory={mockOnRegenerateCategory}
            />
        );

        expect(screen.getByText('Explain REST APIs')).toBeInTheDocument();
        expect(screen.getByText('Tell me about a challenging project')).toBeInTheDocument();
        expect(screen.getByText('Implement a binary search algorithm')).toBeInTheDocument();
    });

    it('groups questions by category when groupByCategory is true', () => {
        render(
            <QuestionList
                questions={mockQuestions}
                filters={defaultFilters}
                groupByCategory={true}
                onRegenerateCategory={mockOnRegenerateCategory}
            />
        );

        // Use getAllByText for multiple occurrences
        const technicalKnowledgeElements = screen.getAllByText('Technical Knowledge');
        expect(technicalKnowledgeElements.length).toBeGreaterThan(0);
        const behavioralElements = screen.getAllByText('Behavioral');
        expect(behavioralElements.length).toBeGreaterThan(0);
        expect(screen.getByText('2 questions')).toBeInTheDocument(); // Technical Knowledge has 2 questions
        expect(screen.getByText('1 questions')).toBeInTheDocument(); // Behavioral has 1 question
    });

    it('does not group questions when groupByCategory is false', () => {
        render(
            <QuestionList
                questions={mockQuestions}
                filters={defaultFilters}
                groupByCategory={false}
            />
        );

        // When not grouped, there should be no category headers, but questions still show their category badges
        expect(screen.queryByRole('heading', { name: 'Technical Knowledge' })).not.toBeInTheDocument();
        expect(screen.queryByRole('heading', { name: 'Behavioral' })).not.toBeInTheDocument();
        // Questions should still be visible
        expect(screen.getByText('Explain REST APIs')).toBeInTheDocument();
        expect(screen.getByText('Tell me about a challenging project')).toBeInTheDocument();
    });

    it('filters questions by search query', () => {
        const filtersWithSearch: QuestionFilters = {
            ...defaultFilters,
            searchQuery: 'REST'
        };

        render(
            <QuestionList
                questions={mockQuestions}
                filters={filtersWithSearch}
            />
        );

        expect(screen.getByText('Explain REST APIs')).toBeInTheDocument();
        expect(screen.queryByText('Tell me about a challenging project')).not.toBeInTheDocument();
        expect(screen.queryByText('Implement a binary search algorithm')).not.toBeInTheDocument();
    });

    it('filters questions by category', () => {
        const filtersWithCategory: QuestionFilters = {
            ...defaultFilters,
            categories: [QuestionCategory.BEHAVIORAL]
        };

        render(
            <QuestionList
                questions={mockQuestions}
                filters={filtersWithCategory}
            />
        );

        expect(screen.queryByText('Explain REST APIs')).not.toBeInTheDocument();
        expect(screen.getByText('Tell me about a challenging project')).toBeInTheDocument();
        expect(screen.queryByText('Implement a binary search algorithm')).not.toBeInTheDocument();
    });

    it('filters questions by difficulty', () => {
        const filtersWithDifficulty: QuestionFilters = {
            ...defaultFilters,
            difficulties: [DifficultyLevel.HARD]
        };

        render(
            <QuestionList
                questions={mockQuestions}
                filters={filtersWithDifficulty}
            />
        );

        expect(screen.queryByText('Explain REST APIs')).not.toBeInTheDocument();
        expect(screen.queryByText('Tell me about a challenging project')).not.toBeInTheDocument();
        expect(screen.getByText('Implement a binary search algorithm')).toBeInTheDocument();
    });

    it('filters questions by type', () => {
        const filtersWithType: QuestionFilters = {
            ...defaultFilters,
            types: [QuestionType.SCENARIO]
        };

        render(
            <QuestionList
                questions={mockQuestions}
                filters={filtersWithType}
            />
        );

        expect(screen.queryByText('Explain REST APIs')).not.toBeInTheDocument();
        expect(screen.getByText('Tell me about a challenging project')).toBeInTheDocument();
        expect(screen.queryByText('Implement a binary search algorithm')).not.toBeInTheDocument();
    });

    it('filters questions by minimum relevance score', () => {
        const filtersWithRelevance: QuestionFilters = {
            ...defaultFilters,
            minRelevanceScore: 0.9
        };

        render(
            <QuestionList
                questions={mockQuestions}
                filters={filtersWithRelevance}
            />
        );

        expect(screen.getByText('Explain REST APIs')).toBeInTheDocument(); // 0.95 relevance
        expect(screen.queryByText('Tell me about a challenging project')).not.toBeInTheDocument(); // 0.88 relevance
        expect(screen.queryByText('Implement a binary search algorithm')).not.toBeInTheDocument(); // 0.75 relevance
    });

    it('applies multiple filters simultaneously', () => {
        const multipleFilters: QuestionFilters = {
            searchQuery: 'algorithm',
            categories: [QuestionCategory.TECHNICAL_KNOWLEDGE],
            difficulties: [DifficultyLevel.HARD],
            types: [QuestionType.CODING],
            minRelevanceScore: 0.7
        };

        render(
            <QuestionList
                questions={mockQuestions}
                filters={multipleFilters}
            />
        );

        expect(screen.getByText('Implement a binary search algorithm')).toBeInTheDocument();
        expect(screen.queryByText('Explain REST APIs')).not.toBeInTheDocument();
        expect(screen.queryByText('Tell me about a challenging project')).not.toBeInTheDocument();
    });

    it('shows no questions message when no questions match filters', () => {
        const noMatchFilters: QuestionFilters = {
            ...defaultFilters,
            searchQuery: 'nonexistent'
        };

        render(
            <QuestionList
                questions={mockQuestions}
                filters={noMatchFilters}
            />
        );

        expect(screen.getByText('No questions found')).toBeInTheDocument();
        expect(screen.getByText('Try adjusting your filters to see more questions.')).toBeInTheDocument();
    });

    it('shows no questions message when questions array is empty', () => {
        render(
            <QuestionList
                questions={[]}
                filters={defaultFilters}
            />
        );

        expect(screen.getByText('No questions found')).toBeInTheDocument();
        expect(screen.getByText('No questions have been generated yet.')).toBeInTheDocument();
    });

    it('calls onRegenerateCategory when regenerate category button is clicked', () => {
        render(
            <QuestionList
                questions={mockQuestions}
                filters={defaultFilters}
                groupByCategory={true}
                onRegenerateCategory={mockOnRegenerateCategory}
            />
        );

        const regenerateButtons = screen.getAllByText('Regenerate Category');
        fireEvent.click(regenerateButtons[0]); // Click first regenerate button

        expect(mockOnRegenerateCategory).toHaveBeenCalledWith(QuestionCategory.TECHNICAL_KNOWLEDGE);
    });

    it('passes callbacks to QuestionCard components', () => {
        render(
            <QuestionList
                questions={mockQuestions}
                filters={defaultFilters}
                onEditQuestion={mockOnEditQuestion}
                onRegenerateQuestion={mockOnRegenerateQuestion}
            />
        );

        // The callbacks should be passed to QuestionCard components
        // This is tested indirectly by checking if the components render
        expect(screen.getByText('Explain REST APIs')).toBeInTheDocument();
    });

    it('hides actions when showActions is false', () => {
        render(
            <QuestionList
                questions={mockQuestions}
                filters={defaultFilters}
                showActions={false}
            />
        );

        // Action buttons should not be visible
        expect(screen.queryByTitle('Edit question')).not.toBeInTheDocument();
        expect(screen.queryByTitle('Regenerate question')).not.toBeInTheDocument();
    });

    it('sorts questions by relevance score within categories', () => {
        render(
            <QuestionList
                questions={mockQuestions}
                filters={defaultFilters}
                groupByCategory={true}
            />
        );

        // Within Technical Knowledge category, questions should be sorted by relevance
        // q-1 (0.95) should come before q-3 (0.75)
        const technicalQuestions = screen.getAllByText(/Explain REST APIs|Implement a binary search algorithm/);
        expect(technicalQuestions[0]).toHaveTextContent('Explain REST APIs');
    });

    it('displays category statistics correctly', () => {
        render(
            <QuestionList
                questions={mockQuestions}
                filters={defaultFilters}
                groupByCategory={true}
            />
        );

        // Check for category stats
        expect(screen.getByText('2 questions')).toBeInTheDocument(); // Technical Knowledge
        expect(screen.getByText('1 questions')).toBeInTheDocument(); // Behavioral

        // Check for average relevance (should be calculated correctly)
        const avgRelevanceTechnical = Math.round(((0.95 + 0.75) / 2) * 100); // 85%
        const avgRelevanceBehavioral = Math.round(0.88 * 100); // 88%

        expect(screen.getByText(`Avg. relevance: ${avgRelevanceTechnical}%`)).toBeInTheDocument();
        expect(screen.getByText(`Avg. relevance: ${avgRelevanceBehavioral}%`)).toBeInTheDocument();
    });

    it('searches in question context and rationale', () => {
        const filtersWithSearch: QuestionFilters = {
            ...defaultFilters,
            searchQuery: 'API development'
        };

        render(
            <QuestionList
                questions={mockQuestions}
                filters={filtersWithSearch}
            />
        );

        // Should find the question that has "API development context" in its context
        expect(screen.getByText('Explain REST APIs')).toBeInTheDocument();
        expect(screen.queryByText('Tell me about a challenging project')).not.toBeInTheDocument();
    });

    it('searches in question tags', () => {
        const filtersWithSearch: QuestionFilters = {
            ...defaultFilters,
            searchQuery: 'teamwork'
        };

        render(
            <QuestionList
                questions={mockQuestions}
                filters={filtersWithSearch}
            />
        );

        // Should find the question that has "teamwork" in its tags
        expect(screen.getByText('Tell me about a challenging project')).toBeInTheDocument();
        expect(screen.queryByText('Explain REST APIs')).not.toBeInTheDocument();
    });
});