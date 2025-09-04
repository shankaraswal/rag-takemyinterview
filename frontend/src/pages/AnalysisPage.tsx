import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { AnalysisDashboard } from '../components/analysis/AnalysisDashboard';
import { Button } from '../components/ui/Button';

interface Profile {
    id: string;
    personal_info: {
        first_name: string;
        last_name: string;
        email: string;
    };
    target_role: {
        title: string;
        level: string;
    };
}

export const AnalysisPage: React.FC = () => {
    const { profileId } = useParams<{ profileId: string }>();
    const navigate = useNavigate();
    const [profile, setProfile] = useState<Profile | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        const fetchProfile = async () => {
            if (!profileId) {
                setError('No profile ID provided');
                setLoading(false);
                return;
            }

            try {
                const response = await fetch(`/api/v1/profiles/${profileId}`);

                if (!response.ok) {
                    throw new Error('Failed to fetch profile');
                }

                const result = await response.json();
                setProfile(result.data);
            } catch (err) {
                setError(err instanceof Error ? err.message : 'An error occurred');
            } finally {
                setLoading(false);
            }
        };

        fetchProfile();
    }, [profileId]);

    const handleAnalysisUpdate = (analysisData: any) => {
        // Handle analysis data updates if needed
        console.log('Analysis updated:', analysisData);
    };

    if (loading) {
        return (
            <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <div className="text-center">
                    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
                    <p className="text-gray-600">Loading profile...</p>
                </div>
            </div>
        );
    }

    if (error || !profile) {
        return (
            <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <div className="text-center max-w-md mx-auto p-6">
                    <div className="text-red-600 text-6xl mb-4">⚠</div>
                    <h1 className="text-2xl font-bold text-gray-900 mb-2">Profile Not Found</h1>
                    <p className="text-gray-600 mb-6">
                        {error || 'The requested profile could not be found.'}
                    </p>
                    <div className="space-x-4">
                        <Button onClick={() => navigate('/')} variant="outline">
                            Go Home
                        </Button>
                        <Button onClick={() => navigate('/profiles')}>
                            View Profiles
                        </Button>
                    </div>
                </div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-gray-50">
            {/* Header */}
            <div className="bg-white shadow">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="flex items-center justify-between py-6">
                        <div className="flex items-center">
                            <button
                                onClick={() => navigate(-1)}
                                className="mr-4 p-2 text-gray-400 hover:text-gray-600"
                            >
                                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
                                </svg>
                            </button>
                            <div>
                                <h1 className="text-2xl font-bold text-gray-900">
                                    Profile Analysis
                                </h1>
                                <p className="text-gray-600">
                                    {profile.personal_info.first_name} {profile.personal_info.last_name} • {profile.target_role.title}
                                </p>
                            </div>
                        </div>

                        <div className="flex items-center space-x-4">
                            <Button
                                onClick={() => navigate(`/profiles/${profileId}`)}
                                variant="outline"
                            >
                                View Profile
                            </Button>
                            <Button
                                onClick={() => navigate(`/questions/${profileId}`)}
                            >
                                Generate Questions
                            </Button>
                        </div>
                    </div>
                </div>
            </div>

            {/* Main Content */}
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                <AnalysisDashboard
                    profileId={profileId!}
                    onAnalysisUpdate={handleAnalysisUpdate}
                />
            </div>
        </div>
    );
};