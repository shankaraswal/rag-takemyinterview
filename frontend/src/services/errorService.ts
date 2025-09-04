/**
 * Frontend error classification and handling service
 */

export enum ErrorCategory {
    VALIDATION = 'validation',
    AUTHENTICATION = 'authentication',
    AUTHORIZATION = 'authorization',
    NOT_FOUND = 'not_found',
    RATE_LIMIT = 'rate_limit',
    FILE_PROCESSING = 'file_processing',
    DOCUMENT_PROCESSING = 'document_processing',
    NETWORK_ERROR = 'network_error',
    SYSTEM_ERROR = 'system_error',
    BUSINESS_LOGIC = 'business_logic',
}

export enum ErrorSeverity {
    LOW = 'low',
    MEDIUM = 'medium',
    HIGH = 'high',
    CRITICAL = 'critical',
}

export interface ErrorContext {
    userId?: string;
    sessionId?: string;
    requestId?: string;
    endpoint?: string;
    method?: string;
    userAgent?: string;
    timestamp?: string;
    additionalData?: Record<string, any>;
}

export interface ClassifiedError {
    category: ErrorCategory;
    severity: ErrorSeverity;
    code: string;
    message: string;
    userMessage: string;
    technicalDetails?: string;
    recoverySuggestions?: string[];
    retryAfter?: number;
    context?: ErrorContext;
}

export interface ApiErrorResponse {
    success: false;
    error: string;
    message: string;
    details?: Record<string, any>;
    validation_errors?: Array<{
        field: string;
        message: string;
        code?: string;
    }>;
}

class ErrorClassificationService {
    private errorMappings: Map<string, [ErrorCategory, ErrorSeverity, string]>;
    private userMessages: Map<string, string>;
    private recoverySuggestions: Map<string, string[]>;

    constructor() {
        this.errorMappings = this.initializeErrorMappings();
        this.userMessages = this.initializeUserMessages();
        this.recoverySuggestions = this.initializeRecoverySuggestions();
    }

    classifyError(error: Error | ApiErrorResponse | any, context?: ErrorContext): ClassifiedError {
        let errorType: string;
        let errorMessage: string;
        let statusCode: number | undefined;

        // Handle different error types
        if (error instanceof Error) {
            errorType = error.constructor.name;
            errorMessage = error.message;
        } else if (this.isApiErrorResponse(error)) {
            errorType = 'ApiError';
            errorMessage = error.message || error.error;
            statusCode = error.details?.status_code;
        } else if (typeof error === 'string') {
            errorType = 'StringError';
            errorMessage = error;
        } else {
            errorType = 'UnknownError';
            errorMessage = String(error);
        }

        // Get error classification
        const [category, severity, code] = this.getErrorClassification(
            errorType,
            errorMessage,
            statusCode
        );

        // Get user-friendly message
        const userMessage = this.getUserMessage(category, code, errorMessage);

        // Get recovery suggestions
        const recoverySuggestions = this.getRecoverySuggestions(category, code);

        // Get retry delay if applicable
        const retryAfter = this.getRetryDelay(category, error);

        // Get technical details (only in development)
        const technicalDetails = this.getTechnicalDetails(error);

        return {
            category,
            severity,
            code,
            message: errorMessage,
            userMessage,
            technicalDetails,
            recoverySuggestions,
            retryAfter,
            context: context || { timestamp: new Date().toISOString() },
        };
    }

    private isApiErrorResponse(obj: any): obj is ApiErrorResponse {
        return (
            typeof obj === 'object' &&
            obj !== null &&
            obj.success === false &&
            typeof obj.error === 'string'
        );
    }

    private initializeErrorMappings(): Map<string, [ErrorCategory, ErrorSeverity, string]> {
        return new Map([
            // Network errors
            ['NetworkError', [ErrorCategory.NETWORK_ERROR, ErrorSeverity.MEDIUM, 'NETWORK_ERROR']],
            ['TypeError', [ErrorCategory.NETWORK_ERROR, ErrorSeverity.MEDIUM, 'FETCH_ERROR']],
            ['AbortError', [ErrorCategory.NETWORK_ERROR, ErrorSeverity.LOW, 'REQUEST_CANCELLED']],

            // File processing errors
            ['FileError', [ErrorCategory.FILE_PROCESSING, ErrorSeverity.MEDIUM, 'FILE_ERROR']],
            ['FileSizeError', [ErrorCategory.FILE_PROCESSING, ErrorSeverity.LOW, 'FILE_TOO_LARGE']],
            ['FileTypeError', [ErrorCategory.FILE_PROCESSING, ErrorSeverity.LOW, 'UNSUPPORTED_FILE_TYPE']],

            // Validation errors
            ['ValidationError', [ErrorCategory.VALIDATION, ErrorSeverity.LOW, 'VALIDATION_FAILED']],
            ['RangeError', [ErrorCategory.VALIDATION, ErrorSeverity.LOW, 'VALUE_OUT_OF_RANGE']],

            // API errors
            ['ApiError', [ErrorCategory.SYSTEM_ERROR, ErrorSeverity.MEDIUM, 'API_ERROR']],

            // System errors
            ['Error', [ErrorCategory.SYSTEM_ERROR, ErrorSeverity.MEDIUM, 'GENERIC_ERROR']],
            ['ReferenceError', [ErrorCategory.SYSTEM_ERROR, ErrorSeverity.HIGH, 'REFERENCE_ERROR']],
            ['SyntaxError', [ErrorCategory.SYSTEM_ERROR, ErrorSeverity.HIGH, 'SYNTAX_ERROR']],
        ]);
    }

    private initializeUserMessages(): Map<string, string> {
        return new Map([
            ['NETWORK_ERROR', 'Unable to connect to the server. Please check your internet connection.'],
            ['FETCH_ERROR', 'Failed to load data. Please try again.'],
            ['REQUEST_CANCELLED', 'Request was cancelled.'],
            ['REQUEST_TIMEOUT', 'Request timed out. Please try again.'],

            ['FILE_ERROR', 'There was an issue with the file. Please try again.'],
            ['FILE_TOO_LARGE', 'The file is too large. Please upload a file smaller than 10MB.'],
            ['UNSUPPORTED_FILE_TYPE', 'This file type is not supported. Please upload a PDF, DOCX, or TXT file.'],
            ['FILE_CORRUPTED', 'The file appears to be corrupted. Please try uploading a different file.'],

            ['VALIDATION_FAILED', 'Please check your input and try again.'],
            ['VALUE_OUT_OF_RANGE', 'The provided value is outside the acceptable range.'],
            ['REQUIRED_FIELD', 'This field is required.'],

            ['UNAUTHORIZED', 'Please log in to continue.'],
            ['FORBIDDEN', 'You do not have permission to perform this action.'],
            ['NOT_FOUND', 'The requested resource was not found.'],
            ['RATE_LIMIT_EXCEEDED', 'Too many requests. Please wait a moment before trying again.'],

            ['DOCUMENT_PROCESSING_FAILED', 'Unable to process the document. Please try again or upload a different file.'],
            ['TEXT_EXTRACTION_FAILED', 'Could not extract text from the document. The file may be corrupted or password-protected.'],

            ['API_ERROR', 'A server error occurred. Please try again.'],
            ['GENERIC_ERROR', 'An unexpected error occurred. Please try again.'],
            ['REFERENCE_ERROR', 'A system error occurred. Please refresh the page.'],
            ['SYNTAX_ERROR', 'A system error occurred. Please refresh the page.'],

            ['OUT_OF_MEMORY', 'System is running low on memory. Please try with a smaller file.'],
            ['STORAGE_FULL', 'Storage is full. Please free up some space and try again.'],
        ]);
    }

    private initializeRecoverySuggestions(): Map<string, string[]> {
        return new Map([
            ['NETWORK_ERROR', [
                'Check your internet connection',
                'Try refreshing the page',
                'Wait a moment and try again'
            ]],
            ['FILE_TOO_LARGE', [
                'Compress your file or split it into smaller parts',
                'Remove unnecessary images or formatting',
                'Try uploading a text-only version'
            ]],
            ['UNSUPPORTED_FILE_TYPE', [
                'Convert your file to PDF, DOCX, or TXT format',
                'Check that the file extension matches the actual file type',
                'Try uploading a different file'
            ]],
            ['FILE_CORRUPTED', [
                'Try opening the file in its native application first',
                'Re-save or re-export the file',
                'Upload a different version of the document'
            ]],
            ['VALIDATION_FAILED', [
                'Check that all required fields are filled',
                'Ensure data formats match the expected patterns',
                'Review any validation messages displayed'
            ]],
            ['RATE_LIMIT_EXCEEDED', [
                'Wait a few minutes before trying again',
                'Reduce the frequency of your requests',
                'Try processing fewer items at once'
            ]],
            ['DOCUMENT_PROCESSING_FAILED', [
                'Ensure the document is not password-protected',
                'Try converting to a different format',
                'Check that the document contains readable text'
            ]],
            ['OUT_OF_MEMORY', [
                'Try uploading a smaller file',
                'Close other browser tabs or applications',
                'Restart your browser and try again'
            ]],
        ]);
    }

    private getErrorClassification(
        errorType: string,
        errorMessage: string,
        statusCode?: number
    ): [ErrorCategory, ErrorSeverity, string] {
        // Check status code first for API errors
        if (statusCode) {
            if (statusCode === 401) {
                return [ErrorCategory.AUTHENTICATION, ErrorSeverity.MEDIUM, 'UNAUTHORIZED'];
            } else if (statusCode === 403) {
                return [ErrorCategory.AUTHORIZATION, ErrorSeverity.MEDIUM, 'FORBIDDEN'];
            } else if (statusCode === 404) {
                return [ErrorCategory.NOT_FOUND, ErrorSeverity.LOW, 'NOT_FOUND'];
            } else if (statusCode === 422) {
                return [ErrorCategory.VALIDATION, ErrorSeverity.LOW, 'VALIDATION_FAILED'];
            } else if (statusCode === 429) {
                return [ErrorCategory.RATE_LIMIT, ErrorSeverity.MEDIUM, 'RATE_LIMIT_EXCEEDED'];
            } else if (statusCode >= 500) {
                return [ErrorCategory.SYSTEM_ERROR, ErrorSeverity.HIGH, 'API_ERROR'];
            }
        }

        // Check direct mapping
        const mapping = this.errorMappings.get(errorType);
        if (mapping) {
            return mapping;
        }

        // Check message-based patterns
        const messageLower = errorMessage.toLowerCase();

        if (messageLower.includes('network') || messageLower.includes('fetch')) {
            return [ErrorCategory.NETWORK_ERROR, ErrorSeverity.MEDIUM, 'NETWORK_ERROR'];
        } else if (messageLower.includes('timeout')) {
            return [ErrorCategory.NETWORK_ERROR, ErrorSeverity.MEDIUM, 'REQUEST_TIMEOUT'];
        } else if (messageLower.includes('validation') || messageLower.includes('invalid')) {
            return [ErrorCategory.VALIDATION, ErrorSeverity.LOW, 'VALIDATION_FAILED'];
        } else if (messageLower.includes('not found')) {
            return [ErrorCategory.NOT_FOUND, ErrorSeverity.LOW, 'NOT_FOUND'];
        } else if (messageLower.includes('permission') || messageLower.includes('forbidden')) {
            return [ErrorCategory.AUTHORIZATION, ErrorSeverity.MEDIUM, 'FORBIDDEN'];
        } else if (messageLower.includes('file') && messageLower.includes('size')) {
            return [ErrorCategory.FILE_PROCESSING, ErrorSeverity.LOW, 'FILE_TOO_LARGE'];
        } else if (messageLower.includes('file') && messageLower.includes('type')) {
            return [ErrorCategory.FILE_PROCESSING, ErrorSeverity.LOW, 'UNSUPPORTED_FILE_TYPE'];
        } else if (messageLower.includes('memory')) {
            return [ErrorCategory.SYSTEM_ERROR, ErrorSeverity.CRITICAL, 'OUT_OF_MEMORY'];
        }

        // Default classification
        return [ErrorCategory.SYSTEM_ERROR, ErrorSeverity.MEDIUM, 'GENERIC_ERROR'];
    }

    private getUserMessage(category: ErrorCategory, code: string, originalMessage: string): string {
        const userMessage = this.userMessages.get(code);
        if (userMessage) {
            return userMessage;
        }

        // Fallback messages by category
        const categoryMessages = {
            [ErrorCategory.VALIDATION]: 'Please check your input and try again.',
            [ErrorCategory.FILE_PROCESSING]: 'There was an issue processing your file. Please try again.',
            [ErrorCategory.DOCUMENT_PROCESSING]: 'Unable to process the document. Please try again.',
            [ErrorCategory.NETWORK_ERROR]: 'Network error. Please check your connection.',
            [ErrorCategory.SYSTEM_ERROR]: 'A system error occurred. Please try again later.',
            [ErrorCategory.AUTHENTICATION]: 'Authentication required. Please log in.',
            [ErrorCategory.AUTHORIZATION]: 'You do not have permission to perform this action.',
            [ErrorCategory.NOT_FOUND]: 'The requested resource was not found.',
            [ErrorCategory.RATE_LIMIT]: 'Too many requests. Please wait before trying again.',
            [ErrorCategory.BUSINESS_LOGIC]: 'Unable to complete the operation. Please try again.',
        };

        return categoryMessages[category] || 'An unexpected error occurred. Please try again.';
    }

    private getRecoverySuggestions(category: ErrorCategory, code: string): string[] {
        const suggestions = this.recoverySuggestions.get(code);
        if (suggestions) {
            return suggestions;
        }

        // Default suggestions by category
        const categorySuggestions = {
            [ErrorCategory.VALIDATION]: ['Check your input and try again'],
            [ErrorCategory.FILE_PROCESSING]: ['Try uploading a different file'],
            [ErrorCategory.NETWORK_ERROR]: ['Check your internet connection', 'Try again in a few moments'],
            [ErrorCategory.SYSTEM_ERROR]: ['Try again later', 'Contact support if the problem persists'],
            [ErrorCategory.AUTHENTICATION]: ['Please log in and try again'],
            [ErrorCategory.AUTHORIZATION]: ['Contact an administrator for access'],
            [ErrorCategory.NOT_FOUND]: ['Check the URL or try searching for the resource'],
            [ErrorCategory.RATE_LIMIT]: ['Wait a few minutes before trying again'],
        };

        return categorySuggestions[category] || ['Try again later'];
    }

    private getRetryDelay(category: ErrorCategory, error: any): number | undefined {
        if (category === ErrorCategory.RATE_LIMIT) {
            // Extract retry delay from rate limit errors
            if (error?.retryAfter) {
                return error.retryAfter;
            }
            return 60; // Default 1 minute
        }

        if (category === ErrorCategory.NETWORK_ERROR) {
            return 30; // 30 seconds for network issues
        }

        return undefined;
    }

    private getTechnicalDetails(error: any): string | undefined {
        // Only include technical details in development
        if (process.env.NODE_ENV === 'development') {
            if (error instanceof Error) {
                return error.stack;
            } else if (typeof error === 'object') {
                return JSON.stringify(error, null, 2);
            }
        }
        return undefined;
    }
}

// Global error classification service instance
export const errorClassificationService = new ErrorClassificationService();

// Convenience function
export function classifyError(error: any, context?: ErrorContext): ClassifiedError {
    return errorClassificationService.classifyError(error, context);
}

// Error reporting service
export class ErrorReportingService {
    private pendingReports: any[] = [];
    private isOnline = navigator.onLine;

    constructor() {
        // Listen for online/offline events
        window.addEventListener('online', this.handleOnline);
        window.addEventListener('offline', this.handleOffline);

        // Try to send pending reports on startup
        this.sendPendingReports();
    }

    async reportError(classifiedError: ClassifiedError): Promise<void> {
        const report = {
            ...classifiedError,
            timestamp: new Date().toISOString(),
            userAgent: navigator.userAgent,
            url: window.location.href,
            userId: this.getUserId(),
        };

        if (this.isOnline) {
            try {
                await this.sendReport(report);
            } catch (error) {
                // If sending fails, store for later
                this.storeReportForLater(report);
            }
        } else {
            this.storeReportForLater(report);
        }
    }

    private async sendReport(report: any): Promise<void> {
        const response = await fetch('/api/v1/errors/report', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(report),
        });

        if (!response.ok) {
            throw new Error(`Failed to send error report: ${response.status}`);
        }
    }

    private storeReportForLater(report: any): void {
        try {
            const existingReports = JSON.parse(localStorage.getItem('pendingErrorReports') || '[]');
            existingReports.push(report);

            // Keep only last 10 reports to prevent storage bloat
            const recentReports = existingReports.slice(-10);
            localStorage.setItem('pendingErrorReports', JSON.stringify(recentReports));
        } catch {
            // Ignore storage errors
        }
    }

    private async sendPendingReports(): Promise<void> {
        if (!this.isOnline) return;

        try {
            const pendingReports = JSON.parse(localStorage.getItem('pendingErrorReports') || '[]');

            for (const report of pendingReports) {
                try {
                    await this.sendReport(report);
                } catch {
                    // If individual report fails, continue with others
                    continue;
                }
            }

            // Clear successfully sent reports
            localStorage.removeItem('pendingErrorReports');
        } catch {
            // Ignore errors in sending pending reports
        }
    }

    private handleOnline = (): void => {
        this.isOnline = true;
        this.sendPendingReports();
    };

    private handleOffline = (): void => {
        this.isOnline = false;
    };

    private getUserId(): string | null {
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
    }
}

// Global error reporting service instance
export const errorReportingService = new ErrorReportingService();