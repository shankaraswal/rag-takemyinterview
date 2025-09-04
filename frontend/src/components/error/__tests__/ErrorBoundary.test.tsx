import { describe, it, expect, beforeEach, vi, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import React from 'react';
import { ErrorBoundary, withErrorBoundary } from '../ErrorBoundary';

// Mock fetch
global.fetch = vi.fn();

// Mock localStorage
const localStorageMock = {
    getItem: vi.fn(),
    setItem: vi.fn(),
    removeItem: vi.fn(),
};
Object.defineProperty(window, 'localStorage', {
    value: localStorageMock,
});

// Mock console methods to avoid noise in tests
const originalConsole = { ...console };
beforeEach(() => {
    console.error = vi.fn();
    console.group = vi.fn();
    console.groupEnd = vi.fn();
    vi.clearAllMocks();
});

afterEach(() => {
    Object.assign(console, originalConsole);
});

// Component that throws an error
const ThrowError: React.FC<{ shouldThrow?: boolean; message?: string }> = ({
    shouldThrow = true,
    message = 'Test error'
}) => {
    if (shouldThrow) {
        throw new Error(message);
    }
    return <div>No error</div>;
};

describe('ErrorBoundary', () => {
    beforeEach(() => {
        vi.clearAllMocks();
        localStorageMock.getItem.mockReturnValue(null);
        (fetch as any).mockResolvedValue(new Response('{}', { status: 200 }));
    });

    it('should render children when there is no error', () => {
        render(
            <ErrorBoundary>
                <ThrowError shouldThrow={false} />
            </ErrorBoundary>
        );

        expect(screen.getByText('No error')).toBeInTheDocument();
    });

    it('should render error UI when child component throws', () => {
        render(
            <ErrorBoundary>
                <ThrowError message="Something went wrong" />
            </ErrorBoundary>
        );

        expect(screen.getByText('Something went wrong')).toBeInTheDocument();
        expect(screen.getByText('Try Again')).toBeInTheDocument();
        expect(screen.getByText('Continue Offline')).toBeInTheDocument();
        expect(screen.getByText('Reload Page')).toBeInTheDocument();
        expect(screen.getByText('Report Issue')).toBeInTheDocument();
    });

    it('should render custom fallback when provided', () => {
        const customFallback = <div>Custom error message</div>;

        render(
            <ErrorBoundary fallback={customFallback}>
                <ThrowError />
            </ErrorBoundary>
        );

        expect(screen.getByText('Custom error message')).toBeInTheDocument();
        expect(screen.queryByText('Something went wrong')).not.toBeInTheDocument();
    });

    it('should call onError callback when error occurs', () => {
        const onError = vi.fn();

        render(
            <ErrorBoundary onError={onError}>
                <ThrowError message="Callback test error" />
            </ErrorBoundary>
        );

        expect(onError).toHaveBeenCalledWith(
            expect.objectContaining({ message: 'Callback test error' }),
            expect.any(Object)
        );
    });

    it('should generate and display error ID', () => {
        render(
            <ErrorBoundary>
                <ThrowError />
            </ErrorBoundary>
        );

        const errorIdElement = screen.getByText(/Error ID:/);
        expect(errorIdElement).toBeInTheDocument();
        expect(errorIdElement.textContent).toMatch(/Error ID: error_\d+_\w+/);
    });

    it('should store error in localStorage for offline reporting', () => {
        render(
            <ErrorBoundary>
                <ThrowError message="Offline storage test" />
            </ErrorBoundary>
        );

        expect(localStorageMock.setItem).toHaveBeenCalledWith(
            'pendingErrorReports',
            expect.stringContaining('Offline storage test')
        );
    });

    it('should send error report to server in production', async () => {
        const originalEnv = process.env.NODE_ENV;
        process.env.NODE_ENV = 'production';

        render(
            <ErrorBoundary>
                <ThrowError message="Production error" />
            </ErrorBoundary>
        );

        await waitFor(() => {
            expect(fetch).toHaveBeenCalledWith('/api/v1/errors/report', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: expect.stringContaining('Production error'),
            });
        });

        process.env.NODE_ENV = originalEnv;
    });

    it('should reset error state when Try Again is clicked', () => {
        const { rerender } = render(
            <ErrorBoundary>
                <ThrowError />
            </ErrorBoundary>
        );

        expect(screen.getByText('Something went wrong')).toBeInTheDocument();

        fireEvent.click(screen.getByText('Try Again'));

        // Rerender with non-throwing component
        rerender(
            <ErrorBoundary>
                <ThrowError shouldThrow={false} />
            </ErrorBoundary>
        );

        expect(screen.getByText('No error')).toBeInTheDocument();
    });

    it('should enable offline mode when Continue Offline is clicked', () => {
        render(
            <ErrorBoundary>
                <ThrowError />
            </ErrorBoundary>
        );

        fireEvent.click(screen.getByText('Continue Offline'));

        expect(localStorageMock.setItem).toHaveBeenCalledWith('offlineMode', 'true');
    });

    it('should reload page when Reload Page is clicked', () => {
        const originalReload = window.location.reload;
        window.location.reload = vi.fn();

        render(
            <ErrorBoundary>
                <ThrowError />
            </ErrorBoundary>
        );

        fireEvent.click(screen.getByText('Reload Page'));

        expect(window.location.reload).toHaveBeenCalled();

        window.location.reload = originalReload;
    });

    it('should open email client when Report Issue is clicked', () => {
        const originalOpen = window.open;
        window.open = vi.fn();

        render(
            <ErrorBoundary>
                <ThrowError message="Report test error" />
            </ErrorBoundary>
        );

        fireEvent.click(screen.getByText('Report Issue'));

        expect(window.open).toHaveBeenCalledWith(
            expect.stringContaining('mailto:support@example.com')
        );
        expect(window.open).toHaveBeenCalledWith(
            expect.stringContaining('Report test error')
        );

        window.open = originalOpen;
    });

    it('should show error details in development mode', () => {
        const originalEnv = process.env.NODE_ENV;
        process.env.NODE_ENV = 'development';

        render(
            <ErrorBoundary>
                <ThrowError message="Development error" />
            </ErrorBoundary>
        );

        const detailsElement = screen.getByText('Show Error Details (Development)');
        expect(detailsElement).toBeInTheDocument();

        fireEvent.click(detailsElement);

        expect(screen.getByText(/Error: Development error/)).toBeInTheDocument();

        process.env.NODE_ENV = originalEnv;
    });

    it('should not show error details in production mode', () => {
        const originalEnv = process.env.NODE_ENV;
        process.env.NODE_ENV = 'production';

        render(
            <ErrorBoundary>
                <ThrowError />
            </ErrorBoundary>
        );

        expect(screen.queryByText('Show Error Details')).not.toBeInTheDocument();

        process.env.NODE_ENV = originalEnv;
    });

    it('should reset on props change when resetOnPropsChange is true', () => {
        const { rerender } = render(
            <ErrorBoundary resetOnPropsChange resetKeys={['key1']}>
                <ThrowError />
            </ErrorBoundary>
        );

        expect(screen.getByText('Something went wrong')).toBeInTheDocument();

        // Change resetKeys to trigger reset
        rerender(
            <ErrorBoundary resetOnPropsChange resetKeys={['key2']}>
                <ThrowError shouldThrow={false} />
            </ErrorBoundary>
        );

        expect(screen.getByText('No error')).toBeInTheDocument();
    });

    it('should clear problematic cache when graceful degradation is triggered', () => {
        // Mock cache items
        localStorageMock.getItem
            .mockReturnValueOnce('cached-questions')
            .mockReturnValueOnce('cached-documents')
            .mockReturnValueOnce('cached-profile')
            .mockReturnValueOnce('temp-data');

        render(
            <ErrorBoundary>
                <ThrowError />
            </ErrorBoundary>
        );

        fireEvent.click(screen.getByText('Continue Offline'));

        expect(localStorageMock.removeItem).toHaveBeenCalledWith('questionCache');
        expect(localStorageMock.removeItem).toHaveBeenCalledWith('documentCache');
        expect(localStorageMock.removeItem).toHaveBeenCalledWith('profileCache');
        expect(localStorageMock.removeItem).toHaveBeenCalledWith('tempData');
    });

    it('should handle errors in error reporting gracefully', async () => {
        (fetch as any).mockRejectedValue(new Error('Network error'));

        render(
            <ErrorBoundary>
                <ThrowError message="Error reporting test" />
            </ErrorBoundary>
        );

        // Should still render error UI even if reporting fails
        expect(screen.getByText('Something went wrong')).toBeInTheDocument();

        // Should store error locally when reporting fails
        expect(localStorageMock.setItem).toHaveBeenCalledWith(
            'pendingErrorReports',
            expect.stringContaining('Error reporting test')
        );
    });

    it('should limit stored errors to prevent storage bloat', () => {
        // Mock existing errors (10 items)
        const existingErrors = Array.from({ length: 10 }, (_, i) => ({
            eventId: `error_${i}`,
            message: `Error ${i}`,
        }));
        localStorageMock.getItem.mockReturnValue(JSON.stringify(existingErrors));

        render(
            <ErrorBoundary>
                <ThrowError message="New error" />
            </ErrorBoundary>
        );

        const setItemCall = localStorageMock.setItem.mock.calls.find(
            call => call[0] === 'pendingErrorReports'
        );
        const storedErrors = JSON.parse(setItemCall![1]);
        expect(storedErrors).toHaveLength(10); // Should keep only last 10
    });
});

describe('withErrorBoundary HOC', () => {
    it('should wrap component with error boundary', () => {
        const TestComponent: React.FC<{ shouldThrow?: boolean }> = ({ shouldThrow }) => {
            if (shouldThrow) throw new Error('HOC test error');
            return <div>HOC test component</div>;
        };

        const WrappedComponent = withErrorBoundary(TestComponent);

        render(<WrappedComponent shouldThrow={false} />);
        expect(screen.getByText('HOC test component')).toBeInTheDocument();

        const { rerender } = render(<WrappedComponent shouldThrow={true} />);
        expect(screen.getByText('Something went wrong')).toBeInTheDocument();
    });

    it('should pass error boundary props to HOC', () => {
        const TestComponent: React.FC = () => {
            throw new Error('HOC props test');
        };

        const onError = vi.fn();
        const WrappedComponent = withErrorBoundary(TestComponent, { onError });

        render(<WrappedComponent />);

        expect(onError).toHaveBeenCalledWith(
            expect.objectContaining({ message: 'HOC props test' }),
            expect.any(Object)
        );
    });

    it('should set correct display name for wrapped component', () => {
        const TestComponent: React.FC = () => <div>Test</div>;
        TestComponent.displayName = 'TestComponent';

        const WrappedComponent = withErrorBoundary(TestComponent);

        expect(WrappedComponent.displayName).toBe('withErrorBoundary(TestComponent)');
    });
});