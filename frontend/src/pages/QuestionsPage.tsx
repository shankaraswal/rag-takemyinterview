import React, { useState, useEffect } from 'react';
import { QuestionManager } from '../components/questions/QuestionManager';
import { QuestionSet, Question, QuestionCategory } from '../types';

export function QuestionsPage() {
    const [questionSet, setQuestionSet] = useState<QuestionSet | undefined>();
    const [loading, setLoading] = useState(false);

    // Mock data for demonstration - in real implementation, this would come from API
    useEffect(() => {
        // Simulate loading
        setLoading(true);
        setTimeout(() => {
            // Mock question set data
            const mockQuestionSet: QuestionSet = {
                id: 'qs-1',
                profileId: 'profile-1',
                questions: [
                    {
                        id: 'q-1',
                        category: QuestionCategory.TECHNICAL_KNOWLEDGE,
                        type: 'open_ended' as any,
                        difficulty: 'medium' as any,
                        content: 'Explain the difference between REST and GraphQL APIs. When would you choose one over the other?',
                        context: 'Based on your experience with API development at previous companies',
                        rationale: 'This question assesses your understanding of different API architectures and decision-making skills',
                        suggestedAnswer: 'Focus on the key differences: REST uses multiple endpoints vs GraphQL single endpoint, data fetching patterns, caching strategies, and use cases for each',
                        timeAllocation: 10,
                        tags: ['api', 'rest', 'graphql', 'architecture'],
                        relevanceScore: 0.95,
                        generatedAt: new Date().toISOString()
                    },
                    {
                        id: 'q-2',
                        category: QuestionCategory.BEHAVIORAL,
                        type: 'scenario' as any,
                        difficulty: 'medium' as any,
                        content: 'Tell me about a time when you had to work with a difficult team member. How did you handle the situation?',
                        rationale: 'This assesses your interpersonal skills and conflict resolution abilities',
                        suggestedAnswer: 'Use the STAR method: Situation, Task, Action, Result. Focus on communication and problem-solving',
                        timeAllocation: 8,
                        tags: ['teamwork', 'conflict-resolution', 'communication'],
                        relevanceScore: 0.88,
                        generatedAt: new Date().toISOString()
                    },
                    {
                        id: 'q-3',
                        category: QuestionCategory.SYSTEM_DESIGN,
                        type: 'technical_deep_dive' as any,
                        difficulty: 'hard' as any,
                        content: 'Design a scalable chat application that can handle millions of concurrent users. What are the key components and how would you ensure reliability?',
                        context: 'Given your background in distributed systems',
                        rationale: 'Tests system design skills, scalability understanding, and architectural thinking',
                        suggestedAnswer: 'Cover WebSocket connections, message queuing, database sharding, caching layers, and monitoring',
                        timeAllocation: 25,
                        tags: ['system-design', 'scalability', 'real-time', 'architecture'],
                        relevanceScore: 0.92,
                        generatedAt: new Date().toISOString()
                    },
                    {
                        id: 'q-4',
                        category: QuestionCategory.EXPERIENCE_BASED,
                        type: 'open_ended' as any,
                        difficulty: 'easy' as any,
                        content: 'Walk me through your experience with React. What projects have you worked on and what challenges did you face?',
                        context: 'Based on React experience mentioned in your resume',
                        rationale: 'Validates claimed experience and assesses depth of knowledge',
                        timeAllocation: 12,
                        tags: ['react', 'frontend', 'experience'],
                        relevanceScore: 0.90,
                        generatedAt: new Date().toISOString()
                    }
                ],
                metadata: {
                    totalQuestions: 4,
                    categoryCounts: {
                        [QuestionCategory.TECHNICAL_KNOWLEDGE]: 1,
                        [QuestionCategory.BEHAVIORAL]: 1,
                        [QuestionCategory.SYSTEM_DESIGN]: 1,
                        [QuestionCategory.EXPERIENCE_BASED]: 1,
                        [QuestionCategory.PROBLEM_SOLVING]: 0,
                        [QuestionCategory.SITUATIONAL]: 0,
                        [QuestionCategory.COMPANY_SPECIFIC]: 0
                    },
                    averageDifficulty: 2.25,
                    estimatedDuration: 55,
                    focusAreas: ['API Development', 'Frontend Development', 'System Architecture', 'Team Collaboration']
                },
                createdAt: new Date().toISOString()
            };

            setQuestionSet(mockQuestionSet);
            setLoading(false);
        }, 1000);
    }, []);

    const handleRegenerateCategory = (category: QuestionCategory) => {
        console.log('Regenerating category:', category);
        // In real implementation, this would call the API
    };

    const handleRegenerateAll = () => {
        console.log('Regenerating all questions');
        // In real implementation, this would call the API
    };

    const handleExport = (format: 'pdf' | 'docx' | 'json') => {
        console.log('Exporting as:', format);
        // In real implementation, this would trigger export
    };

    const handleEditQuestion = (questionId: string, updates: Partial<Question>) => {
        console.log('Editing question:', questionId, updates);
        // In real implementation, this would update the question
        if (questionSet) {
            const updatedQuestions = questionSet.questions.map(q =>
                q.id === questionId ? { ...q, ...updates } : q
            );
            setQuestionSet({
                ...questionSet,
                questions: updatedQuestions
            });
        }
    };

    return (
        <div className="max-w-7xl mx-auto px-4 py-6">
            <QuestionManager
                questionSet={questionSet}
                loading={loading}
                onRegenerateCategory={handleRegenerateCategory}
                onRegenerateAll={handleRegenerateAll}
                onExport={handleExport}
                onEditQuestion={handleEditQuestion}
            />
        </div>
    );
}