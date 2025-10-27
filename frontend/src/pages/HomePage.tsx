import { Link } from 'react-router-dom';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import {
    UserIcon,
    FileTextIcon,
    HelpCircleIcon,
    SparklesIcon,
    CheckCircleIcon,
    ArrowRightIcon,
    ClockIcon,
    ShieldCheckIcon,
    CpuIcon
} from 'lucide-react';

export function HomePage() {
    return (
        <div className="max-w-7xl mx-auto">
            {/* Hero Section */}
            <div className="text-center mb-16">
                <div className="mb-8">
                    <div className="inline-flex items-center justify-center w-16 h-16 bg-blue-100 rounded-full mb-6">
                        <SparklesIcon className="w-8 h-8 text-blue-600" />
                    </div>
                    <h1 className="text-5xl font-bold text-gray-900 mb-6">
                        AI-Powered Interview Preparation
                    </h1>
                    <p className="text-xl text-gray-600 max-w-3xl mx-auto mb-8">
                        Generate personalized interview questions based on your resume and profile using
                        advanced RAG (Retrieval-Augmented Generation) technology. Get ready for your dream job
                        with questions tailored to your experience and target role.
                    </p>
                </div>

                <div className="flex flex-col sm:flex-row gap-4 justify-center mb-12">
                    <Link to="/assessment">
                        <Button size="lg" className="px-8 py-3">
                            Start Your Assessment
                            <ArrowRightIcon className="w-5 h-5 ml-2" />
                        </Button>
                    </Link>
                    <Link to="/documents">
                        <Button variant="outline" size="lg" className="px-8 py-3">
                            Upload Documents
                        </Button>
                    </Link>
                </div>

                {/* Stats */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-2xl mx-auto">
                    <div className="text-center">
                        <div className="text-3xl font-bold text-blue-600">7+</div>
                        <div className="text-sm text-gray-600">Question Categories</div>
                    </div>
                    <div className="text-center">
                        <div className="text-3xl font-bold text-green-600">100%</div>
                        <div className="text-sm text-gray-600">Personalized</div>
                    </div>
                    <div className="text-center">
                        <div className="text-3xl font-bold text-purple-600">AI</div>
                        <div className="text-sm text-gray-600">Powered</div>
                    </div>
                </div>
            </div>

            {/* How It Works */}
            <div className="mb-16">
                <h2 className="text-3xl font-bold text-center text-gray-900 mb-12">
                    How It Works
                </h2>

                <div className="grid md:grid-cols-3 gap-8">
                    <Card className="p-8 text-center hover:shadow-lg transition-shadow">
                        <div className="w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-6">
                            <UserIcon className="w-8 h-8 text-blue-600" />
                        </div>
                        <h3 className="text-xl font-semibold mb-4">1. Complete Assessment</h3>
                        <p className="text-gray-600 mb-6">
                            Fill out a comprehensive profile assessment with persona-based forms.
                            Tell us about your background, experience, and target role.
                        </p>
                        <Link to="/assessment">
                            <Button variant="outline" size="sm">
                                Start Assessment
                            </Button>
                        </Link>
                    </Card>

                    <Card className="p-8 text-center hover:shadow-lg transition-shadow">
                        <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
                            <FileTextIcon className="w-8 h-8 text-green-600" />
                        </div>
                        <h3 className="text-xl font-semibold mb-4">2. Upload Documents</h3>
                        <p className="text-gray-600 mb-6">
                            Upload your resume, cover letters, portfolios, and other relevant documents.
                            Our AI will analyze and extract key information.
                        </p>
                        <Link to="/documents">
                            <Button variant="outline" size="sm">
                                Upload Files
                            </Button>
                        </Link>
                    </Card>

                    <Card className="p-8 text-center hover:shadow-lg transition-shadow">
                        <div className="w-16 h-16 bg-purple-100 rounded-full flex items-center justify-center mx-auto mb-6">
                            <HelpCircleIcon className="w-8 h-8 text-purple-600" />
                        </div>
                        <h3 className="text-xl font-semibold mb-4">3. Get Questions</h3>
                        <p className="text-gray-600 mb-6">
                            Receive personalized interview questions across multiple categories,
                            tailored to your experience level and target role.
                        </p>
                        <Link to="/questions">
                            <Button variant="outline" size="sm">
                                View Questions
                            </Button>
                        </Link>
                    </Card>
                </div>
            </div>

            {/* Features */}
            <div className="mb-16">
                <h2 className="text-3xl font-bold text-center text-gray-900 mb-12">
                    Why Choose Our Platform?
                </h2>

                <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
                    <div className="text-center">
                        <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center mx-auto mb-4">
                            <CpuIcon className="w-6 h-6 text-blue-600" />
                        </div>
                        <h4 className="font-semibold text-gray-900 mb-2">AI-Powered</h4>
                        <p className="text-sm text-gray-600">
                            Advanced RAG technology analyzes your documents and generates relevant questions
                        </p>
                    </div>

                    <div className="text-center">
                        <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center mx-auto mb-4">
                            <ShieldCheckIcon className="w-6 h-6 text-green-600" />
                        </div>
                        <h4 className="font-semibold text-gray-900 mb-2">Privacy First</h4>
                        <p className="text-sm text-gray-600">
                            Your data stays secure with local processing and privacy-focused design
                        </p>
                    </div>

                    <div className="text-center">
                        <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center mx-auto mb-4">
                            <ClockIcon className="w-6 h-6 text-purple-600" />
                        </div>
                        <h4 className="font-semibold text-gray-900 mb-2">Time Efficient</h4>
                        <p className="text-sm text-gray-600">
                            Get comprehensive interview prep in minutes, not hours
                        </p>
                    </div>

                    <div className="text-center">
                        <div className="w-12 h-12 bg-orange-100 rounded-lg flex items-center justify-center mx-auto mb-4">
                            <CheckCircleIcon className="w-6 h-6 text-orange-600" />
                        </div>
                        <h4 className="font-semibold text-gray-900 mb-2">Comprehensive</h4>
                        <p className="text-sm text-gray-600">
                            Covers technical, behavioral, and role-specific interview areas
                        </p>
                    </div>
                </div>
            </div>

            {/* Question Categories Preview */}
            <div className="mb-16">
                <h2 className="text-3xl font-bold text-center text-gray-900 mb-12">
                    Question Categories
                </h2>

                <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-4">
                    {[
                        'Technical Knowledge',
                        'Problem Solving',
                        'System Design',
                        'Behavioral',
                        'Experience Based',
                        'Situational',
                        'Company Specific'
                    ].map((category) => (
                        <div key={category} className="bg-gray-50 rounded-lg p-4 text-center">
                            <div className="text-sm font-medium text-gray-900 mb-1">
                                {category}
                            </div>
                            <div className="text-xs text-gray-600">
                                Tailored questions
                            </div>
                        </div>
                    ))}
                </div>
            </div>

            {/* CTA Section */}
            <Card className="p-12 text-center bg-gradient-to-r from-blue-50 to-purple-50 border-blue-200">
                <h2 className="text-3xl font-bold text-gray-900 mb-4">
                    Ready to Ace Your Next Interview?
                </h2>
                <p className="text-lg text-gray-600 mb-8 max-w-2xl mx-auto">
                    Join thousands of professionals who have improved their interview performance
                    with our AI-powered preparation platform.
                </p>
                <div className="flex flex-col sm:flex-row gap-4 justify-center">
                    <Link to="/assessment">
                        <Button size="lg" className="px-8 py-3">
                            Get Started Now
                            <ArrowRightIcon className="w-5 h-5 ml-2" />
                        </Button>
                    </Link>
                    <Link to="/documents">
                        <Button variant="outline" size="lg" className="px-8 py-3">
                            Upload Your Resume
                        </Button>
                    </Link>
                </div>
            </Card>
        </div>
    );
}