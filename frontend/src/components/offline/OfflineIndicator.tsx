import React from 'react';
import { useOfflineMode } from '@/hooks/useOfflineMode';
import { Button } from '@/components/ui/Button';

export const OfflineIndicator: React.FC = () => {
    const {
        isOnline,
        isOfflineMode,
        pendingSyncItems,
        syncPendingData,
        disableOfflineMode,
        lastSyncTime
    } = useOfflineMode();

    const [isSyncing, setIsSyncing] = React.useState(false);

    const handleSync = async () => {
        setIsSyncing(true);
        try {
            await syncPendingData();
        } finally {
            setIsSyncing(false);
        }
    };

    const handleGoOnline = () => {
        disableOfflineMode();
    };

    // Don't show indicator if online and not in offline mode
    if (isOnline && !isOfflineMode && pendingSyncItems === 0) {
        return null;
    }

    // Offline indicator
    if (!isOnline) {
        return (
            <div className="bg-red-50 border-l-4 border-red-400 p-4">
                <div className="flex items-center justify-between">
                    <div className="flex">
                        <div className="flex-shrink-0">
                            <svg
                                className="h-5 w-5 text-red-400"
                                viewBox="0 0 20 20"
                                fill="currentColor"
                            >
                                <path
                                    fillRule="evenodd"
                                    d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                                    clipRule="evenodd"
                                />
                            </svg>
                        </div>
                        <div className="ml-3">
                            <p className="text-sm text-red-700">
                                You're currently offline. Some features are limited.
                            </p>
                            {pendingSyncItems > 0 && (
                                <p className="text-xs text-red-600 mt-1">
                                    {pendingSyncItems} item(s) pending sync
                                </p>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        );
    }

    // Offline mode indicator (when online but in offline mode)
    if (isOfflineMode) {
        return (
            <div className="bg-yellow-50 border-l-4 border-yellow-400 p-4">
                <div className="flex items-center justify-between">
                    <div className="flex">
                        <div className="flex-shrink-0">
                            <svg
                                className="h-5 w-5 text-yellow-400"
                                viewBox="0 0 20 20"
                                fill="currentColor"
                            >
                                <path
                                    fillRule="evenodd"
                                    d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
                                    clipRule="evenodd"
                                />
                            </svg>
                        </div>
                        <div className="ml-3">
                            <p className="text-sm text-yellow-700">
                                Offline mode enabled. Limited functionality available.
                            </p>
                            {pendingSyncItems > 0 && (
                                <p className="text-xs text-yellow-600 mt-1">
                                    {pendingSyncItems} item(s) pending sync
                                </p>
                            )}
                        </div>
                    </div>
                    <div className="flex space-x-2">
                        {pendingSyncItems > 0 && (
                            <Button
                                onClick={handleSync}
                                disabled={isSyncing}
                                variant="outline"
                                className="text-xs"
                            >
                                {isSyncing ? 'Syncing...' : 'Sync Now'}
                            </Button>
                        )}
                        <Button
                            onClick={handleGoOnline}
                            variant="outline"
                            className="text-xs"
                        >
                            Go Online
                        </Button>
                    </div>
                </div>
            </div>
        );
    }

    // Pending sync indicator (when online but has pending items)
    if (pendingSyncItems > 0) {
        return (
            <div className="bg-blue-50 border-l-4 border-blue-400 p-4">
                <div className="flex items-center justify-between">
                    <div className="flex">
                        <div className="flex-shrink-0">
                            <svg
                                className="h-5 w-5 text-blue-400"
                                viewBox="0 0 20 20"
                                fill="currentColor"
                            >
                                <path
                                    fillRule="evenodd"
                                    d="M4 2a1 1 0 011 1v2.101a7.002 7.002 0 0111.601 2.566 1 1 0 11-1.885.666A5.002 5.002 0 005.999 7H9a1 1 0 010 2H4a1 1 0 01-1-1V3a1 1 0 011-1zm.008 9.057a1 1 0 011.276.61A5.002 5.002 0 0014.001 13H11a1 1 0 110-2h5a1 1 0 011 1v5a1 1 0 11-2 0v-2.101a7.002 7.002 0 01-11.601-2.566 1 1 0 01.61-1.276z"
                                    clipRule="evenodd"
                                />
                            </svg>
                        </div>
                        <div className="ml-3">
                            <p className="text-sm text-blue-700">
                                {pendingSyncItems} item(s) waiting to sync
                            </p>
                            {lastSyncTime && (
                                <p className="text-xs text-blue-600 mt-1">
                                    Last sync: {lastSyncTime.toLocaleString()}
                                </p>
                            )}
                        </div>
                    </div>
                    <Button
                        onClick={handleSync}
                        disabled={isSyncing}
                        variant="outline"
                        className="text-xs"
                    >
                        {isSyncing ? 'Syncing...' : 'Sync Now'}
                    </Button>
                </div>
            </div>
        );
    }

    return null;
};

// Enhanced error recovery component
export const ErrorRecoveryBanner: React.FC<{
    error?: Error;
    onRetry?: () => void;
    onDismiss?: () => void;
}> = ({ error, onRetry, onDismiss }) => {
    const { enableOfflineMode } = useOfflineMode();

    const handleOfflineMode = () => {
        enableOfflineMode();
        onDismiss?.();
    };

    if (!error) return null;

    return (
        <div className="bg-red-50 border border-red-200 rounded-md p-4 mb-4">
            <div className="flex">
                <div className="flex-shrink-0">
                    <svg
                        className="h-5 w-5 text-red-400"
                        viewBox="0 0 20 20"
                        fill="currentColor"
                    >
                        <path
                            fillRule="evenodd"
                            d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                            clipRule="evenodd"
                        />
                    </svg>
                </div>
                <div className="ml-3 flex-1">
                    <h3 className="text-sm font-medium text-red-800">
                        Something went wrong
                    </h3>
                    <p className="mt-1 text-sm text-red-700">
                        {error.message || 'An unexpected error occurred'}
                    </p>
                    <div className="mt-3 flex space-x-3">
                        {onRetry && (
                            <Button
                                onClick={onRetry}
                                variant="outline"
                                className="text-xs"
                            >
                                Try Again
                            </Button>
                        )}
                        <Button
                            onClick={handleOfflineMode}
                            variant="outline"
                            className="text-xs"
                        >
                            Work Offline
                        </Button>
                        {onDismiss && (
                            <Button
                                onClick={onDismiss}
                                variant="outline"
                                className="text-xs"
                            >
                                Dismiss
                            </Button>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};