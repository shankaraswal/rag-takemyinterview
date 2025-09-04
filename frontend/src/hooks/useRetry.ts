import { useState, useCallback, useRef } from 'react';
import { classifyError, ErrorCategory, ErrorSeverity } from '@/services/errorService';

export interface RetryConfig {
    maxAttempts?: number;
    baseDelay?: number;
    maxDelay?: number;
    backoffMultiplier?: number;
    retryableCategories?: ErrorCategory[];
    retryableStatuses?: number[];
    onRetry?: (attempt: number, error: any) => void;
    onMaxAttemptsReached?: (error: any) => void;
}

export interface RetryState {
    isRetrying: boolean;
    attempt: number;
    lastError: any;
    nextRetryIn: number;
}

const DEFAULT_CONFIG: Required<RetryConfig> = {
    maxAttempts: 3,
    baseDelay: 1000, // 1 second
    maxDelay: 30000, // 30 seconds
    backoffMultiplier: 2,
    retryableCategories: [
        ErrorCategory.NETWORK_ERROR,
        ErrorCategory.RATE_LIMIT,
        ErrorCategory.SYSTEM_ERROR,
    ],
    retryableStatuses: [408, 429, 500, 502, 503, 504],
    onRetry: () => { },
    onMaxAttemptsReached: () => { },
};

export function useRetry<T extends any[], R>(
    asyncFunction: (...args: T) => Promise<R>,
    config: RetryConfig = {}
) {
    const finalConfig = { ...DEFAULT_CONFIG, ...config };
    const [state, setState] = useState<RetryState>({
        isRetrying: false,
        attempt: 0,
        lastError: null,
        nextRetryIn: 0,
    });

    const timeoutRef = useRef<NodeJS.Timeout>();
    const countdownRef = useRef<NodeJS.Timeout>();

    const shouldRetry = useCallback((error: any, attempt: number): boolean => {
        if (attempt >= finalConfig.maxAttempts) {
            return false;
        }

        const classifiedError = classifyError(error);

        // Check if error category is retryable
        if (!finalConfig.retryableCategories.includes(classifiedError.category)) {
            return false;
        }

        // Don't retry critical errors
        if (classifiedError.severity === ErrorSeverity.CRITICAL) {
            return false;
        }

        // Check HTTP status codes for API errors
        if (error?.status && !finalConfig.retryableStatuses.includes(error.status)) {
            return false;
        }

        return true;
    }, [finalConfig]);

    const calculateDelay = useCallback((attempt: number, error?: any): number => {
        // Use retry-after header if available (for rate limiting)
        const classifiedError = classifyError(error);
        if (classifiedError.retryAfter) {
            return Math.min(classifiedError.retryAfter * 1000, finalConfig.maxDelay);
        }

        // Exponential backoff with jitter
        const exponentialDelay = finalConfig.baseDelay * Math.pow(finalConfig.backoffMultiplier, attempt - 1);
        const jitter = Math.random() * 0.1 * exponentialDelay; // 10% jitter
        const delay = exponentialDelay + jitter;

        return Math.min(delay, finalConfig.maxDelay);
    }, [finalConfig]);

    const startCountdown = useCallback((delay: number) => {
        setState(prev => ({ ...prev, nextRetryIn: Math.ceil(delay / 1000) }));

        const updateCountdown = () => {
            setState(prev => {
                const newValue = prev.nextRetryIn - 1;
                if (newValue > 0) {
                    countdownRef.current = setTimeout(updateCountdown, 1000);
                }
                return { ...prev, nextRetryIn: Math.max(0, newValue) };
            });
        };

        if (countdownRef.current) {
            clearTimeout(countdownRef.current);
        }
        countdownRef.current = setTimeout(updateCountdown, 1000);
    }, []);

    const executeWithRetry = useCallback(async (...args: T): Promise<R> => {
        let lastError: any;
        let attempt = 0;

        while (attempt < finalConfig.maxAttempts) {
            attempt++;

            setState(prev => ({
                ...prev,
                attempt,
                isRetrying: attempt > 1,
                lastError: lastError || null
            }));

            try {
                const result = await asyncFunction(...args);

                // Success - reset state
                setState({
                    isRetrying: false,
                    attempt: 0,
                    lastError: null,
                    nextRetryIn: 0,
                });

                // Clear any pending timeouts
                if (timeoutRef.current) {
                    clearTimeout(timeoutRef.current);
                }
                if (countdownRef.current) {
                    clearTimeout(countdownRef.current);
                }

                return result;
            } catch (error) {
                lastError = error;

                setState(prev => ({ ...prev, lastError: error }));

                if (!shouldRetry(error, attempt)) {
                    // Not retryable or max attempts reached
                    setState(prev => ({
                        ...prev,
                        isRetrying: false,
                        nextRetryIn: 0,
                    }));

                    if (attempt >= finalConfig.maxAttempts) {
                        finalConfig.onMaxAttemptsReached(error);
                    }

                    throw error;
                }

                // Calculate delay and wait before retry
                const delay = calculateDelay(attempt, error);

                finalConfig.onRetry(attempt, error);
                startCountdown(delay);

                await new Promise(resolve => {
                    timeoutRef.current = setTimeout(resolve, delay);
                });
            }
        }

        // This should never be reached, but TypeScript requires it
        throw lastError;
    }, [asyncFunction, finalConfig, shouldRetry, calculateDelay, startCountdown]);

    const reset = useCallback(() => {
        setState({
            isRetrying: false,
            attempt: 0,
            lastError: null,
            nextRetryIn: 0,
        });

        if (timeoutRef.current) {
            clearTimeout(timeoutRef.current);
        }
        if (countdownRef.current) {
            clearTimeout(countdownRef.current);
        }
    }, []);

    const retryNow = useCallback(async (...args: T): Promise<R> => {
        // Clear any pending retry
        if (timeoutRef.current) {
            clearTimeout(timeoutRef.current);
        }
        if (countdownRef.current) {
            clearTimeout(countdownRef.current);
        }

        setState(prev => ({ ...prev, nextRetryIn: 0 }));

        return executeWithRetry(...args);
    }, [executeWithRetry]);

    return {
        execute: executeWithRetry,
        retry: retryNow,
        reset,
        state,
    };
}

// Hook for retrying API calls specifically
export function useApiRetry<T extends any[], R>(
    apiCall: (...args: T) => Promise<R>,
    config: Omit<RetryConfig, 'retryableCategories' | 'retryableStatuses'> & {
        retryableStatuses?: number[];
    } = {}
) {
    return useRetry(apiCall, {
        ...config,
        retryableCategories: [
            ErrorCategory.NETWORK_ERROR,
            ErrorCategory.RATE_LIMIT,
            ErrorCategory.SYSTEM_ERROR,
        ],
        retryableStatuses: config.retryableStatuses || [408, 429, 500, 502, 503, 504],
    });
}

// Hook for retrying file operations
export function useFileRetry<T extends any[], R>(
    fileOperation: (...args: T) => Promise<R>,
    config: Omit<RetryConfig, 'retryableCategories'> = {}
) {
    return useRetry(fileOperation, {
        ...config,
        retryableCategories: [
            ErrorCategory.NETWORK_ERROR,
            ErrorCategory.FILE_PROCESSING,
            ErrorCategory.SYSTEM_ERROR,
        ],
        maxAttempts: config.maxAttempts || 2, // Fewer retries for file operations
    });
}

// Component wrapper for retry functionality
export interface RetryWrapperProps {
    children: (retryProps: {
        execute: (...args: any[]) => Promise<any>;
        retry: (...args: any[]) => Promise<any>;
        reset: () => void;
        state: RetryState;
    }) => React.ReactNode;
    asyncFunction: (...args: any[]) => Promise<any>;
    config?: RetryConfig;
}

export const RetryWrapper: React.FC<RetryWrapperProps> = ({
    children,
    asyncFunction,
    config,
}) => {
    const retryProps = useRetry(asyncFunction, config);
    return <>{ children(retryProps) } < />;
};