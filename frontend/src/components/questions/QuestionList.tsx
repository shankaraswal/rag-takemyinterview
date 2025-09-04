import React, { useMemo } from 'react';
import { clsx } from 'clsx';
import { Question, QuestionCategory } from '../../types';
import { QuestionCard } from './QuestionCard';
import { QuestionFilters } from './QuestionFilters';

interface QuestionListProps {
    questions: Question[];
    filters: QuestionFilters;
    onEditQuestion?: (questionId: string, updates: Partial<Question>) => void;
    onRegenerateQuestion?: (questionId: string) => void;
    onRegenerateCategory?: (category: QuestionCategory) => void;
    showActions?: boolean;
    groupByCategory?: boolean;
    className?: string;
}

export const QuestionList: React.FC<QuestionListProps> = ({
    questions,
    filters,
    onEditQuestion,
    onRegenerateQuestion,
    onRegenerateCategory,
    showActions = true,
    groupByCategory = true,
    className
}) => {
    const filteredQuestions = useMemo(() => {
        return questions.filter(question => {
            // Search filter
            if (filters.searchQuery) {
                const searchLower = filters.searchQuery.toLowerCase();
                const matchesSearch =
                    question.content.toLowerCase().includes(searchLower) ||
                    question.context?.toLowerCase().includes(searchLower) ||
                    question.rationale?.toLowerCase().includes(searchLower) ||
                    question.tags.some(tag => tag.toLowerCase().includes(searchLower));

                if (!matchesSearch) return false;
            }

            // Category filter
            if (filters.categories.length > 0 && !filters.categories.includes(question.category)) {
                return false;
            }

            // Difficulty filter
            if (filters.difficulties.length > 0 && !filters.difficulties.includes(question.difficulty)) {
                return false;
            }

            // Type filter
            if (filters.types.length > 0 && !filters.types.includes(question.type)) {
                return false;
            }

            // Relevance filter
            if (question.relevanceScore < filters.minRelevanceScore) {
                return false;
            }

            return true;
        });
    }, [questions, filters]);

    const groupedQuestions = useMemo(() => {
        if (!groupByCategory) {
            return { 'All Questions': filteredQuestions };
        }

        const groups: Record<string, Question[]> = {};

        filteredQuestions.forEach(question => {
            const categoryKey = question.category;
            if (!groups[categoryKey]) {
                groups[categoryKey] = [];
            }
            groups[categoryKey].push(question);
        });

        // Sort questions within each category by relevance score (descending)
        Object.keys(groups).forEach(category => {
            groups[category].sort((a, b) => b.relevanceScore - a.relevanceScore);
        });

        return groups;
    }, [filteredQuestions, groupByCategory]);

    const formatCategoryTitle = (category: string) => {
        if (category === 'All Questions') return category;
        return category.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    };

    const getCategoryStats = (categoryQuestions: Question[]) => {
        const totalQuestions = categoryQuestions.length;
        const avgRelevance = categoryQuestions.reduce((sum, q) => sum + q.relevanceScore, 0) / totalQuestions;
        const avgTime = categoryQuestions
            .filter(q => q.timeAllocation)
            .reduce((sum, q) => sum + (q.timeAllocation || 0), 0) /
            categoryQuestions.filter(q => q.timeAllocation).length;

        return { totalQuestions, avgRelevance, avgTime };
    };

    if (filteredQuestions.length === 0) {
        return (
            <div className={clsx('text-center py-12', className)}>
                <div className="text-gray-500">
                    <svg className="mx-auto h-12 w-12 text-gray-400 mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    <h3 className="text-lg font-medium text-gray-900 mb-2">No questions found</h3>
                    <p className="text-gray-500">
                        {questions.length === 0
                            ? "No questions have been generated yet."
                            : "Try adjusting your filters to see more questions."
                        }
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div className={className}>
            {Object.entries(groupedQuestions).map(([category, categoryQuestions]) => {
                const stats = getCategoryStats(categoryQuestions);

                return (
                    <div key={category} className="mb-8">
                        {groupByCategory && (
                            <div className="flex items-center justify-between mb-4 pb-2 border-b border-gray-200">
                                <div>
                                    <h3 className="text-lg font-semibold text-gray-900">
                                        {formatCategoryTitle(category)}
                                    </h3>
                                    <div className="flex items-center gap-4 text-sm text-gray-500 mt-1">
                                        <span>{stats.totalQuestions} questions</span>
                                        <span>Avg. relevance: {Math.round(stats.avgRelevance * 100)}%</span>
                                        {!isNaN(stats.avgTime) && (
                                            <span>Avg. time: {Math.round(stats.avgTime)} min</span>
                                        )}
                                    </div>
                                </div>

                                {onRegenerateCategory && category !== 'All Questions' && (
                                    <button
                                        onClick={() => onRegenerateCategory(category as QuestionCategory)}
                                        className="text-sm text-blue-600 hover:text-blue-800 font-medium"
                                    >
                                        Regenerate Category
                                    </button>
                                )}
                            </div>
                        )}

                        <div className="space-y-4">
                            {categoryQuestions.map((question, index) => (
                                <QuestionCard
                                    key={question.id}
                                    question={question}
                                    onEdit={onEditQuestion}
                                    onRegenerate={onRegenerateQuestion}
                                    showActions={showActions}
                                    className={clsx(
                                        'transition-all duration-200',
                                        index === 0 && 'animate-in slide-in-from-top-2'
                                    )}
                                />
                            ))}
                        </div>
                    </div>
                );
            })}
        </div>
    );
};