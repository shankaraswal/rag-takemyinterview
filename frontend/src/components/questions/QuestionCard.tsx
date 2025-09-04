import React, { useState } from 'react';
import { clsx } from 'clsx';
import {
    Edit3,
    RotateCcw,
    Clock,
    Tag,
    ChevronDown,
    ChevronUp,
    Save,
    X
} from 'lucide-react';
import { Question, DifficultyLevel, QuestionCategory } from '../../types';
import { Button } from '../ui/Button';
import { Textarea } from '../ui/Textarea';

interface QuestionCardProps {
    question: Question;
    onEdit?: (questionId: string, updates: Partial<Question>) => void;
    onRegenerate?: (questionId: string) => void;
    showActions?: boolean;
    className?: string;
}

export const QuestionCard: React.FC<QuestionCardProps> = ({
    question,
    onEdit,
    onRegenerate,
    showActions = true,
    className
}) => {
    const [isExpanded, setIsExpanded] = useState(false);
    const [isEditing, setIsEditing] = useState(false);
    const [editedContent, setEditedContent] = useState(question.content);
    const [notes, setNotes] = useState('');

    const getDifficultyColor = (difficulty: DifficultyLevel) => {
        switch (difficulty) {
            case DifficultyLevel.EASY:
                return 'bg-green-100 text-green-800 border-green-200';
            case DifficultyLevel.MEDIUM:
                return 'bg-yellow-100 text-yellow-800 border-yellow-200';
            case DifficultyLevel.HARD:
                return 'bg-red-100 text-red-800 border-red-200';
            default:
                return 'bg-gray-100 text-gray-800 border-gray-200';
        }
    };

    const getCategoryColor = (category: QuestionCategory) => {
        const colors = {
            [QuestionCategory.TECHNICAL_KNOWLEDGE]: 'bg-blue-100 text-blue-800',
            [QuestionCategory.PROBLEM_SOLVING]: 'bg-purple-100 text-purple-800',
            [QuestionCategory.SYSTEM_DESIGN]: 'bg-indigo-100 text-indigo-800',
            [QuestionCategory.BEHAVIORAL]: 'bg-green-100 text-green-800',
            [QuestionCategory.EXPERIENCE_BASED]: 'bg-orange-100 text-orange-800',
            [QuestionCategory.SITUATIONAL]: 'bg-pink-100 text-pink-800',
            [QuestionCategory.COMPANY_SPECIFIC]: 'bg-teal-100 text-teal-800'
        };
        return colors[category] || 'bg-gray-100 text-gray-800';
    };

    const formatCategory = (category: QuestionCategory) => {
        return category.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
    };

    const handleSaveEdit = () => {
        if (onEdit && editedContent.trim() !== question.content) {
            onEdit(question.id, { content: editedContent.trim() });
        }
        setIsEditing(false);
    };

    const handleCancelEdit = () => {
        setEditedContent(question.content);
        setIsEditing(false);
    };

    return (
        <div className={clsx(
            'bg-white border border-gray-200 rounded-lg shadow-sm hover:shadow-md transition-shadow',
            className
        )}>
            {/* Header */}
            <div className="p-4 border-b border-gray-100">
                <div className="flex items-start justify-between gap-3">
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-2">
                            <span className={clsx(
                                'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium',
                                getCategoryColor(question.category)
                            )}>
                                {formatCategory(question.category)}
                            </span>
                            <span className={clsx(
                                'inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border',
                                getDifficultyColor(question.difficulty)
                            )}>
                                {question.difficulty.toUpperCase()}
                            </span>
                            {question.relevanceScore && (
                                <span className="text-xs text-gray-500">
                                    Relevance: {Math.round(question.relevanceScore * 100)}%
                                </span>
                            )}
                        </div>

                        {isEditing ? (
                            <div className="space-y-3">
                                <Textarea
                                    value={editedContent}
                                    onChange={(e) => setEditedContent(e.target.value)}
                                    placeholder="Edit question content..."
                                    rows={3}
                                    className="w-full"
                                />
                                <div className="flex gap-2">
                                    <Button
                                        size="sm"
                                        onClick={handleSaveEdit}
                                        disabled={!editedContent.trim() || editedContent === question.content}
                                    >
                                        <Save className="w-3 h-3 mr-1" />
                                        Save
                                    </Button>
                                    <Button
                                        size="sm"
                                        variant="outline"
                                        onClick={handleCancelEdit}
                                    >
                                        <X className="w-3 h-3 mr-1" />
                                        Cancel
                                    </Button>
                                </div>
                            </div>
                        ) : (
                            <p className="text-gray-900 font-medium leading-relaxed">
                                {question.content}
                            </p>
                        )}
                    </div>

                    {showActions && !isEditing && (
                        <div className="flex items-center gap-1">
                            <Button
                                size="sm"
                                variant="ghost"
                                onClick={() => setIsEditing(true)}
                                title="Edit question"
                            >
                                <Edit3 className="w-4 h-4" />
                            </Button>
                            {onRegenerate && (
                                <Button
                                    size="sm"
                                    variant="ghost"
                                    onClick={() => onRegenerate(question.id)}
                                    title="Regenerate question"
                                >
                                    <RotateCcw className="w-4 h-4" />
                                </Button>
                            )}
                            <Button
                                size="sm"
                                variant="ghost"
                                onClick={() => setIsExpanded(!isExpanded)}
                                title={isExpanded ? "Collapse" : "Expand"}
                            >
                                {isExpanded ? (
                                    <ChevronUp className="w-4 h-4" />
                                ) : (
                                    <ChevronDown className="w-4 h-4" />
                                )}
                            </Button>
                        </div>
                    )}
                </div>

                {/* Metadata */}
                <div className="flex items-center gap-4 mt-3 text-sm text-gray-500">
                    {question.timeAllocation && (
                        <div className="flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            <span>{question.timeAllocation} min</span>
                        </div>
                    )}
                    {question.tags.length > 0 && (
                        <div className="flex items-center gap-1">
                            <Tag className="w-3 h-3" />
                            <span>{question.tags.slice(0, 3).join(', ')}</span>
                            {question.tags.length > 3 && (
                                <span>+{question.tags.length - 3} more</span>
                            )}
                        </div>
                    )}
                </div>
            </div>

            {/* Expanded Content */}
            {isExpanded && (
                <div className="p-4 space-y-4">
                    {question.context && (
                        <div>
                            <h4 className="text-sm font-medium text-gray-900 mb-2">Context</h4>
                            <p className="text-sm text-gray-600 bg-gray-50 p-3 rounded-md">
                                {question.context}
                            </p>
                        </div>
                    )}

                    {question.rationale && (
                        <div>
                            <h4 className="text-sm font-medium text-gray-900 mb-2">Rationale</h4>
                            <p className="text-sm text-gray-600">
                                {question.rationale}
                            </p>
                        </div>
                    )}

                    {question.suggestedAnswer && (
                        <div>
                            <h4 className="text-sm font-medium text-gray-900 mb-2">Suggested Answer Approach</h4>
                            <p className="text-sm text-gray-600 bg-blue-50 p-3 rounded-md">
                                {question.suggestedAnswer}
                            </p>
                        </div>
                    )}

                    {question.tags.length > 0 && (
                        <div>
                            <h4 className="text-sm font-medium text-gray-900 mb-2">Tags</h4>
                            <div className="flex flex-wrap gap-1">
                                {question.tags.map((tag, index) => (
                                    <span
                                        key={index}
                                        className="inline-flex items-center px-2 py-1 rounded text-xs bg-gray-100 text-gray-700"
                                    >
                                        {tag}
                                    </span>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Notes Section */}
                    <div>
                        <h4 className="text-sm font-medium text-gray-900 mb-2">Personal Notes</h4>
                        <Textarea
                            value={notes}
                            onChange={(e) => setNotes(e.target.value)}
                            placeholder="Add your preparation notes here..."
                            rows={3}
                            className="w-full"
                        />
                    </div>
                </div>
            )}
        </div>
    );
};