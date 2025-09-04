import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QuestionFiltersComponent, QuestionFilters } from '../QuestionFilters';
import { QuestionCategory, DifficultyLevel, QuestionType } from '../../../types';

const defaultFilters: QuestionFilters = {
    searchQuery: '',
    categories: [],
    difficulties: [],
    types: [],
    minRelevanceScore: 0
};

describe('QuestionFiltersComponent', () => {
    const mockOnFiltersChange = vi.fn();
    const mockOnClearFilters = vi.fn();

    beforeEach(() => {
        vi.clearAllMocks();
    });

    it('renders all filter sections', () => {
        render(
            <QuestionFiltersComponent
                filters={defaultFilters}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        expect(screen.getByText('Filters')).toBeInTheDocument();
        expect(screen.getByPlaceholderText('Search questions...')).toBeInTheDocument();
        expect(screen.getByText('Categories')).toBeInTheDocument();
        expect(screen.getByText('Difficulty')).toBeInTheDocument();
        expect(screen.getByText('Question Type')).toBeInTheDocument();
        expect(screen.getByText('Minimum Relevance')).toBeInTheDocument();
    });

    it('shows clear all button when filters are active', () => {
        const filtersWithData: QuestionFilters = {
            ...defaultFilters,
            searchQuery: 'test'
        };

        render(
            <QuestionFiltersComponent
                filters={filtersWithData}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        expect(screen.getByText('Clear All')).toBeInTheDocument();
    });

    it('hides clear all button when no filters are active', () => {
        render(
            <QuestionFiltersComponent
                filters={defaultFilters}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        expect(screen.queryByText('Clear All')).not.toBeInTheDocument();
    });

    it('calls onFiltersChange when search query changes', () => {
        render(
            <QuestionFiltersComponent
                filters={defaultFilters}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        const searchInput = screen.getByPlaceholderText('Search questions...');
        fireEvent.change(searchInput, { target: { value: 'test query' } });

        expect(mockOnFiltersChange).toHaveBeenCalledWith({
            ...defaultFilters,
            searchQuery: 'test query'
        });
    });

    it('renders all category options', () => {
        render(
            <QuestionFiltersComponent
                filters={defaultFilters}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        expect(screen.getByText('Technical Knowledge')).toBeInTheDocument();
        expect(screen.getByText('Problem Solving')).toBeInTheDocument();
        expect(screen.getByText('System Design')).toBeInTheDocument();
        expect(screen.getByText('Behavioral')).toBeInTheDocument();
        expect(screen.getByText('Experience Based')).toBeInTheDocument();
        expect(screen.getByText('Situational')).toBeInTheDocument();
        expect(screen.getByText('Company Specific')).toBeInTheDocument();
    });

    it('renders all difficulty options', () => {
        render(
            <QuestionFiltersComponent
                filters={defaultFilters}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        expect(screen.getByText('Easy')).toBeInTheDocument();
        expect(screen.getByText('Medium')).toBeInTheDocument();
        expect(screen.getByText('Hard')).toBeInTheDocument();
    });

    it('renders all question type options', () => {
        render(
            <QuestionFiltersComponent
                filters={defaultFilters}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        expect(screen.getByText('Multiple Choice')).toBeInTheDocument();
        expect(screen.getByText('Open Ended')).toBeInTheDocument();
        expect(screen.getByText('Coding')).toBeInTheDocument();
        expect(screen.getByText('Scenario')).toBeInTheDocument();
        expect(screen.getByText('Technical Deep Dive')).toBeInTheDocument();
    });

    it('calls onFiltersChange when category is selected', () => {
        render(
            <QuestionFiltersComponent
                filters={defaultFilters}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        const technicalCheckbox = screen.getByRole('checkbox', { name: /technical knowledge/i });
        fireEvent.click(technicalCheckbox);

        expect(mockOnFiltersChange).toHaveBeenCalledWith({
            ...defaultFilters,
            categories: [QuestionCategory.TECHNICAL_KNOWLEDGE]
        });
    });

    it('calls onFiltersChange when difficulty is selected', () => {
        render(
            <QuestionFiltersComponent
                filters={defaultFilters}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        const mediumCheckbox = screen.getByRole('checkbox', { name: /medium/i });
        fireEvent.click(mediumCheckbox);

        expect(mockOnFiltersChange).toHaveBeenCalledWith({
            ...defaultFilters,
            difficulties: [DifficultyLevel.MEDIUM]
        });
    });

    it('calls onFiltersChange when question type is selected', () => {
        render(
            <QuestionFiltersComponent
                filters={defaultFilters}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        const openEndedCheckbox = screen.getByRole('checkbox', { name: /open ended/i });
        fireEvent.click(openEndedCheckbox);

        expect(mockOnFiltersChange).toHaveBeenCalledWith({
            ...defaultFilters,
            types: [QuestionType.OPEN_ENDED]
        });
    });

    it('calls onFiltersChange when relevance filter changes', () => {
        render(
            <QuestionFiltersComponent
                filters={defaultFilters}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        const relevanceSelect = screen.getByDisplayValue('Any Relevance');
        fireEvent.change(relevanceSelect, { target: { value: '0.7' } });

        expect(mockOnFiltersChange).toHaveBeenCalledWith({
            ...defaultFilters,
            minRelevanceScore: 0.7
        });
    });

    it('removes category when already selected category is clicked', () => {
        const filtersWithCategory: QuestionFilters = {
            ...defaultFilters,
            categories: [QuestionCategory.TECHNICAL_KNOWLEDGE]
        };

        render(
            <QuestionFiltersComponent
                filters={filtersWithCategory}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        const technicalCheckbox = screen.getByRole('checkbox', { name: /technical knowledge/i });
        expect(technicalCheckbox).toBeChecked();

        fireEvent.click(technicalCheckbox);

        expect(mockOnFiltersChange).toHaveBeenCalledWith({
            ...defaultFilters,
            categories: []
        });
    });

    it('adds multiple categories when selected', () => {
        const filtersWithCategory: QuestionFilters = {
            ...defaultFilters,
            categories: [QuestionCategory.TECHNICAL_KNOWLEDGE]
        };

        render(
            <QuestionFiltersComponent
                filters={filtersWithCategory}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        const behavioralCheckbox = screen.getByRole('checkbox', { name: /behavioral/i });
        fireEvent.click(behavioralCheckbox);

        expect(mockOnFiltersChange).toHaveBeenCalledWith({
            ...defaultFilters,
            categories: [QuestionCategory.TECHNICAL_KNOWLEDGE, QuestionCategory.BEHAVIORAL]
        });
    });

    it('calls onClearFilters when clear all button is clicked', () => {
        const filtersWithData: QuestionFilters = {
            searchQuery: 'test',
            categories: [QuestionCategory.TECHNICAL_KNOWLEDGE],
            difficulties: [DifficultyLevel.MEDIUM],
            types: [QuestionType.OPEN_ENDED],
            minRelevanceScore: 0.5
        };

        render(
            <QuestionFiltersComponent
                filters={filtersWithData}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        const clearButton = screen.getByText('Clear All');
        fireEvent.click(clearButton);

        expect(mockOnClearFilters).toHaveBeenCalled();
    });

    it('shows selected filters as checked', () => {
        const filtersWithSelections: QuestionFilters = {
            searchQuery: 'test query',
            categories: [QuestionCategory.TECHNICAL_KNOWLEDGE, QuestionCategory.BEHAVIORAL],
            difficulties: [DifficultyLevel.MEDIUM],
            types: [QuestionType.OPEN_ENDED],
            minRelevanceScore: 0.7
        };

        render(
            <QuestionFiltersComponent
                filters={filtersWithSelections}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        // Check search query
        const searchInput = screen.getByDisplayValue('test query');
        expect(searchInput).toBeInTheDocument();

        // Check selected categories
        const technicalCheckbox = screen.getByRole('checkbox', { name: /technical knowledge/i });
        const behavioralCheckbox = screen.getByRole('checkbox', { name: /behavioral/i });
        expect(technicalCheckbox).toBeChecked();
        expect(behavioralCheckbox).toBeChecked();

        // Check selected difficulty
        const mediumCheckbox = screen.getByRole('checkbox', { name: /medium/i });
        expect(mediumCheckbox).toBeChecked();

        // Check selected type
        const openEndedCheckbox = screen.getByRole('checkbox', { name: /open ended/i });
        expect(openEndedCheckbox).toBeChecked();

        // Check relevance selection
        const relevanceSelect = screen.getByDisplayValue('70%+ Relevance');
        expect(relevanceSelect).toBeInTheDocument();
    });

    it('handles empty relevance value correctly', () => {
        render(
            <QuestionFiltersComponent
                filters={defaultFilters}
                onFiltersChange={mockOnFiltersChange}
                onClearFilters={mockOnClearFilters}
            />
        );

        const relevanceSelect = screen.getByDisplayValue('Any Relevance');
        fireEvent.change(relevanceSelect, { target: { value: '' } });

        expect(mockOnFiltersChange).toHaveBeenCalledWith({
            ...defaultFilters,
            minRelevanceScore: 0
        });
    });
});