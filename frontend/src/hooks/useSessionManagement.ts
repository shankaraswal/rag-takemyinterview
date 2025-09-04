import { useState, useEffect, useCallback, useRef } from 'react';
import sessionService, { SessionData } from '../services/sessionService';

interface UseSessionManagementOptions {
    autoSaveInterval?: number; // milliseconds
    enableOfflineMode?: boolean;
    sessionKey?: string;
}

interface SessionState {
    sessionId: string | null;
    isLoading: boolean;
    error: string | null;
    isOnline: boolean;
    lastSaved: Date | null;
    isDirty: boolean;
}

export function useSessionManagement<T>(
    initialData: T,
    options: UseSessionManagementOptions = {}
) {
    const {
        autoSaveInterval = 30000, // 30 seconds
        enableOfflineMode = true,
        sessionKey = 'default'
    } = options;

    const [data, setData] = useState<T>(initialData);
    const [state, setState] = useState<SessionState>({
        sessionId: null,
        isLoading: false,
        error: null,
        isOnline: navigator.onLine,
        lastSaved: null,
        isDirty: false
    });

    const autoSaveRef = useRef<(() => void) | null>(null);
    const dataRef = useRef<T>(data);

    // Update ref when data changes
    useEffect(() => {
        dataRef.current = data;
        setState(prev => ({ ...prev, isDirty: true }));
    }, [data]);

    // Monitor online status
    useEffect(() => {
        const handleOnline = () => {
            setState(prev => ({ ...prev, isOnline: true }));
            if (enableOfflineMode) {
                syncOfflineData();
            }
        };

        const handleOffline = () => {
            setState(prev => ({ ...prev, isOnline: false }));
        };

        window.addEventListener('online', handleOnline);
        window.addEventListener('offline', handleOffline);

        return () => {
            window.removeEventListener('online', handleOnline);
            window.removeEventListener('offline', handleOffline);
        };
    }, [enableOfflineMode]);

    // Initialize session
    const initializeSession = useCallback(async (sessionData?: T) => {
        try {
            setState(prev => ({ ...prev, isLoading: true, error: null }));

            const dataToSave = sessionData || dataRef.current;
            const session = await sessionService.createSession({
                key: sessionKey,
                data: dataToSave,
                timestamp: new Date().toISOString()
            });

            setState(prev => ({
                ...prev,
                sessionId: session.id,
                isLoading: false,
                lastSaved: new Date(),
                isDirty: false
            }));

            // Start auto-save
            if (autoSaveInterval > 0) {
                autoSaveRef.current = sessionService.startAutoSave(
                    session.id,
                    () => ({
                        key: sessionKey,
                        data: dataRef.current,
                        timestamp: new Date().toISOString()
                    }),
                    autoSaveInterval
                );
            }

            return session.id;
        } catch (error) {
            setState(prev => ({
                ...prev,
                isLoading: false,
                error: error instanceof Error ? error.message : 'Failed to initialize session'
            }));
            return null;
        }
    }, [sessionKey, autoSaveInterval]);

    // Load existing session
    const loadSession = useCallback(async (sessionId: string) => {
        try {
            setState(prev => ({ ...prev, isLoading: true, error: null }));

            const session = await sessionService.getSession(sessionId);
            if (session && session.data) {
                setData(session.data.data || initialData);
                setState(prev => ({
                    ...prev,
                    sessionId: session.id,
                    isLoading: false,
                    lastSaved: new Date(session.updatedAt || session.createdAt),
                    isDirty: false
                }));

                // Start auto-save
                if (autoSaveInterval > 0) {
                    autoSaveRef.current = sessionService.startAutoSave(
                        session.id,
                        () => ({
                            key: sessionKey,
                            data: dataRef.current,
                            timestamp: new Date().toISOString()
                        }),
                        autoSaveInterval
                    );
                }

                return session.data.data;
            } else {
                throw new Error('Session not found or expired');
            }
        } catch (error) {
            setState(prev => ({
                ...prev,
                isLoading: false,
                error: error instanceof Error ? error.message : 'Failed to load session'
            }));
            return null;
        }
    }, [initialData, sessionKey, autoSaveInterval]);

    // Save session manually
    const saveSession = useCallback(async (sessionData?: T) => {
        if (!state.sessionId) {
            return await initializeSession(sessionData);
        }

        try {
            setState(prev => ({ ...prev, isLoading: true, error: null }));

            const dataToSave = sessionData || dataRef.current;
            const updatedSession = await sessionService.updateSession(
                state.sessionId,
                {
                    key: sessionKey,
                    data: dataToSave,
                    timestamp: new Date().toISOString()
                }
            );

            if (updatedSession) {
                setState(prev => ({
                    ...prev,
                    isLoading: false,
                    lastSaved: new Date(),
                    isDirty: false
                }));
                return updatedSession.id;
            } else {
                throw new Error('Failed to update session');
            }
        } catch (error) {
            setState(prev => ({
                ...prev,
                isLoading: false,
                error: error instanceof Error ? error.message : 'Failed to save session'
            }));
            return null;
        }
    }, [state.sessionId, sessionKey, initializeSession]);

    // Delete session
    const deleteSession = useCallback(async () => {
        if (!state.sessionId) return false;

        try {
            setState(prev => ({ ...prev, isLoading: true, error: null }));

            const success = await sessionService.deleteSession(state.sessionId);

            if (success) {
                setState(prev => ({
                    ...prev,
                    sessionId: null,
                    isLoading: false,
                    lastSaved: null,
                    isDirty: false
                }));

                // Stop auto-save
                if (autoSaveRef.current) {
                    autoSaveRef.current();
                    autoSaveRef.current = null;
                }
            }

            return success;
        } catch (error) {
            setState(prev => ({
                ...prev,
                isLoading: false,
                error: error instanceof Error ? error.message : 'Failed to delete session'
            }));
            return false;
        }
    }, [state.sessionId]);

    // Sync offline data
    const syncOfflineData = useCallback(async () => {
        if (!enableOfflineMode || !state.isOnline) return;

        try {
            await sessionService.syncOfflineData();
        } catch (error) {
            console.error('Failed to sync offline data:', error);
        }
    }, [enableOfflineMode, state.isOnline]);

    // Save for offline use
    const saveOffline = useCallback(async (userId: string, dataType: string = sessionKey) => {
        try {
            await sessionService.saveOfflineData(userId, dataType, dataRef.current);
            return true;
        } catch (error) {
            console.error('Failed to save offline data:', error);
            return false;
        }
    }, [sessionKey]);

    // Load from offline storage
    const loadOffline = useCallback(async (userId: string, dataType: string = sessionKey) => {
        try {
            const offlineData = await sessionService.loadOfflineData(userId, dataType);
            if (offlineData) {
                setData(offlineData);
                setState(prev => ({ ...prev, isDirty: true }));
                return offlineData;
            }
            return null;
        } catch (error) {
            console.error('Failed to load offline data:', error);
            return null;
        }
    }, [sessionKey]);

    // Cleanup on unmount
    useEffect(() => {
        return () => {
            if (autoSaveRef.current) {
                autoSaveRef.current();
            }
        };
    }, []);

    // Auto-initialize session on first data change
    useEffect(() => {
        if (state.isDirty && !state.sessionId && !state.isLoading) {
            initializeSession();
        }
    }, [state.isDirty, state.sessionId, state.isLoading, initializeSession]);

    return {
        // Data
        data,
        setData,

        // Session state
        sessionId: state.sessionId,
        isLoading: state.isLoading,
        error: state.error,
        isOnline: state.isOnline,
        lastSaved: state.lastSaved,
        isDirty: state.isDirty,

        // Session actions
        initializeSession,
        loadSession,
        saveSession,
        deleteSession,

        // Offline actions
        saveOffline,
        loadOffline,
        syncOfflineData,

        // Utilities
        clearError: () => setState(prev => ({ ...prev, error: null })),
        markClean: () => setState(prev => ({ ...prev, isDirty: false }))
    };
}