import React from 'react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';

interface ErrorFallbackProps {
    error?: Error;
    resetError?: () => void;
    title?: string;
    message?: string;
    showDetails?: boolean;
    actions?: Array<{
        label: string;
        onClick: () => void;
        variant?: 'primary' | 'secondary' | 'outline';
    }>;
}

export const ErrorFallback: React.FC<ErrorFallbackProps> = ({
    error,
    resetError,
    title = 'Something went wrong',
    message = 'An unexpected error occurred. Please try again.',
    showDetails = false,
    actions = [],
}) => {
    const defaultActions = [
        {
            label: 'Try Again',
            onClick: resetError || (() => window.location.reload()),
            variant: 'primary' as const,
        },
    ];

    const allActions = actions.length > 0 ? actions : defaultActions;

    return (
        <div className="flex items-center justify-center min-h-[400px] p-4">
            <Card className="max-w-md w-full p-6">
                <div className="text-center">
                    <div className="mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-red-100 mb-4">
                        <svg
                            className="h-6 w-6 text-red-600"
                            fill="none"
                            viewBox="0 0 24 24"
                            stroke="currentColor"
                        >
                            <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z"
                            />
                        </svg>
                    </div>

                    <h3 className="text-lg font-medium text-gray-900 mb-2">
                        {title}
                    </h3>

                    <p className="text-sm text-gray-500 mb-6">
                        {message}
                    </p>

                    <div className="space-y-3">
                        {allActions.map((action, index) => (
                            <Button
                                key={index}
                                onClick={action.onClick}
                                className="w-full"
                                variant={action.variant || 'primary'}
                            >
                                {action.label}
                            </Button>
                        ))}
                    </div>

                    {showDetails && error && (
                        <details className="mt-6 text-left">
                            <summary className="cursor-pointer text-sm text-gray-600 hover:text-gray-800">
                                Show Error Details
                            </summary>
                            <div className="mt-2 text-xs bg-gray-100 p-3 rounded">
                                <div className="font-medium text-gray-700 mb-1">
                                    {error.name}: {error.message}
                                </div>
                                {error.stack && (
                                    <pre className="text-gray-600 overflow-auto max-h-32">
                                        {error.stack}
                                    </pre>
                                )}
                            </div>
                        </details>
                    )}
                </div>
            </Card>
        </div>
    );
};

// Specific error fallbacks for different scenarios
export const NetworkErrorFallback: React.FC<{ onRetry?: () => void }> = ({ onRetry }) => (
    <ErrorFallback
        title="Connection Problem"
        message="Unable to connect to the server. Please check your internet connection and try again."
        actions={[
            {
                label: 'Retry',
                onClick: onRetry || (() => window.location.reload()),
                variant: 'primary',
            },
            {
                label: 'Work Offline',
                onClick: () => {
                    // Enable offline mode
                    localStorage.setItem('offlineMode', 'true');
                    window.location.reload();
                },
                variant: 'secondary',
            },
        ]}
    />
);

export const ValidationErrorFallback: React.FC<{
    errors: string[];
    onRetry?: () => void;
}> = ({ errors, onRetry }) => (
    <ErrorFallback
        title="Validation Error"
        message="Please correct the following issues:"
        actions={[
            {
                label: 'Try Again',
                onClick: onRetry || (() => window.history.back()),
                variant: 'primary',
            },
        ]}
    >
        <div className="mt-4 text-left">
            <ul className="text-sm text-red-600 space-y-1">
                {errors.map((error, index) => (
                    <li key={index} className="flex items-start">
                        <span className="mr-2">•</span>
                        <span>{error}</span>
                    </li>
                ))}
            </ul>
        </div>
    </ErrorFallback>
);

export const FileProcessingErrorFallback: React.FC<{
    fileName?: string;
    onRetry?: () => void;
    onSkip?: () => void;
}> = ({ fileName, onRetry, onSkip }) => (
    <ErrorFallback
        title="File Processing Error"
        message={`Unable to process ${fileName ? `"${fileName}"` : 'the uploaded file'}. The file may be corrupted or in an unsupported format.`}
        actions={[
            {
                label: 'Try Again',
                onClick: onRetry || (() => window.location.reload()),
                variant: 'primary',
            },
            ...(onSkip ? [{
                label: 'Skip This File',
                onClick: onSkip,
                variant: 'secondary' as const,
            }] : []),
            {
                label: 'Upload Different File',
                onClick: () => window.history.back(),
                variant: 'outline',
            },
        ]}
    />
);