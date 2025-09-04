import { describe, it, expect, beforeEach, vi, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useRetry, useApiRetry, useFileRetry } from '../useRetry';
import { ErrorCategory } from '@/services/errorService';

// Mock the error service
vi.mock('@/services/errorService', () => ({
    classifyError: vi.fn((error) => ({
        category: error.name === 'NetworkError' ? ErrorCategory.NETWORK_ERROR : ErrorCategory.SYSTEM_ERROR,
        severity: 'medium',
        retryAfter: error.retryAfter,
    })),
    ErrorCategory: {
        NETWORK_ERROR: 'network_error',
        RATE_LIMIT: 'rate_limit',
        SYSTEM_ERROR: 'system_error',
        FILE_PROCESSING: 'file_processing',
        VALIDATION: 'validation',
    },
    ErrorSeverity: {
        LOW: 'low',
        MEDIUM: 'medium',
        HIGH: 'high',
        CRITICAL: 'critical',
    },
}));

describe('useRetry', () => {
    beforeEach(() => {
        vi.clearAllMocks();
        vi.useFakeTimers();
    });

    afterEach(() => {
        vi.useRealTimers();
    });

    it('should execute function successfully on first attempt', async () => {
        const mockFn = vi.fn().mockResolvedValue('success');
        const { result } = renderHook(() => useRetry(mockFn));

        let response: string;
        await act(async () => {
            response = await result.current.execute();
        });

        expect(response!).toBe('success');
        expect(mockFn).toHaveBeenCalledTimes(1);
        expect(result.current.state.attempt).toBe(0);
        expect(result.current.state.isRetrying).toBe(false);
    });

    it('should retry on retryable errors', async () => {
        const mockFn = vi.fn()
            .mockRejectedValueOnce(new Error('Network error'))
            .mockResolvedValueOnce('success');

        const { result } = renderHook(() => useRetry(mockFn, {
            maxAttempts: 3,
            baseDelay: 100,
        }));

        const executePromise = act(async () => {
            return result.current.execute();
        });

        // Fast-forward timers to skip delay
        await act(async () => {
            vi.advanceTimersByTime(1000);
        });

        const response = await executePromise;

        expect(response).toBe('success');
        expect(mockFn).toHaveBeenCalledTimes(2);
    });

    it('should not retry non-retryable errors', async () => {
        const validationError = new Error('Validation failed');
        const mockFn = vi.fn().mockRejectedValue(validationError);

        const { result } = renderHook(() => useRetry(mockFn, {
            retryableCategories: [ErrorCategory.NETWORK_ERROR], // Validation not included
        }));

        await expect(act(async () => {
            await result.current.execute();
        })).rejects.toThrow('Validation failed');

        expect(mockFn).toHaveBeenCalledTimes(1);
    });

    it('should respect max attempts', async () => {
        const mockFn = vi.fn().mockRejectedValue(new Error('Network error'));
        const onMaxAttemptsReached = vi.fn();

        const { result } = renderHook(() => useRetry(mockFn, {
            maxAttempts: 2,
            baseDelay: 10,
            onMaxAttemptsReached,
        }));

        await expect(act(async () => {
            const promise = result.current.execute();
            // Fast-forward through all retries
            vi.advanceTimersByTime(1000);
            return promise;
        })).rejects.toThrow('Network error');

        expect(mockFn).toHaveBeenCalledTimes(2);
        expect(onMaxAttemptsReached).toHaveBeenCalledWith(expect.any(Error));
    });

    it('should calculate exponential backoff delay', async () => {
        const mockFn = vi.fn()
            .mockRejectedValueOnce(new Error('Network error'))
            .mockRejectedValueOnce(new Error('Network error'))
            .mockResolvedValueOnce('success');

        const { result } = renderHook(() => useRetry(mockFn, {
            maxAttempts: 3,
            baseDelay: 100,
            backoffMultiplier: 2,
        }));

        const startTime = Date.now();
        vi.setSystemTime(startTime);

        const executePromise = act(async () => {
            return result.current.execute();
        });

        // First retry after ~100ms
        await act(async () => {
            vi.advanceTimersByTime(150);
        });

        // Second retry after ~200ms (exponential backoff)
        await act(async () => {
            vi.advanceTimersByTime(250);
        });

        const response = await executePromise;

        expect(response).toBe('success');
        expect(mockFn).toHaveBeenCalledTimes(3);
    });

    it('should respect retry-after header', async () => {
        const rateLimitError = new Error('Rate limited');
        (rateLimitError as any).retryAfter = 5; // 5 seconds

        const mockFn = vi.fn()
            .mockRejectedValueOnce(rateLimitError)
            .mockResolvedValueOnce('success');

        const { result } = renderHook(() => useRetry(mockFn));

        const executePromise = act(async () => {
            return result.current.execute();
        });

        // Should wait for retry-after duration
        await act(async () => {
            vi.advanceTimersByTime(5000);
        });

        const response = await executePromise;

        expect(response).toBe('success');
        expect(mockFn).toHaveBeenCalledTimes(2);
    });

    it('should update state correctly during retries', async () => {
        const mockFn = vi.fn()
            .mockRejectedValueOnce(new Error('Network error'))
            .mockResolvedValueOnce('success');

        const { result } = renderHook(() => useRetry(mockFn, {
            baseDelay: 100,
        }));

        const executePromise = act(async () => {
            return result.current.execute();
        });

        // Check initial retry state
        expect(result.current.state.isRetrying).toBe(true);
        expect(result.current.state.attempt).toBe(1);

        await act(async () => {
            vi.advanceTimersByTime(1000);
        });

        await executePromise;

        // Check final state
        expect(result.current.state.isRetrying).toBe(false);
        expect(result.current.state.attempt).toBe(0);
        expect(result.current.state.lastError).toBe(null);
    });

    it('should show countdown timer', async () => {
        const mockFn = vi.fn()
            .mockRejectedValueOnce(new Error('Network error'))
            .mockResolvedValueOnce('success');

        const { result } = renderHook(() => useRetry(mockFn, {
            baseDelay: 3000, // 3 seconds
        }));

        act(() => {
            result.current.execute();
        });

        // Check countdown
        expect(result.current.state.nextRetryIn).toBe(3);

        await act(async () => {
            vi.advanceTimersByTime(1000);
        });

        expect(result.current.state.nextRetryIn).toBe(2);

        await act(async () => {
            vi.advanceTimersByTime(1000);
        });

        expect(result.current.state.nextRetryIn).toBe(1);

        await act(async () => {
            vi.advanceTimersByTime(1000);
        });

        expect(result.current.state.nextRetryIn).toBe(0);
    });

    it('should allow manual retry', async () => {
        const mockFn = vi.fn()
            .mockRejectedValueOnce(new Error('Network error'))
            .mockResolvedValueOnce('success');

        const { result } = renderHook(() => useRetry(mockFn, {
            baseDelay: 5000, // Long delay
        }));

        // Start initial execution
        act(() => {
            result.current.execute();
        });

        // Wait a bit but not full delay
        await act(async () => {
            vi.advanceTimersByTime(1000);
        });

        // Manual retry should skip remaining delay
        const response = await act(async () => {
            return result.current.retry();
        });

        expect(response).toBe('success');
        expect(result.current.state.nextRetryIn).toBe(0);
    });

    it('should reset state correctly', async () => {
        const mockFn = vi.fn().mockRejectedValue(new Error('Network error'));

        const { result } = renderHook(() => useRetry(mockFn));

        // Execute and let it fail
        try {
            await act(async () => {
                const promise = result.current.execute();
                vi.advanceTimersByTime(10000);
                return promise;
            });
        } catch {
            // Expected to fail
        }

        // Reset
        act(() => {
            result.current.reset();
        });

        expect(result.current.state.isRetrying).toBe(false);
        expect(result.current.state.attempt).toBe(0);
        expect(result.current.state.lastError).toBe(null);
        expect(result.current.state.nextRetryIn).toBe(0);
    });

    it('should call onRetry callback', async () => {
        const mockFn = vi.fn()
            .mockRejectedValueOnce(new Error('Network error'))
            .mockResolvedValueOnce('success');
        const onRetry = vi.fn();

        const { result } = renderHook(() => useRetry(mockFn, {
            onRetry,
            baseDelay: 100,
        }));

        const executePromise = act(async () => {
            return result.current.execute();
        });

        await act(async () => {
            vi.advanceTimersByTime(1000);
        });

        await executePromise;

        expect(onRetry).toHaveBeenCalledWith(1, expect.any(Error));
    });
});

describe('useApiRetry', () => {
    it('should use API-specific retry configuration', async () => {
        const mockApiCall = vi.fn().mockRejectedValue(new Error('Network error'));

        const { result } = renderHook(() => useApiRetry(mockApiCall, {
            maxAttempts: 2,
        }));

        await expect(act(async () => {
            const promise = result.current.execute();
            vi.advanceTimersByTime(10000);
            return promise;
        })).rejects.toThrow();

        expect(mockApiCall).toHaveBeenCalledTimes(2);
    });
});

describe('useFileRetry', () => {
    it('should use file-specific retry configuration with fewer attempts', async () => {
        const mockFileOperation = vi.fn().mockRejectedValue(new Error('File error'));

        const { result } = renderHook(() => useFileRetry(mockFileOperation));

        await expect(act(async () => {
            const promise = result.current.execute();
            vi.advanceTimersByTime(10000);
            return promise;
        })).rejects.toThrow();

        // Should use default of 2 attempts for file operations
        expect(mockFileOperation).toHaveBeenCalledTimes(2);
    });
});