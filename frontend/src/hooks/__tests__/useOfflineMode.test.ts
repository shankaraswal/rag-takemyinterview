import { describe, it, expect, beforeEach, vi, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useOfflineMode } from '../useOfflineMode';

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
const navigatorMock = {
    onLine: true,
};
Object.defineProperty(window, 'navigator', {
    value: navigatorMock,
    configurable: true,
});

// Mock fetch
global.fetch = vi.fn();

describe('useOfflineMode', () => {
    beforeEach(() => {
        vi.clearAllMocks();
        localStorageMock.getItem.mockReturnValue(null);
        navigatorMock.onLine = true;
        (fetch as any).mockResolvedValue(new Response('{}', { status: 200 }));
    });

    afterEach(() => {
        vi.restoreAllMocks();
    });

    it('should initialize with online state', () => {
        const { result } = renderHook(() => useOfflineMode());

        expect(result.current.isOnline).toBe(true);
        expect(result.current.isOfflineMode).toBe(false);
        expect(result.current.capabilities.canUploadFiles).toBe(false); // Requires server
        expect(result.current.capabilities.canGenerateQuestions).toBe(false); // Requires LLM
        expect(result.current.capabilities.canViewProfiles).toBe(true);
        expect(result.current.capabilities.canEditProfiles).toBe(true);
        expect(result.current.capabilities.canExportData).toBe(true);
    });

    it('should initialize with offline mode when stored in localStorage', () => {
        localStorageMock.getItem.mockReturnValue('true');

        const { result } = renderHook(() => useOfflineMode());

        expect(result.current.isOfflineMode).toBe(true);
        expect(result.current.capabilities.canUploadFiles).toBe(false);
        expect(result.current.capabilities.canGenerateQuestions).toBe(false);
    });

    it('should initialize with offline state when navigator is offline', () => {
        navigatorMock.onLine = false;

        const { result } = renderHook(() => useOfflineMode());

        expect(result.current.isOnline).toBe(false);
        expect(result.current.capabilities.canUploadFiles).toBe(false);
        expect(result.current.capabilities.canGenerateQuestions).toBe(false);
    });

    it('should toggle offline mode', () => {
        const { result } = renderHook(() => useOfflineMode());

        act(() => {
            result.current.toggleOfflineMode();
        });

        expect(result.current.isOfflineMode).toBe(true);
        expect(localStorageMock.setItem).toHaveBeenCalledWith('offlineMode', 'true');

        act(() => {
            result.current.toggleOfflineMode();
        });

        expect(result.current.isOfflineMode).toBe(false);
        expect(localStorageMock.setItem).toHaveBeenCalledWith('offlineMode', 'false');
    });

    it('should enable offline mode', () => {
        const { result } = renderHook(() => useOfflineMode());

        act(() => {
            result.current.enableOfflineMode();
        });

        expect(result.current.isOfflineMode).toBe(true);
        expect(localStorageMock.setItem).toHaveBeenCalledWith('offlineMode', 'true');
    });

    it('should disable offline mode', () => {
        localStorageMock.getItem.mockReturnValue('true');
        const { result } = renderHook(() => useOfflineMode());

        act(() => {
            result.current.disableOfflineMode();
        });

        expect(result.current.isOfflineMode).toBe(false);
        expect(localStorageMock.setItem).toHaveBeenCalledWith('offlineMode', 'false');
    });

    it('should handle online/offline events', () => {
        const { result } = renderHook(() => useOfflineMode());

        // Simulate going offline
        act(() => {
            navigatorMock.onLine = false;
            window.dispatchEvent(new Event('offline'));
        });

        expect(result.current.isOnline).toBe(false);

        // Simulate coming online
        act(() => {
            navigatorMock.onLine = true;
            window.dispatchEvent(new Event('online'));
        });

        expect(result.current.isOnline).toBe(true);
    });

    it('should check feature availability correctly', () => {
        const { result } = renderHook(() => useOfflineMode());

        expect(result.current.isFeatureAvailable('canViewProfiles')).toBe(true);
        expect(result.current.isFeatureAvailable('canUploadFiles')).toBe(false);
        expect(result.current.isFeatureAvailable('canGenerateQuestions')).toBe(false);

        // Enable offline mode
        act(() => {
            result.current.enableOfflineMode();
        });

        expect(result.current.isFeatureAvailable('canViewProfiles')).toBe(true);
        expect(result.current.isFeatureAvailable('canUploadFiles')).toBe(false);
        expect(result.current.isFeatureAvailable('canGenerateQuestions')).toBe(false);
    });

    it('should provide appropriate offline messages', () => {
        const { result } = renderHook(() => useOfflineMode());

        expect(result.current.getOfflineMessage('canViewProfiles')).toBe(null);
        expect(result.current.getOfflineMessage('canUploadFiles')).toContain('not available offline');
        expect(result.current.getOfflineMessage('canGenerateQuestions')).toContain('internet connection');
    });

    it('should add items to pending sync', () => {
        localStorageMock.getItem.mockReturnValue('[]');
        const { result } = renderHook(() => useOfflineMode());

        const testItem = {
            type: 'profile',
            data: { name: 'Test User' }
        };

        act(() => {
            result.current.addToPendingSync(testItem);
        });

        expect(localStorageMock.setItem).toHaveBeenCalledWith(
            'pendingSyncItems',
            expect.stringContaining('profile')
        );
        expect(result.current.pendingSyncItems).toBe(1);
    });

    it('should sync pending data when online', async () => {
        // Mock pending items
        const pendingItems = [
            {
                id: 'item1',
                type: 'profile',
                data: { name: 'Test User' },
                timestamp: new Date().toISOString()
            }
        ];
        localStorageMock.getItem.mockReturnValue(JSON.stringify(pendingItems));

        const { result } = renderHook(() => useOfflineMode());

        await act(async () => {
            const success = await result.current.syncPendingData();
            expect(success).toBe(true);
        });

        expect(fetch).toHaveBeenCalledWith('/api/v1/profiles', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ name: 'Test User' }),
        });
    });

    it('should not sync when offline', async () => {
        navigatorMock.onLine = false;
        const { result } = renderHook(() => useOfflineMode());

        await act(async () => {
            const success = await result.current.syncPendingData();
            expect(success).toBe(false);
        });

        expect(fetch).not.toHaveBeenCalled();
    });

    it('should not sync when in offline mode', async () => {
        localStorageMock.getItem.mockReturnValue('true');
        const { result } = renderHook(() => useOfflineMode());

        await act(async () => {
            const success = await result.current.syncPendingData();
            expect(success).toBe(false);
        });

        expect(fetch).not.toHaveBeenCalled();
    });

    it('should handle sync failures gracefully', async () => {
        const pendingItems = [
            {
                id: 'item1',
                type: 'profile',
                data: { name: 'Test User' },
                timestamp: new Date().toISOString()
            },
            {
                id: 'item2',
                type: 'profile',
                data: { name: 'Test User 2' },
                timestamp: new Date().toISOString()
            }
        ];
        localStorageMock.getItem.mockReturnValue(JSON.stringify(pendingItems));

        // Mock first call to fail, second to succeed
        (fetch as any)
            .mockRejectedValueOnce(new Error('Network error'))
            .mockResolvedValueOnce(new Response('{}', { status: 200 }));

        const { result } = renderHook(() => useOfflineMode());

        await act(async () => {
            const success = await result.current.syncPendingData();
            expect(success).toBe(true); // Should be true if at least one item synced
        });

        expect(fetch).toHaveBeenCalledTimes(2);
    });

    it('should auto-sync when coming online with pending items', async () => {
        const pendingItems = [
            {
                id: 'item1',
                type: 'profile',
                data: { name: 'Test User' },
                timestamp: new Date().toISOString()
            }
        ];
        localStorageMock.getItem.mockReturnValue(JSON.stringify(pendingItems));

        // Start offline
        navigatorMock.onLine = false;
        const { result } = renderHook(() => useOfflineMode());

        expect(result.current.pendingSyncItems).toBe(1);

        // Come online
        await act(async () => {
            navigatorMock.onLine = true;
            window.dispatchEvent(new Event('online'));

            // Wait for auto-sync
            await new Promise(resolve => setTimeout(resolve, 0));
        });

        expect(fetch).toHaveBeenCalled();
    });

    it('should handle different sync item types', async () => {
        const pendingItems = [
            {
                id: 'profile1',
                type: 'profile',
                data: { name: 'Test User' },
                timestamp: new Date().toISOString()
            },
            {
                id: 'doc1',
                type: 'document',
                data: { file: new File(['test'], 'test.txt'), metadata: {} },
                timestamp: new Date().toISOString()
            },
            {
                id: 'quest1',
                type: 'questionnaire',
                data: { questions: [] },
                timestamp: new Date().toISOString()
            }
        ];
        localStorageMock.getItem.mockReturnValue(JSON.stringify(pendingItems));

        const { result } = renderHook(() => useOfflineMode());

        await act(async () => {
            await result.current.syncPendingData();
        });

        // Should make calls for each item type
        expect(fetch).toHaveBeenCalledWith('/api/v1/profiles', expect.any(Object));
        expect(fetch).toHaveBeenCalledWith('/api/v1/documents/upload', expect.any(Object));
        expect(fetch).toHaveBeenCalledWith('/api/v1/questionnaires', expect.any(Object));
    });

    it('should track last sync time', async () => {
        const pendingItems = [
            {
                id: 'item1',
                type: 'profile',
                data: { name: 'Test User' },
                timestamp: new Date().toISOString()
            }
        ];
        localStorageMock.getItem.mockReturnValue(JSON.stringify(pendingItems));

        const { result } = renderHook(() => useOfflineMode());

        const beforeSync = result.current.lastSyncTime;

        await act(async () => {
            await result.current.syncPendingData();
        });

        expect(localStorageMock.setItem).toHaveBeenCalledWith(
            'lastSyncTime',
            expect.any(String)
        );
    });

    it('should handle localStorage errors gracefully', () => {
        localStorageMock.getItem.mockImplementation(() => {
            throw new Error('Storage error');
        });

        // Should not throw
        const { result } = renderHook(() => useOfflineMode());

        expect(result.current.pendingSyncItems).toBe(0);
        expect(result.current.lastSyncTime).toBe(null);
    });

    it('should handle JSON parsing errors gracefully', () => {
        localStorageMock.getItem.mockReturnValue('invalid json');

        const { result } = renderHook(() => useOfflineMode());

        expect(result.current.pendingSyncItems).toBe(0);
    });

    it('should update capabilities based on online status and offline mode', () => {
        const { result } = renderHook(() => useOfflineMode());

        // Online, not in offline mode
        expect(result.current.capabilities.canViewProfiles).toBe(true);
        expect(result.current.capabilities.canEditProfiles).toBe(true);
        expect(result.current.capabilities.canUploadFiles).toBe(false); // Still requires server
        expect(result.current.capabilities.canGenerateQuestions).toBe(false); // Still requires LLM

        // Go offline
        act(() => {
            navigatorMock.onLine = false;
            window.dispatchEvent(new Event('offline'));
        });

        expect(result.current.capabilities.canViewProfiles).toBe(true);
        expect(result.current.capabilities.canEditProfiles).toBe(true);
        expect(result.current.capabilities.canUploadFiles).toBe(false);
        expect(result.current.capabilities.canGenerateQuestions).toBe(false);

        // Come back online
        act(() => {
            navigatorMock.onLine = true;
            window.dispatchEvent(new Event('online'));
        });

        expect(result.current.capabilities.canViewProfiles).toBe(true);
        expect(result.current.capabilities.canEditProfiles).toBe(true);
        expect(result.current.capabilities.canUploadFiles).toBe(false); // Still requires server
        expect(result.current.capabilities.canGenerateQuestions).toBe(false); // Still requires LLM

        // Enable offline mode while online
        act(() => {
            result.current.enableOfflineMode();
        });

        expect(result.current.capabilities.canViewProfiles).toBe(true);
        expect(result.current.capabilities.canEditProfiles).toBe(true);
        expect(result.current.capabilities.canUploadFiles).toBe(false);
        expect(result.current.capabilities.canGenerateQuestions).toBe(false);
    });

    it('should clean up event listeners on unmount', () => {
        const removeEventListenerSpy = vi.spyOn(window, 'removeEventListener');

        const { unmount } = renderHook(() => useOfflineMode());

        unmount();

        expect(removeEventListenerSpy).toHaveBeenCalledWith('online', expect.any(Function));
        expect(removeEventListenerSpy).toHaveBeenCalledWith('offline', expect.any(Function));
    });
});