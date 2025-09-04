import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/Card';
import { Button } from '../ui/Button';
import { ProgressIndicator } from '../ui/ProgressIndicator';

interface SkillGap {
    skill_name: string;
    required_level: string;
    current_level?: string;
    severity: 'critical' | 'high' | 'medium' | 'low';
    improvement_suggestions: string[];
    estimated_learning_time?: string;
}

interface FocusArea {
    area: string;
    importance: number;
    reason: string;
    preparation_time: string;
    resources: string[];
}

interface PreparationTip {
    category: string;
    tip: string;
    priority: string;
    estimated_time?: string;
    resources: string[];
}

interface ProgressMetric {
    metric_name: string;
    current_value: number;
    target_value: number;
    unit: string;
    trend: 'improving' | 'declining' | 'stable';
    last_updated: string;
}

interface AnalysisData {
    skill_gap_analysis?: {
        target_role: string;
        target_level: string;
        skill_gaps: SkillGap[];
        strengths: string[];
        overall_readiness: number;
        readiness_level: string;
        priority_areas: string[];
    };
    interview_focus?: {
        primary_focus_areas: FocusArea[];
        secondary_focus_areas: FocusArea[];
        weak_areas: string[];
        strong_areas: string[];
        interview_strategy: string;
    };
    preparation_tips?: {
        technical_tips: PreparationTip[];
        behavioral_tips: PreparationTip[];
        general_tips: PreparationTip[];
        study_plan: Record<string, string[]>;
        mock_interview_suggestions: string[];
    };
    progress_tracking?: {
        overall_progress: number;
        skill_progress: Record<string, number>;
        preparation_metrics: ProgressMetric[];
        milestones_achieved: string[];
        upcoming_milestones: string[];
        recommendations: string[];
    };
    dashboard?: {
        profile_id: string;
        overall_readiness: number;
        skill_gaps_count: number;
        critical_gaps_count: number;
        preparation_progress: number;
        focus_areas: string[];
        next_steps: string[];
        last_analysis_date?: string;
    };
}

interface AnalysisDashboardProps {
    profileId: string;
    onAnalysisUpdate?: (data: AnalysisData) => void;
}

export const AnalysisDashboard: React.FC<AnalysisDashboardProps> = ({
    profileId,
    onAnalysisUpdate
}) => {
    const [analysisData, setAnalysisData] = useState<AnalysisData | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [activeTab, setActiveTab] = useState<'overview' | 'skills' | 'focus' | 'tips' | 'progress'>('overview');

    const fetchAnalysisData = async () => {
        setLoading(true);
        setError(null);

        try {
            // Fetch comprehensive analysis
            const analysisResponse = await fetch(`/api/v1/analysis/analyze`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    profile_id: profileId,
                    analysis_types: ['skill_gap', 'career_progression', 'interview_focus', 'preparation_tips', 'progress_tracking'],
                    include_detailed_recommendations: true
                })
            });

            if (!analysisResponse.ok) {
                throw new Error('Failed to fetch analysis data');
            }

            const analysisResult = await analysisResponse.json();

            // Fetch dashboard data
            const dashboardResponse = await fetch(`/api/v1/analysis/${profileId}/dashboard`);

            if (!dashboardResponse.ok) {
                throw new Error('Failed to fetch dashboard data');
            }

            const dashboardResult = await dashboardResponse.json();

            const combinedData: AnalysisData = {
                skill_gap_analysis: analysisResult.data.skill_gap_analysis,
                interview_focus: analysisResult.data.interview_focus,
                preparation_tips: analysisResult.data.preparation_tips,
                progress_tracking: analysisResult.data.progress_tracking,
                dashboard: dashboardResult.data
            };

            setAnalysisData(combinedData);
            onAnalysisUpdate?.(combinedData);
        } catch (err) {
            setError(err instanceof Error ? err.message : 'An error occurred');
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        if (profileId) {
            fetchAnalysisData();
        }
    }, [profileId]);

    const getSeverityColor = (severity: string) => {
        switch (severity) {
            case 'critical': return 'text-red-600 bg-red-50';
            case 'high': return 'text-orange-600 bg-orange-50';
            case 'medium': return 'text-yellow-600 bg-yellow-50';
            case 'low': return 'text-green-600 bg-green-50';
            default: return 'text-gray-600 bg-gray-50';
        }
    };

    const getPriorityColor = (priority: string) => {
        switch (priority) {
            case 'high': return 'text-red-600 bg-red-50';
            case 'medium': return 'text-yellow-600 bg-yellow-50';
            case 'low': return 'text-green-600 bg-green-50';
            default: return 'text-gray-600 bg-gray-50';
        }
    };

    const renderOverview = () => {
        const { dashboard, skill_gap_analysis } = analysisData || {};

        return (
            <div className="space-y-6">
                {/* Key Metrics */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                    <Card>
                        <CardContent className="p-4">
                            <div className="text-2xl font-bold text-blue-600">
                                {Math.round((dashboard?.overall_readiness || 0) * 100)}%
                            </div>
                            <div className="text-sm text-gray-600">Overall Readiness</div>
                            <ProgressIndicator
                                progress={(dashboard?.overall_readiness || 0) * 100}
                                className="mt-2"
                            />
                        </CardContent>
                    </Card>

                    <Card>
                        <CardContent className="p-4">
                            <div className="text-2xl font-bold text-orange-600">
                                {dashboard?.skill_gaps_count || 0}
                            </div>
                            <div className="text-sm text-gray-600">Skill Gaps</div>
                            <div className="text-xs text-red-600 mt-1">
                                {dashboard?.critical_gaps_count || 0} critical
                            </div>
                        </CardContent>
                    </Card>

                    <Card>
                        <CardContent className="p-4">
                            <div className="text-2xl font-bold text-green-600">
                                {Math.round((dashboard?.preparation_progress || 0) * 100)}%
                            </div>
                            <div className="text-sm text-gray-600">Preparation Progress</div>
                            <ProgressIndicator
                                progress={(dashboard?.preparation_progress || 0) * 100}
                                className="mt-2"
                            />
                        </CardContent>
                    </Card>

                    <Card>
                        <CardContent className="p-4">
                            <div className="text-2xl font-bold text-purple-600">
                                {skill_gap_analysis?.readiness_level || 'Unknown'}
                            </div>
                            <div className="text-sm text-gray-600">Readiness Level</div>
                        </CardContent>
                    </Card>
                </div>

                {/* Focus Areas */}
                <Card>
                    <CardHeader>
                        <CardTitle>Key Focus Areas</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="flex flex-wrap gap-2">
                            {dashboard?.focus_areas?.map((area, index) => (
                                <span
                                    key={index}
                                    className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm"
                                >
                                    {area}
                                </span>
                            ))}
                        </div>
                    </CardContent>
                </Card>

                {/* Next Steps */}
                <Card>
                    <CardHeader>
                        <CardTitle>Recommended Next Steps</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <ul className="space-y-2">
                            {dashboard?.next_steps?.map((step, index) => (
                                <li key={index} className="flex items-start">
                                    <span className="flex-shrink-0 w-6 h-6 bg-blue-100 text-blue-800 rounded-full flex items-center justify-center text-sm font-medium mr-3">
                                        {index + 1}
                                    </span>
                                    <span className="text-gray-700">{step}</span>
                                </li>
                            ))}
                        </ul>
                    </CardContent>
                </Card>
            </div>
        );
    };

    const renderSkillGaps = () => {
        const { skill_gap_analysis } = analysisData || {};

        return (
            <div className="space-y-6">
                {/* Strengths */}
                <Card>
                    <CardHeader>
                        <CardTitle className="text-green-600">Your Strengths</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                            {skill_gap_analysis?.strengths?.map((strength, index) => (
                                <div key={index} className="flex items-center p-2 bg-green-50 rounded">
                                    <span className="text-green-600 mr-2">✓</span>
                                    <span className="text-green-800">{strength}</span>
                                </div>
                            ))}
                        </div>
                    </CardContent>
                </Card>

                {/* Skill Gaps */}
                <Card>
                    <CardHeader>
                        <CardTitle className="text-orange-600">Areas for Improvement</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="space-y-4">
                            {skill_gap_analysis?.skill_gaps?.map((gap, index) => (
                                <div key={index} className="border rounded-lg p-4">
                                    <div className="flex items-center justify-between mb-2">
                                        <h4 className="font-medium text-gray-900">{gap.skill_name}</h4>
                                        <span className={`px-2 py-1 rounded text-xs font-medium ${getSeverityColor(gap.severity)}`}>
                                            {gap.severity}
                                        </span>
                                    </div>

                                    <div className="text-sm text-gray-600 mb-2">
                                        Required: {gap.required_level} | Current: {gap.current_level || 'Not specified'}
                                    </div>

                                    {gap.estimated_learning_time && (
                                        <div className="text-sm text-blue-600 mb-2">
                                            Estimated learning time: {gap.estimated_learning_time}
                                        </div>
                                    )}

                                    <div className="space-y-1">
                                        <div className="text-sm font-medium text-gray-700">Improvement suggestions:</div>
                                        <ul className="text-sm text-gray-600 space-y-1">
                                            {gap.improvement_suggestions?.map((suggestion, idx) => (
                                                <li key={idx} className="flex items-start">
                                                    <span className="text-blue-500 mr-2">•</span>
                                                    {suggestion}
                                                </li>
                                            ))}
                                        </ul>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </CardContent>
                </Card>
            </div>
        );
    };

    const renderFocusAreas = () => {
        const { interview_focus } = analysisData || {};

        return (
            <div className="space-y-6">
                {/* Interview Strategy */}
                <Card>
                    <CardHeader>
                        <CardTitle>Interview Strategy</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <p className="text-gray-700">{interview_focus?.interview_strategy}</p>
                    </CardContent>
                </Card>

                {/* Primary Focus Areas */}
                <Card>
                    <CardHeader>
                        <CardTitle className="text-red-600">Primary Focus Areas</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="space-y-4">
                            {interview_focus?.primary_focus_areas?.map((area, index) => (
                                <div key={index} className="border rounded-lg p-4">
                                    <div className="flex items-center justify-between mb-2">
                                        <h4 className="font-medium text-gray-900">{area.area}</h4>
                                        <div className="flex items-center">
                                            <span className="text-sm text-gray-500 mr-2">Importance:</span>
                                            <ProgressIndicator progress={area.importance * 100} className="w-16" />
                                        </div>
                                    </div>

                                    <p className="text-sm text-gray-600 mb-2">{area.reason}</p>

                                    <div className="text-sm text-blue-600 mb-2">
                                        Preparation time: {area.preparation_time}
                                    </div>

                                    <div className="space-y-1">
                                        <div className="text-sm font-medium text-gray-700">Resources:</div>
                                        <div className="flex flex-wrap gap-1">
                                            {area.resources?.map((resource, idx) => (
                                                <span key={idx} className="px-2 py-1 bg-blue-100 text-blue-800 rounded text-xs">
                                                    {resource}
                                                </span>
                                            ))}
                                        </div>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </CardContent>
                </Card>

                {/* Secondary Focus Areas */}
                {interview_focus?.secondary_focus_areas && interview_focus.secondary_focus_areas.length > 0 && (
                    <Card>
                        <CardHeader>
                            <CardTitle className="text-yellow-600">Secondary Focus Areas</CardTitle>
                        </CardHeader>
                        <CardContent>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                {interview_focus.secondary_focus_areas.map((area, index) => (
                                    <div key={index} className="border rounded p-3">
                                        <h5 className="font-medium text-gray-900 mb-1">{area.area}</h5>
                                        <p className="text-sm text-gray-600 mb-2">{area.reason}</p>
                                        <div className="text-xs text-blue-600">
                                            Time: {area.preparation_time}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </CardContent>
                    </Card>
                )}
            </div>
        );
    };

    const renderPreparationTips = () => {
        const { preparation_tips } = analysisData || {};

        return (
            <div className="space-y-6">
                {/* Technical Tips */}
                <Card>
                    <CardHeader>
                        <CardTitle className="text-blue-600">Technical Preparation</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="space-y-3">
                            {preparation_tips?.technical_tips?.map((tip, index) => (
                                <div key={index} className="border-l-4 border-blue-500 pl-4 py-2">
                                    <div className="flex items-center justify-between mb-1">
                                        <span className="font-medium text-gray-900">{tip.tip}</span>
                                        <span className={`px-2 py-1 rounded text-xs font-medium ${getPriorityColor(tip.priority)}`}>
                                            {tip.priority}
                                        </span>
                                    </div>
                                    {tip.estimated_time && (
                                        <div className="text-sm text-gray-600">Time: {tip.estimated_time}</div>
                                    )}
                                    {tip.resources && tip.resources.length > 0 && (
                                        <div className="flex flex-wrap gap-1 mt-2">
                                            {tip.resources.map((resource, idx) => (
                                                <span key={idx} className="px-2 py-1 bg-gray-100 text-gray-700 rounded text-xs">
                                                    {resource}
                                                </span>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>
                    </CardContent>
                </Card>

                {/* Behavioral Tips */}
                <Card>
                    <CardHeader>
                        <CardTitle className="text-green-600">Behavioral Preparation</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="space-y-3">
                            {preparation_tips?.behavioral_tips?.map((tip, index) => (
                                <div key={index} className="border-l-4 border-green-500 pl-4 py-2">
                                    <div className="flex items-center justify-between mb-1">
                                        <span className="font-medium text-gray-900">{tip.tip}</span>
                                        <span className={`px-2 py-1 rounded text-xs font-medium ${getPriorityColor(tip.priority)}`}>
                                            {tip.priority}
                                        </span>
                                    </div>
                                    {tip.estimated_time && (
                                        <div className="text-sm text-gray-600">Time: {tip.estimated_time}</div>
                                    )}
                                </div>
                            ))}
                        </div>
                    </CardContent>
                </Card>

                {/* Study Plan */}
                {preparation_tips?.study_plan && (
                    <Card>
                        <CardHeader>
                            <CardTitle className="text-purple-600">Study Plan</CardTitle>
                        </CardHeader>
                        <CardContent>
                            <div className="space-y-4">
                                {Object.entries(preparation_tips.study_plan).map(([week, tasks]) => (
                                    <div key={week} className="border rounded p-4">
                                        <h4 className="font-medium text-gray-900 mb-2">{week}</h4>
                                        <ul className="space-y-1">
                                            {tasks.map((task, index) => (
                                                <li key={index} className="flex items-start text-sm text-gray-700">
                                                    <span className="text-purple-500 mr-2">•</span>
                                                    {task}
                                                </li>
                                            ))}
                                        </ul>
                                    </div>
                                ))}
                            </div>
                        </CardContent>
                    </Card>
                )}
            </div>
        );
    };

    const renderProgress = () => {
        const { progress_tracking } = analysisData || {};

        return (
            <div className="space-y-6">
                {/* Progress Metrics */}
                <Card>
                    <CardHeader>
                        <CardTitle>Progress Metrics</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            {progress_tracking?.preparation_metrics?.map((metric, index) => (
                                <div key={index} className="border rounded p-4">
                                    <div className="flex items-center justify-between mb-2">
                                        <h4 className="font-medium text-gray-900">{metric.metric_name}</h4>
                                        <span className={`px-2 py-1 rounded text-xs font-medium ${metric.trend === 'improving' ? 'text-green-600 bg-green-50' :
                                                metric.trend === 'declining' ? 'text-red-600 bg-red-50' :
                                                    'text-gray-600 bg-gray-50'
                                            }`}>
                                            {metric.trend}
                                        </span>
                                    </div>

                                    <div className="text-2xl font-bold text-blue-600 mb-1">
                                        {metric.current_value} {metric.unit}
                                    </div>

                                    <div className="text-sm text-gray-600 mb-2">
                                        Target: {metric.target_value} {metric.unit}
                                    </div>

                                    <ProgressIndicator
                                        progress={(metric.current_value / metric.target_value) * 100}
                                        className="mb-2"
                                    />

                                    <div className="text-xs text-gray-500">
                                        Last updated: {new Date(metric.last_updated).toLocaleDateString()}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </CardContent>
                </Card>

                {/* Milestones */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <Card>
                        <CardHeader>
                            <CardTitle className="text-green-600">Achieved Milestones</CardTitle>
                        </CardHeader>
                        <CardContent>
                            <ul className="space-y-2">
                                {progress_tracking?.milestones_achieved?.map((milestone, index) => (
                                    <li key={index} className="flex items-center text-green-700">
                                        <span className="text-green-500 mr-2">✓</span>
                                        {milestone}
                                    </li>
                                ))}
                            </ul>
                        </CardContent>
                    </Card>

                    <Card>
                        <CardHeader>
                            <CardTitle className="text-blue-600">Upcoming Milestones</CardTitle>
                        </CardHeader>
                        <CardContent>
                            <ul className="space-y-2">
                                {progress_tracking?.upcoming_milestones?.map((milestone, index) => (
                                    <li key={index} className="flex items-center text-blue-700">
                                        <span className="text-blue-500 mr-2">○</span>
                                        {milestone}
                                    </li>
                                ))}
                            </ul>
                        </CardContent>
                    </Card>
                </div>

                {/* Recommendations */}
                <Card>
                    <CardHeader>
                        <CardTitle>Recommendations</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <ul className="space-y-2">
                            {progress_tracking?.recommendations?.map((recommendation, index) => (
                                <li key={index} className="flex items-start">
                                    <span className="flex-shrink-0 w-6 h-6 bg-blue-100 text-blue-800 rounded-full flex items-center justify-center text-sm font-medium mr-3">
                                        {index + 1}
                                    </span>
                                    <span className="text-gray-700">{recommendation}</span>
                                </li>
                            ))}
                        </ul>
                    </CardContent>
                </Card>
            </div>
        );
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center p-8">
                <div className="text-center">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
                    <p className="text-gray-600">Analyzing your profile...</p>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="p-6 bg-red-50 border border-red-200 rounded-lg">
                <div className="flex items-center mb-2">
                    <span className="text-red-600 mr-2">⚠</span>
                    <h3 className="text-red-800 font-medium">Analysis Error</h3>
                </div>
                <p className="text-red-700 mb-4">{error}</p>
                <Button onClick={fetchAnalysisData} variant="outline" size="sm">
                    Retry Analysis
                </Button>
            </div>
        );
    }

    if (!analysisData) {
        return (
            <div className="p-6 text-center">
                <p className="text-gray-600 mb-4">No analysis data available</p>
                <Button onClick={fetchAnalysisData}>
                    Run Analysis
                </Button>
            </div>
        );
    }

    return (
        <div className="space-y-6">
            {/* Tab Navigation */}
            <div className="border-b border-gray-200">
                <nav className="-mb-px flex space-x-8">
                    {[
                        { id: 'overview', label: 'Overview' },
                        { id: 'skills', label: 'Skill Gaps' },
                        { id: 'focus', label: 'Focus Areas' },
                        { id: 'tips', label: 'Preparation Tips' },
                        { id: 'progress', label: 'Progress' }
                    ].map((tab) => (
                        <button
                            key={tab.id}
                            onClick={() => setActiveTab(tab.id as any)}
                            className={`py-2 px-1 border-b-2 font-medium text-sm ${activeTab === tab.id
                                    ? 'border-blue-500 text-blue-600'
                                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                                }`}
                        >
                            {tab.label}
                        </button>
                    ))}
                </nav>
            </div>

            {/* Tab Content */}
            <div>
                {activeTab === 'overview' && renderOverview()}
                {activeTab === 'skills' && renderSkillGaps()}
                {activeTab === 'focus' && renderFocusAreas()}
                {activeTab === 'tips' && renderPreparationTips()}
                {activeTab === 'progress' && renderProgress()}
            </div>

            {/* Refresh Button */}
            <div className="flex justify-center pt-4">
                <Button onClick={fetchAnalysisData} variant="outline">
                    Refresh Analysis
                </Button>
            </div>
        </div>
    );
};