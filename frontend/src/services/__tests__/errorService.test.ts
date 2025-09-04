import { describe, it, expect, beforeEach, vi, afterEach } from 'vitest';
import {
    errorClassificationService,
    classifyError,
    ErrorCategory,
    ErrorSeverity,
    errorReportingService
} from '../errorService';

// Mock fetch
global.fetch = vi.fn();

// Mock localStorage
const localStorageMock = {
    getItem: vi.fn(),
    setItem: vi.fn(),
    removeItem: vi.fn(),
    clear: vi.fn(),
};
Object.defineProperty(window, 'localStorage', {
    value: localStorageMock,
});

// Mock navigator
Object.defineProperty(window, 'navigator', {
    value: {
        onLine: true,
        userAgent: 'test-agent',
    },
});

describe('ErrorClassificationService', () => {
    beforeEach(() => {
        vi.clearAllMocks();
    });

    describe('classifyError', () => {
        it('should classify network errors correctly', () => {
            const networkError = new TypeError('Failed to fetch');
            const classified = classifyError(networkError);

            expect(classified.category).toBe(ErrorCategory.NETWORK_ERROR);
            expect(classified.severity).toBe(ErrorSeverity.MEDIUM);
            expect(classified.code).toBe('FETCH_ERROR');
            expect(classified.userMessage).toContain('Failed to load data');
        });

        it('should classify validation errors correctly', () => {
            const validationError = new Error('Validation failed: email is required');
            const classified = classifyError(validationError);

            expect(classified.category).toBe(ErrorCategory.VALIDATION);
            expect(classified.severity).toBe(ErrorSeverity.LOW);
            expect(classified.code).toBe('VALIDATION_FAILED');
            expect(classified.userMessage).toContain('check your input');
        });

        it('should classify API errors with status codes', () => {
            const apiError = {
                success: false,
                error: 'Unauthorized',
                message: 'Authentication required',
                details: { status_code: 401 }
            };
            const classified = classifyError(apiError);

            expect(classified.category).toBe(ErrorCategory.AUTHENTICATION);
            expect(classified.severity).toBe(ErrorSeverity.MEDIUM);
            expect(classified.code).toBe('UNAUTHORIZED');
        });

        it('should classify rate limit errors with retry delay', () => {
            const rateLimitError = {
                success: false,
                error: 'Rate limit exceeded',
                message: 'Too many requests',
                details: { status_code: 429 },
                retryAfter: 60
            };
            const classified = classifyError(rateLimitError);

            expect(classified.category).toBe(ErrorCategory.RATE_LIMIT);
            expect(classified.retryAfter).toBe(60);
        });

        it('should provide recovery suggestions', () => {
            const fileError = new Error('File size too large');
            const classified = classifyError(fileError);

            expect(classified.recoverySuggestions).toEqual(
                expect.arrayContaining([
                    expect.stringContaining('Compress your file')
                ])
            );
        });

        it('should include technical details in development', () => {
            const originalEnv = process.env.NODE_ENV;
            process.env.NODE_ENV = 'development';

            const error = new Error('Test error');
            const classified = classifyError(error);

            expect(classified.technicalDetails).toBeDefined();

            process.env.NODE_ENV = originalEnv;
        });

        it('should not include technical details in production', () => {
            const originalEnv = process.env.NODE_ENV;
            process.env.NODE_ENV = 'production';

            const error = new Error('Test error');
            const classified = classifyError(error);

            expect(classified.technicalDetails).toBeUndefined();

            process.env.NODE_ENV = originalEnv;
        });
    });
});

describe('ErrorReportingService', () => {
    beforeEach(() => {
        vi.clearAllMocks();
        localStorageMock.getItem.mockReturnValue(null);
    });

    afterEach(() => {
        vi.restoreAllMocks();
    });

    it('should send error reports when online', async () => {
        const mockFetch = vi.mocked(fetch);
        mockFetch.mockResolvedValueOnce(new Response('{}', { status: 200 }));

        const error = new Error('Test error');
        const classified = classifyError(error);

        await errorReportingService.reportError(classified);

        expect(mockFetch).toHaveBeenCalledWith('/api/v1/errors/report', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: expect.stringContaining('Test error'),
        });
    });

    it('should store error reports for later when offline', async () => {
        // Mock offline state
        Object.defineProperty(window.navigator, 'onLine', {
            value: false,
            configurable: true,
        });

        const error = new Error('Test error');
        const classified = classifyError(error);

        await errorReportingService.reportError(classified);

        expect(localStorageMock.setItem).toHaveBeenCalledWith(
            'pendingErrorReports',
            expect.stringContaining('Test error')
        );
    });

    it('should store error reports when sending fails', async () => {
        const mockFetch = vi.mocked(fetch);
        mockFetch.mockRejectedValueOnce(new Error('Network error'));

        const error = new Error('Test error');
        const classified = classifyError(error);

        await errorReportingService.reportError(classified);

        expect(localStorageMock.setItem).toHaveBeenCalledWith(
            'pendingErrorReports',
            expect.stringContaining('Test error')
        );
    });

    it('should send pending reports when coming online', async () => {
        const mockFetch = vi.mocked(fetch);
        mockFetch.mockResolvedValue(new Response('{}', { status: 200 }));

        // Mock pending reports
        localStorageMock.getItem.mockReturnValue(JSON.stringify([
            {
                category: 'system_error',
                message: 'Pending error',
                timestamp: new Date().toISOString(),
            }
        ]));

        // Simulate coming online
        const onlineEvent = new Event('online');
        window.dispatchEvent(onlineEvent);

        // Wait for async operations
        await new Promise(resolve => setTimeout(resolve, 0));

        expect(mockFetch).toHaveBeenCalled();
        expect(localStorageMock.removeItem).toHaveBeenCalledWith('pendingErrorReports');
    });

    it('should limit stored error reports to prevent storage bloat', async () => {
        // Mock offline state
        Object.defineProperty(window.navigator, 'onLine', {
            value: false,
            configurable: true,
        });

        // Mock existing reports (11 items to test limit)
        const existingReports = Array.from({ length: 11 }, (_, i) => ({
            message: `Error ${i}`,
            timestamp: new Date().toISOString(),
        }));
        localStorageMock.getItem.mockReturnValue(JSON.stringify(existingReports));

        const error = new Error('New error');
        const classified = classifyError(error);

        await errorReportingService.reportError(classified);

        // Should have been called with only 10 items (last 10)
        const setItemCall = localStorageMock.setItem.mock.calls.find(
            call => call[0] === 'pendingErrorReports'
        );
        const storedReports = JSON.parse(setItemCall[1]);
        expect(storedReports).toHaveLength(10);
    });
});

describe('Error Classification Edge Cases', () => {
    it('should handle string errors', () => {
        const stringError = 'Something went wrong';
        const classified = classifyError(stringError);

        expect(classified.category).toBe(ErrorCategory.SYSTEM_ERROR);
        expect(classified.message).toBe(stringError);
    });

    it('should handle null/undefined errors', () => {
        const classified = classifyError(null);

        expect(classified.category).toBe(ErrorCategory.SYSTEM_ERROR);
        expect(classified.code).toBe('GENERIC_ERROR');
    });

    it('should handle errors with custom properties', () => {
        const customError = new Error('Custom error');
        (customError as any).retryAfter = 30;

        const classified = classifyError(customError);

        // The frontend service doesn't extract retryAfter from error objects
        // It only gets it from API responses with retryAfter property
        expect(classified.retryAfter).toBeUndefined();
    });

    it('should classify memory errors as critical', () => {
        const memoryError = new Error('Out of memory');
        const classified = classifyError(memoryError);

        expect(classified.category).toBe(ErrorCategory.SYSTEM_ERROR);
        expect(classified.severity).toBe(ErrorSeverity.CRITICAL);
        expect(classified.code).toBe('OUT_OF_MEMORY');
    });

    it('should provide appropriate recovery suggestions for different error types', () => {
        const testCases = [
            {
                error: new Error('Network error'),
                expectedSuggestion: 'Check your internet connection'
            },
            {
                error: new Error('File too large'),
                expectedSuggestion: 'Compress your file'
            },
            {
                error: new Error('Validation failed'),
                expectedSuggestion: 'Check that all required fields are filled'
            }
        ];

        testCases.forEach(({ error, expectedSuggestion }) => {
            const classified = classifyError(error);
            const suggestionsText = classified.recoverySuggestions?.join(' ').toLowerCase() || '';
            expect(suggestionsText.includes(expectedSuggestion.split(' ')[0].toLowerCase())).toBe(true);
        });
    });
});