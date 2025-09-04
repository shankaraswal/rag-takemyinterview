import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QuestionCard } from '../QuestionCard';
import { Question, QuestionCategory, DifficultyLevel, QuestionType } from '../../../types';

const mockQuestion: Question = {
    id: 'q-1',
    category: QuestionCategory.TECHNICAL_KNOWLEDGE,
    type: QuestionType.OPEN_ENDED,
    difficulty: DifficultyLevel.MEDIUM,
    content: 'Explain the difference between REST and GraphQL APIs.',
    context: 'Based on your API development experience',
    rationale: 'This assesses understanding of different API architectures',
    suggestedAnswer: 'Focus on key differences: endpoints, data fetching, caching',
    timeAllocation: 10,
    tags: ['api', 'rest', 'graphql'],
    relevanceScore: 0.95,
    generatedAt: '2024-01-01T00:00:00Z'
};

describe('QuestionCard', () => {
    const mockOnEdit = vi.fn();
    const mockOnRegenerate = vi.fn();

    beforeEach(() => {
        vi.clearAllMocks();
    });

    it('renders question content correctly', () => {
        render(<QuestionCard question={mockQuestion} />);

        expect(screen.getByText(mockQuestion.content)).toBeInTheDocument();
        expect(screen.getByText('Technical Knowledge')).toBeInTheDocument();
        expect(screen.getByText('MEDIUM')).toBeInTheDocument();
        expect(screen.getByText('Relevance: 95%')).toBeInTheDocument();
        expect(screen.getByText('10 min')).toBeInTheDocument();
    });

    it('displays tags correctly', () => {
        render(<QuestionCard question={mockQuestion} />);

        expect(screen.getByText('api, rest, graphql')).toBeInTheDocument();
    });

    it('shows correct difficulty color', () => {
        render(<QuestionCard question={mockQuestion} />);

        const difficultyBadge = screen.getByText('MEDIUM');
        expect(difficultyBadge).toHaveClass('bg-yellow-100', 'text-yellow-800');
    });

    it('shows correct category color', () => {
        render(<QuestionCard question={mockQuestion} />);

        const categoryBadge = screen.getByText('Technical Knowledge');
        expect(categoryBadge).toHaveClass('bg-blue-100', 'text-blue-800');
    });

    it('expands to show additional content when clicked', async () => {
        render(<QuestionCard question={mockQuestion} />);

        // Initially, expanded content should not be visible
        expect(screen.queryByText('Context')).not.toBeInTheDocument();
        expect(screen.queryByText('Rationale')).not.toBeInTheDocument();

        // Click expand button
        const expandButton = screen.getByTitle('Expand');
        fireEvent.click(expandButton);

        // Expanded content should now be visible
        await waitFor(() => {
            expect(screen.getByText('Context')).toBeInTheDocument();
            expect(screen.getByText('Rationale')).toBeInTheDocument();
            expect(screen.getByText('Suggested Answer Approach')).toBeInTheDocument();
            expect(screen.getByText(mockQuestion.context!)).toBeInTheDocument();
            expect(screen.getByText(mockQuestion.rationale!)).toBeInTheDocument();
            expect(screen.getByText(mockQuestion.suggestedAnswer!)).toBeInTheDocument();
        });
    });

    it('enters edit mode when edit button is clicked', async () => {
        render(<QuestionCard question={mockQuestion} onEdit={mockOnEdit} />);

        const editButton = screen.getByTitle('Edit question');
        fireEvent.click(editButton);

        await waitFor(() => {
            expect(screen.getByDisplayValue(mockQuestion.content)).toBeInTheDocument();
            expect(screen.getByText('Save')).toBeInTheDocument();
            expect(screen.getByText('Cancel')).toBeInTheDocument();
        });
    });

    it('calls onEdit when save is clicked after editing', async () => {
        render(<QuestionCard question={mockQuestion} onEdit={mockOnEdit} />);

        // Enter edit mode
        const editButton = screen.getByTitle('Edit question');
        fireEvent.click(editButton);

        // Edit the content
        const textarea = screen.getByDisplayValue(mockQuestion.content);
        fireEvent.change(textarea, { target: { value: 'Updated question content' } });

        // Save changes
        const saveButton = screen.getByText('Save');
        fireEvent.click(saveButton);

        await waitFor(() => {
            expect(mockOnEdit).toHaveBeenCalledWith('q-1', {
                content: 'Updated question content'
            });
        });
    });

    it('cancels edit mode without calling onEdit', async () => {
        render(<QuestionCard question={mockQuestion} onEdit={mockOnEdit} />);

        // Enter edit mode
        const editButton = screen.getByTitle('Edit question');
        fireEvent.click(editButton);

        // Edit the content
        const textarea = screen.getByDisplayValue(mockQuestion.content);
        fireEvent.change(textarea, { target: { value: 'Updated question content' } });

        // Cancel changes
        const cancelButton = screen.getByText('Cancel');
        fireEvent.click(cancelButton);

        await waitFor(() => {
            expect(mockOnEdit).not.toHaveBeenCalled();
            expect(screen.getByText(mockQuestion.content)).toBeInTheDocument();
        });
    });

    it('calls onRegenerate when regenerate button is clicked', () => {
        render(<QuestionCard question={mockQuestion} onRegenerate={mockOnRegenerate} />);

        const regenerateButton = screen.getByTitle('Regenerate question');
        fireEvent.click(regenerateButton);

        expect(mockOnRegenerate).toHaveBeenCalledWith('q-1');
    });

    it('hides action buttons when showActions is false', () => {
        render(<QuestionCard question={mockQuestion} showActions={false} />);

        expect(screen.queryByTitle('Edit question')).not.toBeInTheDocument();
        expect(screen.queryByTitle('Regenerate question')).not.toBeInTheDocument();
        expect(screen.queryByTitle('Expand')).not.toBeInTheDocument();
    });

    it('handles question without optional fields', () => {
        const minimalQuestion: Question = {
            id: 'q-2',
            category: QuestionCategory.BEHAVIORAL,
            type: QuestionType.SCENARIO,
            difficulty: DifficultyLevel.EASY,
            content: 'Tell me about yourself.',
            tags: [],
            relevanceScore: 0.8,
            generatedAt: '2024-01-01T00:00:00Z'
        };

        render(<QuestionCard question={minimalQuestion} />);

        expect(screen.getByText('Tell me about yourself.')).toBeInTheDocument();
        expect(screen.getByText('Behavioral')).toBeInTheDocument();
        expect(screen.getByText('EASY')).toBeInTheDocument();
        expect(screen.queryByText('min')).not.toBeInTheDocument();
        expect(screen.queryByText('api, rest, graphql')).not.toBeInTheDocument();
    });

    it('truncates long tag lists', () => {
        const questionWithManyTags: Question = {
            ...mockQuestion,
            tags: ['tag1', 'tag2', 'tag3', 'tag4', 'tag5']
        };

        render(<QuestionCard question={questionWithManyTags} />);

        expect(screen.getByText('tag1, tag2, tag3')).toBeInTheDocument();
        expect(screen.getByText('+2 more')).toBeInTheDocument();
    });

    it('shows all tags when expanded', async () => {
        const questionWithManyTags: Question = {
            ...mockQuestion,
            tags: ['tag1', 'tag2', 'tag3', 'tag4', 'tag5']
        };

        render(<QuestionCard question={questionWithManyTags} />);

        // Expand the card
        const expandButton = screen.getByTitle('Expand');
        fireEvent.click(expandButton);

        await waitFor(() => {
            expect(screen.getByText('Tags')).toBeInTheDocument();
            questionWithManyTags.tags.forEach(tag => {
                expect(screen.getByText(tag)).toBeInTheDocument();
            });
        });
    });

    it('allows adding personal notes', async () => {
        render(<QuestionCard question={mockQuestion} />);

        // Expand the card
        const expandButton = screen.getByTitle('Expand');
        fireEvent.click(expandButton);

        await waitFor(() => {
            const notesTextarea = screen.getByPlaceholderText('Add your preparation notes here...');
            expect(notesTextarea).toBeInTheDocument();

            fireEvent.change(notesTextarea, { target: { value: 'My preparation notes' } });
            expect(notesTextarea).toHaveValue('My preparation notes');
        });
    });

    it('disables save button when content is unchanged', async () => {
        render(<QuestionCard question={mockQuestion} onEdit={mockOnEdit} />);

        // Enter edit mode
        const editButton = screen.getByTitle('Edit question');
        fireEvent.click(editButton);

        await waitFor(() => {
            const saveButton = screen.getByText('Save');
            expect(saveButton).toBeDisabled();
        });
    });

    it('enables save button when content is changed', async () => {
        render(<QuestionCard question={mockQuestion} onEdit={mockOnEdit} />);

        // Enter edit mode
        const editButton = screen.getByTitle('Edit question');
        fireEvent.click(editButton);

        // Edit the content
        const textarea = screen.getByDisplayValue(mockQuestion.content);
        fireEvent.change(textarea, { target: { value: 'Updated content' } });

        await waitFor(() => {
            const saveButton = screen.getByText('Save');
            expect(saveButton).not.toBeDisabled();
        });
    });
});