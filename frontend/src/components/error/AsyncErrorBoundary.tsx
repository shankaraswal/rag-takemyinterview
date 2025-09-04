import React, { Component, ReactNode } from 'react';
import { ErrorBoundary } from './ErrorBoundary';

interface Props {
    children: ReactNode;
    fallback?: ReactNode;
    onError?: (error: Error) => void;
}

interface State {
    asyncError: Error | null;
}

/**
 * Error boundary that can catch async errors from promises and event handlers
 */
export class AsyncErrorBoundary extends Component<Props, State> {
    constructor(props: Props) {
        super(props);
        this.state = { asyncError: null };
    }

    componentDidMount() {
        // Listen for unhandled promise rejections
        window.addEventListener('unhandledrejection', this.handleUnhandledRejection);

        // Listen for general errors
        window.addEventListener('error', this.handleError);
    }

    componentWillUnmount() {
        window.removeEventListener('unhandledrejection', this.handleUnhandledRejection);
        window.removeEventListener('error', this.handleError);
    }

    componentDidUpdate(prevProps: Props, prevState: State) {
        // If we caught an async error, throw it so ErrorBoundary can catch it
        if (this.state.asyncError && !prevState.asyncError) {
            throw this.state.asyncError;
        }
    }

    private handleUnhandledRejection = (event: PromiseRejectionEvent) => {
        const error = event.reason instanceof Error
            ? event.reason
            : new Error(String(event.reason));

        this.captureAsyncError(error);
        event.preventDefault(); // Prevent console error
    };

    private handleError = (event: ErrorEvent) => {
        const error = event.error || new Error(event.message);
        this.captureAsyncError(error);
    };

    private captureAsyncError = (error: Error) => {
        // Call custom error handler if provided
        this.props.onError?.(error);

        // Set the error in state, which will cause a re-render and throw in componentDidUpdate
        this.setState({ asyncError: error });
    };

    render() {
        return (
            <ErrorBoundary fallback={this.props.fallback}>
                {this.props.children}
            </ErrorBoundary>
        );
    }
}

// Hook for manually reporting async errors
export const useAsyncError = () => {
    const [, setError] = React.useState();

    return React.useCallback((error: Error) => {
        setError(() => {
            throw error;
        });
    }, []);
};

// Utility function to wrap async functions with error handling
export function withAsyncErrorHandling<T extends any[], R>(
    asyncFn: (...args: T) => Promise<R>,
    onError?: (error: Error) => void
) {
    return async (...args: T): Promise<R | undefined> => {
        try {
            return await asyncFn(...args);
        } catch (error) {
            const errorObj = error instanceof Error ? error : new Error(String(error));

            if (onError) {
                onError(errorObj);
            } else {
                // Dispatch a custom event that AsyncErrorBoundary can catch
                window.dispatchEvent(new CustomEvent('asyncError', { detail: errorObj }));
            }

            return undefined;
        }
    };
}