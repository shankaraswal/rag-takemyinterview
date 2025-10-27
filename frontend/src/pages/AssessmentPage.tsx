import React, { useState, useCallback } from 'react';
import { AssessmentForm } from '../components/forms/AssessmentForm';
import { Card } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { CheckCircleIcon, ArrowRightIcon } from 'lucide-react';
import { CandidateProfile } from '../types';

export function AssessmentPage() {
    const [isCompleted, setIsCompleted] = useState(false);
    const [completedProfile, setCompletedProfile] = useState<CandidateProfile | null>(null);
    const [isSaving, setIsSaving] = useState(false);

    const handleComplete = useCallback(async (profile: CandidateProfile) => {
        setIsSaving(true);
        try {
            // In a real app, this would save to the backend
            console.log('Saving profile:', profile);

            // Simulate API call
            await new Promise(resolve => setTimeout(resolve, 1000));

            setCompletedProfile(profile);
            setIsCompleted(true);
        } catch (error) {
            console.error('Failed to save profile:', error);
        } finally {
            setIsSaving(false);
        }
    }, []);

    const handleSave = useCallback(async (partialProfile: Partial<CandidateProfile>) => {
        try {
            // Auto-save partial progress
            console.log('Auto-saving progress:', partialProfile);
            // In a real app, this would save to the backend or local storage
        } catch (error) {
            console.error('Failed to save progress:', error);
        }
    }, []);

    const handleStartOver = useCallback(() => {
        setIsCompleted(false);
        setCompletedProfile(null);
    }, []);

    const handleProceedToDocuments = useCallback(() => {
        window.location.href = '/documents';
    }, []);

    const handleProceedToQuestions = useCallback(() => {
        window.location.href = '/questions';
    }, []);

    if (isCompleted && completedProfile) {
        return (
            <div className="max-w-4xl mx-auto">
                <Card className="p-8 text-center">
                    <div className="mb-6">
                        <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
                            <CheckCircleIcon className="w-8 h-8 text-green-600" />
                        </div>
                        <h1 className="text-3xl font-bold text-gray-900 mb-2">
                            Assessment Complete!
                        </h1>
                        <p className="text-lg text-gray-600">
                            Your profile has been successfully created and saved.
                        </p>
                    </div>

                    <div className="bg-gray-50 rounded-lg p-6 mb-8">
                        <h2 className="text-xl font-semibold text-gray-900 mb-4">
                            Profile Summary
                        </h2>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-left">
                            <div>
                                <h3 className="font-medium text-gray-700">Name</h3>
                                <p className="text-gray-900">
                                    {completedProfile.personalInfo.firstName} {completedProfile.personalInfo.lastName}
                                </p>
                            </div>
                            <div>
                                <h3 className="font-medium text-gray-700">Target Role</h3>
                                <p className="text-gray-900">{completedProfile.targetRole.title}</p>
                            </div>
                            <div>
                                <h3 className="font-medium text-gray-700">Experience Level</h3>
                                <p className="text-gray-900 capitalize">
                                    {completedProfile.targetRole.level.replace('_', ' ')}
                                </p>
                            </div>
                            <div>
                                <h3 className="font-medium text-gray-700">Years of Experience</h3>
                                <p className="text-gray-900">{completedProfile.experience.totalYears} years</p>
                            </div>
                        </div>
                    </div>

                    <div className="space-y-4">
                        <h3 className="text-lg font-semibold text-gray-900">
                            What's Next?
                        </h3>

                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <Card className="p-4 text-left">
                                <h4 className="font-medium text-gray-900 mb-2">
                                    1. Upload Documents
                                </h4>
                                <p className="text-sm text-gray-600 mb-4">
                                    Upload your resume and other documents to enhance question generation.
                                </p>
                                <Button
                                    onClick={handleProceedToDocuments}
                                    className="w-full"
                                    variant="outline"
                                >
                                    Upload Documents
                                    <ArrowRightIcon className="w-4 h-4 ml-2" />
                                </Button>
                            </Card>

                            <Card className="p-4 text-left">
                                <h4 className="font-medium text-gray-900 mb-2">
                                    2. Generate Questions
                                </h4>
                                <p className="text-sm text-gray-600 mb-4">
                                    Start generating personalized interview questions based on your profile.
                                </p>
                                <Button
                                    onClick={handleProceedToQuestions}
                                    className="w-full"
                                >
                                    Generate Questions
                                    <ArrowRightIcon className="w-4 h-4 ml-2" />
                                </Button>
                            </Card>
                        </div>

                        <div className="pt-4 border-t border-gray-200">
                            <Button
                                variant="ghost"
                                onClick={handleStartOver}
                                className="text-gray-600"
                            >
                                Start Over
                            </Button>
                        </div>
                    </div>
                </Card>
            </div>
        );
    }

    return (
        <div className="max-w-6xl mx-auto">
            <AssessmentForm
                onComplete={handleComplete}
                onSave={handleSave}
                loading={isSaving}
            />
        </div>
    );
}