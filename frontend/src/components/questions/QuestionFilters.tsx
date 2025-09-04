import React from 'react';
import { Search, Filter, X } from 'lucide-react';
import { QuestionCategory, DifficultyLevel, QuestionType } from '../../types';
import { Input } from '../ui/Input';
import { Select } from '../ui/Select';
import { Button } from '../ui/Button';

export interface QuestionFilters {
    searchQuery: string;
    categories: QuestionCategory[];
    difficulties: DifficultyLevel[];
    types: QuestionType[];
    minRelevanceScore: number;
}

interface QuestionFiltersProps {
    filters: QuestionFilters;
    onFiltersChange: (filters: QuestionFilters) => void;
    onClearFilters: () => void;
    className?: string;
}

export const QuestionFiltersComponent: React.FC<QuestionFiltersProps> = ({
    filters,
    onFiltersChange,
    onClearFilters,
    className
}) => {
    const categoryOptions = Object.values(QuestionCategory).map(category => ({
        value: category,
        label: category.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
    }));

    const difficultyOptions = Object.values(DifficultyLevel).map(difficulty => ({
        value: difficulty,
        label: difficulty.charAt(0).toUpperCase() + difficulty.slice(1)
    }));

    const typeOptions = Object.values(QuestionType).map(type => ({
        value: type,
        label: type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())
    }));

    const relevanceOptions = [
        { value: '0', label: 'Any Relevance' },
        { value: '0.3', label: '30%+ Relevance' },
        { value: '0.5', label: '50%+ Relevance' },
        { value: '0.7', label: '70%+ Relevance' },
        { value: '0.9', label: '90%+ Relevance' }
    ];

    const handleSearchChange = (value: string) => {
        onFiltersChange({
            ...filters,
            searchQuery: value
        });
    };

    const handleCategoryChange = (value: string) => {
        if (!value) {
            onFiltersChange({
                ...filters,
                categories: []
            });
            return;
        }

        const category = value as QuestionCategory;
        const newCategories = filters.categories.includes(category)
            ? filters.categories.filter(c => c !== category)
            : [...filters.categories, category];

        onFiltersChange({
            ...filters,
            categories: newCategories
        });
    };

    const handleDifficultyChange = (value: string) => {
        if (!value) {
            onFiltersChange({
                ...filters,
                difficulties: []
            });
            return;
        }

        const difficulty = value as DifficultyLevel;
        const newDifficulties = filters.difficulties.includes(difficulty)
            ? filters.difficulties.filter(d => d !== difficulty)
            : [...filters.difficulties, difficulty];

        onFiltersChange({
            ...filters,
            difficulties: newDifficulties
        });
    };

    const handleTypeChange = (value: string) => {
        if (!value) {
            onFiltersChange({
                ...filters,
                types: []
            });
            return;
        }

        const type = value as QuestionType;
        const newTypes = filters.types.includes(type)
            ? filters.types.filter(t => t !== type)
            : [...filters.types, type];

        onFiltersChange({
            ...filters,
            types: newTypes
        });
    };

    const handleRelevanceChange = (value: string) => {
        onFiltersChange({
            ...filters,
            minRelevanceScore: parseFloat(value) || 0
        });
    };

    const hasActiveFilters =
        filters.searchQuery ||
        filters.categories.length > 0 ||
        filters.difficulties.length > 0 ||
        filters.types.length > 0 ||
        filters.minRelevanceScore > 0;

    return (
        <div className={className}>
            <div className="flex items-center gap-2 mb-4">
                <Filter className="w-5 h-5 text-gray-500" />
                <h3 className="text-lg font-medium text-gray-900">Filters</h3>
                {hasActiveFilters && (
                    <Button
                        size="sm"
                        variant="ghost"
                        onClick={onClearFilters}
                        className="ml-auto"
                    >
                        <X className="w-4 h-4 mr-1" />
                        Clear All
                    </Button>
                )}
            </div>

            <div className="space-y-4">
                {/* Search */}
                <Input
                    placeholder="Search questions..."
                    value={filters.searchQuery}
                    onChange={(e) => handleSearchChange(e.target.value)}
                    leftIcon={<Search className="w-4 h-4" />}
                />

                {/* Category Filter */}
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                        Categories
                    </label>
                    <div className="space-y-2">
                        {categoryOptions.map(option => (
                            <label key={option.value} className="flex items-center">
                                <input
                                    type="checkbox"
                                    checked={filters.categories.includes(option.value as QuestionCategory)}
                                    onChange={() => handleCategoryChange(option.value)}
                                    className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                />
                                <span className="ml-2 text-sm text-gray-700">
                                    {option.label}
                                </span>
                            </label>
                        ))}
                    </div>
                </div>

                {/* Difficulty Filter */}
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                        Difficulty
                    </label>
                    <div className="space-y-2">
                        {difficultyOptions.map(option => (
                            <label key={option.value} className="flex items-center">
                                <input
                                    type="checkbox"
                                    checked={filters.difficulties.includes(option.value as DifficultyLevel)}
                                    onChange={() => handleDifficultyChange(option.value)}
                                    className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                />
                                <span className="ml-2 text-sm text-gray-700">
                                    {option.label}
                                </span>
                            </label>
                        ))}
                    </div>
                </div>

                {/* Type Filter */}
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                        Question Type
                    </label>
                    <div className="space-y-2">
                        {typeOptions.map(option => (
                            <label key={option.value} className="flex items-center">
                                <input
                                    type="checkbox"
                                    checked={filters.types.includes(option.value as QuestionType)}
                                    onChange={() => handleTypeChange(option.value)}
                                    className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                                />
                                <span className="ml-2 text-sm text-gray-700">
                                    {option.label}
                                </span>
                            </label>
                        ))}
                    </div>
                </div>

                {/* Relevance Filter */}
                <Select
                    label="Minimum Relevance"
                    options={relevanceOptions}
                    value={filters.minRelevanceScore.toString()}
                    onChange={(e) => handleRelevanceChange(e.target.value)}
                />
            </div>
        </div>
    );
};