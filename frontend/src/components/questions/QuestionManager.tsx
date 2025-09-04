import React, { useState, useCallback, useMemo } from 'react';
import { clsx } from 'clsx';
import {
    Download,
    RotateCcw,
    Settings,
    Grid3X3,
    List,
    Filter,
    X,
    ChevronDown
} from 'lucide-react';
import { Question, QuestionSet, QuestionCategory } from '../../types';
import { Button } from '../ui/Button';
import { QuestionList } from './QuestionList';
import { QuestionFiltersComponent, QuestionFilters } from './QuestionFilters';
import { ExportDialog } from '../export/ExportDialog';

interface QuestionManagerProps {
    questionSet?: QuestionSet;
    loading?: boolean;
    onRegenerateCategory?: (category: QuestionCategory) => void;
    onRegenerateAll?: () => void;
    onExport?: (format: 'pdf' | 'docx' | 'json') => void;
    onEditQuestion?: (questionId: string, updates: Partial<Question>) => void;
    className?: string;
}

export const QuestionManager: React.FC<QuestionManagerProps> = ({
    questionSet,
    loading = false,
    onRegenerateCategory,
    onRegenerateAll,
    onExport,
    onEditQuestion,
    className
}) => {
    const [viewMode, setViewMode] = useState<'list' | 'grid'>('list');
    const [showFilters, setShowFilters] = useState(false);
    const [showExportDialog, setShowExportDialog] = useState(false);
    const [showExportDropdown, setShowExportDropdown] = useState(false);
    const [filters, setFilters] = useState<QuestionFilters>({
        searchQuery: '',
        categories: [],
        difficulties: [],
        types: [],
        minRelevanceScore: 0
    });

    const questions = questionSet?.questions || [];

    const clearFilters = useCallback(() => {
        setFilters({
            searchQuery: '',
            categories: [],
            difficulties: [],
            types: [],
            minRelevanceScore: 0
        });
    }, []);

    const categoryStats = useMemo(() => {
        const stats: Record<QuestionCategory, number> = {} as Record<QuestionCategory, number>;
        questions.forEach(question => {
            stats[question.category] = (stats[question.category] || 0) + 1;
        });
        return stats;
    }, [questions]);

    const handleRegenerateQuestion = useCallback((questionId: string) => {
        // Find the question and regenerate its category
        const question = questions.find(q => q.id === questionId);
        if (question && onRegenerateCategory) {
            onRegenerateCategory(question.category);
        }
    }, [questions, onRegenerateCategory]);

    if (loading) {
        return (
            <div className={clsx('flex items-center justify-center py-12', className)}>
                <div className="text-center">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
                    <p className="text-gray-500">Loading questions...</p>
                </div>
            </div>
        );
    }

    if (!questionSet) {
        return (
            <div className={clsx('text-center py-12', className)}>
                <div className="text-gray-500">
                    <svg className="mx-auto h-12 w-12 text-gray-400 mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                    <h3 className="text-lg font-medium text-gray-900 mb-2">No question set available</h3>
                    <p className="text-gray-500">
                        Generate questions from your profile and documents to get started.
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div className={className}>
            {/* Header */}
            <div className="flex items-center justify-between mb-6">
                <div>
                    <h2 className="text-2xl font-bold text-gray-900">Interview Questions</h2>
                    <p className="text-gray-600 mt-1">
                        {questionSet.metadata.totalQuestions} questions across {Object.keys(categoryStats).length} categories
                    </p>
                </div>

                <div className="flex items-center gap-2">
                    {/* View Mode Toggle */}
                    <div className="flex items-center border border-gray-300 rounded-lg">
                        <Button
                            size="sm"
                            variant={viewMode === 'list' ? 'primary' : 'ghost'}
                            onClick={() => setViewMode('list')}
                            className="rounded-r-none border-r-0"
                        >
                            <List className="w-4 h-4" />
                        </Button>
                        <Button
                            size="sm"
                            variant={viewMode === 'grid' ? 'primary' : 'ghost'}
                            onClick={() => setViewMode('grid')}
                            className="rounded-l-none"
                        >
                            <Grid3X3 className="w-4 h-4" />
                        </Button>
                    </div>

                    {/* Filter Toggle */}
                    <Button
                        size="sm"
                        variant={showFilters ? 'primary' : 'outline'}
                        onClick={() => setShowFilters(!showFilters)}
                    >
                        {showFilters ? <X className="w-4 h-4" /> : <Filter className="w-4 h-4" />}
                        <span className="ml-1">Filters</span>
                    </Button>

                    {/* Actions */}
                    {onRegenerateAll && (
                        <Button
                            size="sm"
                            variant="outline"
                            onClick={onRegenerateAll}
                        >
                            <RotateCcw className="w-4 h-4 mr-1" />
                            Regenerate All
                        </Button>
                    )}

                    {questionSet && (
                        <div className="relative">
                            <Button
                                size="sm"
                                variant="outline"
                                onClick={() => setShowExportDropdown(!showExportDropdown)}
                                className="flex items-center"
                            >
                                <Download className="w-4 h-4 mr-1" />
                                Export
                                <ChevronDown className="w-4 h-4 ml-1" />
                            </Button>

                            {showExportDropdown && (
                                <div className="absolute right-0 mt-2 w-48 bg-white border border-gray-200 rounded-lg shadow-lg z-10">
                                    <div className="py-1">
                                        <button
                                            onClick={() => {
                                                setShowExportDialog(true);
                                                setShowExportDropdown(false);
                                            }}
                                            className="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                                        >
                                            Export with Options...
                                        </button>
                                        <button
                                            onClick={() => {
                                                onExport?.('pdf');
                                                setShowExportDropdown(false);
                                            }}
                                            className="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                                        >
                                            Quick Export PDF
                                        </button>
                                        <button
                                            onClick={() => {
                                                onExport?.('docx');
                                                setShowExportDropdown(false);
                                            }}
                                            className="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                                        >
                                            Quick Export Word
                                        </button>
                                        <button
                                            onClick={() => {
                                                onExport?.('json');
                                                setShowExportDropdown(false);
                                            }}
                                            className="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                                        >
                                            Quick Export JSON
                                        </button>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                </div>
            </div>

            {/* Category Overview */}
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-4 mb-6">
                {Object.entries(categoryStats).map(([category, count]) => (
                    <div
                        key={category}
                        className="bg-white border border-gray-200 rounded-lg p-3 text-center"
                    >
                        <div className="text-2xl font-bold text-gray-900">{count}</div>
                        <div className="text-xs text-gray-500 mt-1">
                            {category.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                        </div>
                    </div>
                ))}
            </div>

            {/* Main Content */}
            <div className="flex gap-6">
                {/* Filters Sidebar */}
                {showFilters && (
                    <div className="w-64 flex-shrink-0">
                        <div className="bg-white border border-gray-200 rounded-lg p-4 sticky top-4">
                            <QuestionFiltersComponent
                                filters={filters}
                                onFiltersChange={setFilters}
                                onClearFilters={clearFilters}
                            />
                        </div>
                    </div>
                )}

                {/* Questions List */}
                <div className="flex-1 min-w-0">
                    <QuestionList
                        questions={questions}
                        filters={filters}
                        onEditQuestion={onEditQuestion}
                        onRegenerateQuestion={handleRegenerateQuestion}
                        onRegenerateCategory={onRegenerateCategory}
                        groupByCategory={true}
                        className={clsx(
                            viewMode === 'grid' && 'grid grid-cols-1 lg:grid-cols-2 gap-4'
                        )}
                    />
                </div>
            </div>

            {/* Summary Stats */}
            {questionSet.metadata && (
                <div className="mt-8 bg-gray-50 rounded-lg p-4">
                    <h3 className="text-sm font-medium text-gray-900 mb-3">Question Set Summary</h3>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                        <div>
                            <span className="text-gray-500">Total Questions:</span>
                            <span className="ml-2 font-medium">{questionSet.metadata.totalQuestions}</span>
                        </div>
                        <div>
                            <span className="text-gray-500">Avg. Difficulty:</span>
                            <span className="ml-2 font-medium">
                                {questionSet.metadata.averageDifficulty.toFixed(1)}/3.0
                            </span>
                        </div>
                        <div>
                            <span className="text-gray-500">Est. Duration:</span>
                            <span className="ml-2 font-medium">{questionSet.metadata.estimatedDuration} min</span>
                        </div>
                        <div>
                            <span className="text-gray-500">Generated:</span>
                            <span className="ml-2 font-medium">
                                {new Date(questionSet.createdAt).toLocaleDateString()}
                            </span>
                        </div>
                    </div>
                </div>
            )}

            {/* Export Dialog */}
            {questionSet && (
                <ExportDialog
                    isOpen={showExportDialog}
                    onClose={() => setShowExportDialog(false)}
                    questionSetId={questionSet.id}
                    questionSetTitle={`${questionSet.metadata.totalQuestions} Interview Questions`}
                />
            )}
        </div>
    );
};