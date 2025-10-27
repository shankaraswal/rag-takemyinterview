import { ReactNode } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Button } from '../ui/Button';
import {
    HomeIcon,
    UserIcon,
    FileTextIcon,
    HelpCircleIcon,
    SparklesIcon,
    MenuIcon,
    XIcon
} from 'lucide-react';
import { useState } from 'react';

interface LayoutProps {
    children: ReactNode;
}

export function Layout({ children }: LayoutProps) {
    const location = useLocation();
    const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

    const navigation = [
        { name: 'Home', href: '/', icon: HomeIcon },
        { name: 'Assessment', href: '/assessment', icon: UserIcon },
        { name: 'Documents', href: '/documents', icon: FileTextIcon },
        { name: 'Questions', href: '/questions', icon: HelpCircleIcon },
    ];

    const isActive = (href: string) => {
        if (href === '/') {
            return location.pathname === '/';
        }
        return location.pathname.startsWith(href);
    };

    return (
        <div className="min-h-screen bg-gray-50">
            <header className="bg-white shadow-sm border-b border-gray-200">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="flex justify-between items-center py-4">
                        {/* Logo */}
                        <Link to="/" className="flex items-center space-x-2">
                            <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
                                <SparklesIcon className="w-5 h-5 text-white" />
                            </div>
                            <span className="text-xl font-bold text-gray-900">
                                RAG Interview Prep
                            </span>
                        </Link>

                        {/* Desktop Navigation */}
                        <nav className="hidden md:flex space-x-1">
                            {navigation.map((item) => {
                                const Icon = item.icon;
                                return (
                                    <Link
                                        key={item.name}
                                        to={item.href}
                                        className={`flex items-center px-3 py-2 rounded-md text-sm font-medium transition-colors ${isActive(item.href)
                                            ? 'bg-blue-100 text-blue-700'
                                            : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                                            }`}
                                    >
                                        <Icon className="w-4 h-4 mr-2" />
                                        {item.name}
                                    </Link>
                                );
                            })}
                        </nav>

                        {/* Mobile menu button */}
                        <div className="md:hidden">
                            <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                            >
                                {mobileMenuOpen ? (
                                    <XIcon className="w-5 h-5" />
                                ) : (
                                    <MenuIcon className="w-5 h-5" />
                                )}
                            </Button>
                        </div>
                    </div>

                    {/* Mobile Navigation */}
                    {mobileMenuOpen && (
                        <div className="md:hidden border-t border-gray-200 py-4">
                            <nav className="space-y-1">
                                {navigation.map((item) => {
                                    const Icon = item.icon;
                                    return (
                                        <Link
                                            key={item.name}
                                            to={item.href}
                                            className={`flex items-center px-3 py-2 rounded-md text-base font-medium transition-colors ${isActive(item.href)
                                                ? 'bg-blue-100 text-blue-700'
                                                : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                                                }`}
                                            onClick={() => setMobileMenuOpen(false)}
                                        >
                                            <Icon className="w-5 h-5 mr-3" />
                                            {item.name}
                                        </Link>
                                    );
                                })}
                            </nav>
                        </div>
                    )}
                </div>
            </header>

            <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                {children}
            </main>

            <footer className="bg-white border-t border-gray-200 mt-auto">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
                        <div className="col-span-1 md:col-span-2">
                            <div className="flex items-center space-x-2 mb-4">
                                <div className="w-6 h-6 bg-blue-600 rounded-md flex items-center justify-center">
                                    <SparklesIcon className="w-4 h-4 text-white" />
                                </div>
                                <span className="text-lg font-bold text-gray-900">
                                    RAG Interview Prep
                                </span>
                            </div>
                            <p className="text-gray-600 mb-4">
                                AI-powered interview preparation platform that generates personalized
                                questions based on your profile and documents.
                            </p>
                            <p className="text-sm text-gray-500">
                                &copy; 2024 RAG Interview Preparation Application. All rights reserved.
                            </p>
                        </div>

                        <div>
                            <h3 className="text-sm font-semibold text-gray-900 mb-4">Platform</h3>
                            <ul className="space-y-2">
                                {navigation.map((item) => (
                                    <li key={item.name}>
                                        <Link
                                            to={item.href}
                                            className="text-sm text-gray-600 hover:text-gray-900"
                                        >
                                            {item.name}
                                        </Link>
                                    </li>
                                ))}
                            </ul>
                        </div>

                        <div>
                            <h3 className="text-sm font-semibold text-gray-900 mb-4">Features</h3>
                            <ul className="space-y-2 text-sm text-gray-600">
                                <li>Persona-based Assessment</li>
                                <li>Document Analysis</li>
                                <li>AI Question Generation</li>
                                <li>Multiple Export Formats</li>
                                <li>Privacy-First Design</li>
                            </ul>
                        </div>
                    </div>
                </div>
            </footer>
        </div>
    );
}