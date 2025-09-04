import React, { Component, ErrorInfo, ReactNode } from 'react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';

interface Props {
    children: ReactNode;
    fallback?: ReactNode;
    onError?: (error: Error, errorInfo: ErrorInfo) => void;
    resetOnPropsChange?: boolean;
    resetKeys?: Array<string | number>;
}

interface State {
    hasError: boolean;
    error: Error | null;
    errorInfo: ErrorInfo | null;
    eventId: string | null;
}

export class ErrorBoundary extends Component<Props, State> {
    private resetTimeoutId: number | null = null;

    constructor(props: Props) {
        super(props);
        this.state = {
            hasError: false,
            error: null,
            errorInfo: null,
            eventId: null,
        };
    }

    static getDerivedStateFromError(error: Error): Partial<State> {
        return {
            hasError: true,
            error,
        };
    }

    componentDidCatch(error: Error, errorInfo: ErrorInfo) {
        const eventId = this.logErrorToService(error, errorInfo);

        this.setState({
            errorInfo,
            eventId,
        });

        // Call custom error handler if provided
        this.props.onError?.(error, errorInfo);
    }

    componentDidUpdate(prevProps: Props) {
        const { resetOnPropsChange, resetKeys } = this.props;
        const { hasError } = this.state;

        if (hasError && prevProps.resetKeys !== resetKeys) {
            if (resetOnPropsChange) {
                this.resetErrorBoundary();
            }
        }
    }

    private logErrorToService = (error: Error, errorInfo: ErrorInfo): string => {
        const eventId = `error_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

        const errorReport = {
            eventId,
            message: error.message,
            stack: error.stack,
            componentStack: errorInfo.componentStack,
            timestamp: new Date().toISOString(),
            userAgent: navigator.userAgent,
            url: window.location.href,
            userId: this.getUserId(),
        };

        // Log to console in development
        if (process.env.NODE_ENV === 'development') {
            console.group('🚨 Error Boundary Caught Error');
            console.error('Error:', error);
            console.error('Error Info:', errorInfo);
            console.error('Full Report:', errorReport);
            console.groupEnd();
        }

        // Store in localStorage for offline reporting
        this.storeErrorForReporting(errorReport);

        // Send to error reporting service (if available)
        this.sendErrorReport(errorReport);

        return eventId;
    };

    private getUserId = (): string | null => {
        // Try to get user ID from various sources
        try {
            const sessionData = localStorage.getItem('session');
            if (sessionData) {
                const session = JSON.parse(sessionData);
                return session.userId || session.id || null;
            }
        } catch {
            // Ignore parsing errors
        }
        return null;
    };

    private storeErrorForReporting = (errorReport: any) => {
        try {
            const existingErrors = JSON.parse(localStorage.getItem('pendingErrorReports') || '[]');
            existingErrors.push(errorReport);

            // Keep only last 10 errors to prevent storage bloat
            const recentErrors = existingErrors.slice(-10);
            localStorage.setItem('pendingErrorReports', JSON.stringify(recentErrors));
        } catch {
            // Ignore storage errors
        }
    };

    private sendErrorReport = async (errorReport: any) => {
        try {
            // Only send in production or if explicitly enabled
            if (process.env.NODE_ENV === 'production' || process.env.REACT_APP_ENABLE_ERROR_REPORTING === 'true') {
                await fetch('/api/v1/errors/report', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(errorReport),
                });
            }
        } catch {
            // Silently fail - error reporting shouldn't break the app
        }
    };

    private resetErrorBoundary = () => {
        if (this.resetTimeoutId) {
            clearTimeout(this.resetTimeoutId);
        }

        this.resetTimeoutId = window.setTimeout(() => {
            this.setState({
                hasError: false,
                error: null,
                errorInfo: null,
                eventId: null,
            });
        }, 100);
    };

    private handleGracefulDegradation = () => {
        // Enable offline mode for better user experience
        localStorage.setItem('offlineMode', 'true');

        // Clear any problematic cached data
        this.clearProblematicCache();

        // Reset to a safe state
        this.resetErrorBoundary();
    };

    private clearProblematicCache = () => {
        try {
            // Clear specific cache items that might be causing issues
            const keysToCheck = [
                'questionCache',
                'documentCache',
                'profileCache',
                'tempData'
            ];

            keysToCheck.forEach(key => {
                if (localStorage.getItem(key)) {
                    localStorage.removeItem(key);
                }
            });
        } catch {
            // Ignore cache clearing errors
        }
    };

    private handleRetry = () => {
        this.resetErrorBoundary();
    };

    private handleReload = () => {
        window.location.reload();
    };

    private handleReportIssue = () => {
        const { error, eventId } = this.state;
        const subject = encodeURIComponent(`Error Report: ${error?.message || 'Unknown Error'}`);
        const body = encodeURIComponent(`
Error ID: ${eventId}
Error Message: ${error?.message}
URL: ${window.location.href}
Timestamp: ${new Date().toISOString()}

Please describe what you were doing when this error occurred:
[Your description here]
    `.trim());

        window.open(`mailto:support@example.com?subject=${subject}&body=${body}`);
    };

    render() {
        if (this.state.hasError) {
            if (this.props.fallback) {
                return this.props.fallback;
            }

            return (
                <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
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
                                Something went wrong
                            </h3>

                            <p className="text-sm text-gray-500 mb-6">
                                We're sorry, but something unexpected happened. The error has been logged and we'll look into it.
                            </p>

                            {this.state.eventId && (
                                <p className="text-xs text-gray-400 mb-4 font-mono">
                                    Error ID: {this.state.eventId}
                                </p>
                            )}

                            <div className="space-y-3">
                                <Button
                                    onClick={this.handleRetry}
                                    className="w-full"
                                    variant="primary"
                                >
                                    Try Again
                                </Button>

                                <Button
                                    onClick={this.handleGracefulDegradation}
                                    className="w-full"
                                    variant="secondary"
                                >
                                    Continue Offline
                                </Button>

                                <Button
                                    onClick={this.handleReload}
                                    className="w-full"
                                    variant="outline"
                                >
                                    Reload Page
                                </Button>

                                <Button
                                    onClick={this.handleReportIssue}
                                    className="w-full"
                                    variant="outline"
                                >
                                    Report Issue
                                </Button>
                            </div>

                            {process.env.NODE_ENV === 'development' && this.state.error && (
                                <details className="mt-6 text-left">
                                    <summary className="cursor-pointer text-sm text-gray-600 hover:text-gray-800">
                                        Show Error Details (Development)
                                    </summary>
                                    <pre className="mt-2 text-xs bg-gray-100 p-3 rounded overflow-auto max-h-40">
                                        {this.state.error.stack}
                                    </pre>
                                </details>
                            )}
                        </div>
                    </Card>
                </div>
            );
        }

        return this.props.children;
    }
}

// Higher-order component for easier usage
export function withErrorBoundary<P extends object>(
    Component: React.ComponentType<P>,
    errorBoundaryProps?: Omit<Props, 'children'>
) {
    const WrappedComponent = (props: P) => (
        <ErrorBoundary {...errorBoundaryProps}>
            <Component {...props} />
        </ErrorBoundary>
    );

    WrappedComponent.displayName = `withErrorBoundary(${Component.displayName || Component.name})`;

    return WrappedComponent;
}