import { useState, useEffect, useCallback } from 'react';

export interface OfflineCapabilities {
    canViewProfiles: boolean;
    canEditProfiles: boolean;
    canUploadFiles: boolean;
    canGenerateQuestions: boolean;
    canExportData: boolean;
    canSyncData: boolean;
}

export interface OfflineState {
    isOnline: boolean;
    isOfflineMode: boolean;
    capabilities: OfflineCapabilities;
    pendingSyncItems: number;
    lastSyncTime: Date | null;
}

const DEFAULT_CAPABILITIES: OfflineCapabilities = {
    canViewProfiles: true,
    canEditProfiles: true,
    canUploadFiles: false, // Requires server processing
    canGenerateQuestions: false, // Requires LLM service
    canExportData: true,
    canSyncData: false,
};

const OFFLINE_CAPABILITIES: OfflineCapabilities = {
    canViewProfiles: true,
    canEditProfiles: true,
    canUploadFiles: false,
    canGenerateQuestions: false,
    canExportData: true,
    canSyncData: false,
};

export function useOfflineMode() {
    const [state, setState] = useState<OfflineState>(() => {
        const isOnline = navigator.onLine;
        const isOfflineMode = localStorage.getItem('offlineMode') === 'true';

        return {
            isOnline,
            isOfflineMode,
            capabilities: isOnline && !isOfflineMode ? DEFAULT_CAPABILITIES : OFFLINE_CAPABILITIES,
            pendingSyncItems: getPendingSyncCount(),
            lastSyncTime: getLastSyncTime(),
        };
    });

    // Update online status
    const updateOnlineStatus = useCallback(() => {
        const isOnline = navigator.onLine;
        setState(prev => ({
            ...prev,
            isOnline,
            capabilities: isOnline && !prev.isOfflineMode ? DEFAULT_CAPABILITIES : OFFLINE_CAPABILITIES,
        }));
    }, []);

    // Toggle offline mode
    const toggleOfflineMode = useCallback(() => {
        setState(prev => {
            const newOfflineMode = !prev.isOfflineMode;
            localStorage.setItem('offlineMode', newOfflineMode.toString());

            return {
                ...prev,
                isOfflineMode: newOfflineMode,
                capabilities: prev.isOnline && !newOfflineMode ? DEFAULT_CAPABILITIES : OFFLINE_CAPABILITIES,
            };
        });
    }, []);

    // Enable offline mode
    const enableOfflineMode = useCallback(() => {
        localStorage.setItem('offlineMode', 'true');
        setState(prev => ({
            ...prev,
            isOfflineMode: true,
            capabilities: OFFLINE_CAPABILITIES,
        }));
    }, []);

    // Disable offline mode
    const disableOfflineMode = useCallback(() => {
        localStorage.setItem('offlineMode', 'false');
        setState(prev => ({
            ...prev,
            isOfflineMode: false,
            capabilities: prev.isOnline ? DEFAULT_CAPABILITIES : OFFLINE_CAPABILITIES,
        }));
    }, []);

    // Sync pending data
    const syncPendingData = useCallback(async () => {
        if (!state.isOnline || state.isOfflineMode) {
            return false;
        }

        try {
            const pendingItems = getPendingItems();
            let syncedCount = 0;

            for (const item of pendingItems) {
                try {
                    await syncItem(item);
                    removePendingItem(item.id);
                    syncedCount++;
                } catch (error) {
                    console.error('Failed to sync item:', item.id, error);
                    // Continue with other items
                }
            }

            const newLastSyncTime = new Date();
            localStorage.setItem('lastSyncTime', newLastSyncTime.toISOString());

            setState(prev => ({
                ...prev,
                pendingSyncItems: getPendingSyncCount(),
                lastSyncTime: newLastSyncTime,
            }));

            return syncedCount > 0;
        } catch (error) {
            console.error('Sync failed:', error);
            return false;
        }
    }, [state.isOnline, state.isOfflineMode]);

    // Add item to pending sync
    const addToPendingSync = useCallback((item: any) => {
        const pendingItems = getPendingItems();
        const newItem = {
            id: `${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
            timestamp: new Date().toISOString(),
            type: item.type,
            data: item.data,
        };

        pendingItems.push(newItem);
        localStorage.setItem('pendingSyncItems', JSON.stringify(pendingItems));

        setState(prev => ({
            ...prev,
            pendingSyncItems: pendingItems.length,
        }));
    }, []);

    // Check if feature is available
    const isFeatureAvailable = useCallback((feature: keyof OfflineCapabilities) => {
        return state.capabilities[feature];
    }, [state.capabilities]);

    // Get offline message for unavailable features
    const getOfflineMessage = useCallback((feature: keyof OfflineCapabilities) => {
        if (isFeatureAvailable(feature)) {
            return null;
        }

        const messages = {
            canUploadFiles: 'File upload is not available offline. Please connect to the internet to upload files.',
            canGenerateQuestions: 'Question generation requires an internet connection. Please go online to generate new questions.',
            canSyncData: 'Data synchronization is not available offline. Changes will be synced when you go online.',
        };

        return messages[feature] || 'This feature is not available offline.';
    }, [isFeatureAvailable]);

    useEffect(() => {
        // Listen for online/offline events
        window.addEventListener('online', updateOnlineStatus);
        window.addEventListener('offline', updateOnlineStatus);

        // Auto-sync when coming online
        if (state.isOnline && !state.isOfflineMode && state.pendingSyncItems > 0) {
            syncPendingData();
        }

        return () => {
            window.removeEventListener('online', updateOnlineStatus);
            window.removeEventListener('offline', updateOnlineStatus);
        };
    }, [updateOnlineStatus, syncPendingData, state.isOnline, state.isOfflineMode, state.pendingSyncItems]);

    return {
        ...state,
        toggleOfflineMode,
        enableOfflineMode,
        disableOfflineMode,
        syncPendingData,
        addToPendingSync,
        isFeatureAvailable,
        getOfflineMessage,
    };
}

// Utility functions
function getPendingSyncCount(): number {
    try {
        const items = JSON.parse(localStorage.getItem('pendingSyncItems') || '[]');
        return items.length;
    } catch {
        return 0;
    }
}

function getLastSyncTime(): Date | null {
    try {
        const timestamp = localStorage.getItem('lastSyncTime');
        return timestamp ? new Date(timestamp) : null;
    } catch {
        return null;
    }
}

function getPendingItems(): any[] {
    try {
        return JSON.parse(localStorage.getItem('pendingSyncItems') || '[]');
    } catch {
        return [];
    }
}

function removePendingItem(id: string): void {
    try {
        const items = getPendingItems();
        const filteredItems = items.filter(item => item.id !== id);
        localStorage.setItem('pendingSyncItems', JSON.stringify(filteredItems));
    } catch {
        // Ignore errors
    }
}

async function syncItem(item: any): Promise<void> {
    const { type, data } = item;

    switch (type) {
        case 'profile':
            await syncProfile(data);
            break;
        case 'document':
            await syncDocument(data);
            break;
        case 'questionnaire':
            await syncQuestionnaire(data);
            break;
        default:
            throw new Error(`Unknown sync item type: ${type}`);
    }
}

async function syncProfile(profileData: any): Promise<void> {
    const response = await fetch('/api/v1/profiles', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(profileData),
    });

    if (!response.ok) {
        throw new Error(`Failed to sync profile: ${response.status}`);
    }
}

async function syncDocument(documentData: any): Promise<void> {
    const formData = new FormData();
    formData.append('file', documentData.file);
    formData.append('metadata', JSON.stringify(documentData.metadata));

    const response = await fetch('/api/v1/documents/upload', {
        method: 'POST',
        body: formData,
    });

    if (!response.ok) {
        throw new Error(`Failed to sync document: ${response.status}`);
    }
}

async function syncQuestionnaire(questionnaireData: any): Promise<void> {
    const response = await fetch('/api/v1/questionnaires', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(questionnaireData),
    });

    if (!response.ok) {
        throw new Error(`Failed to sync questionnaire: ${response.status}`);
    }
}