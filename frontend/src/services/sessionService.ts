/**
 * Session service for managing user sessions and offline functionality
 */

export interface SessionData {
    id: string;
    data: any;
    expiresAt: string;
    createdAt: string;
    updatedAt?: string;
}

export interface OfflineDataFile {
    filename: string;
    dataType: string;
    savedAt: string;
    size: number;
    path: string;
}

export interface SessionStatistics {
    totalSessions: number;
    activeSessions: number;
    expiredSessions: number;
    oldestSessionDate: string | null;
    newestSessionDate: string | null;
}

class SessionService {
    private baseUrl: string;
    private localStoragePrefix: string;

    constructor(baseUrl: string = '/api/v1/sessions') {
        this.baseUrl = baseUrl;
        this.localStoragePrefix = 'rag_interview_prep_';
    }

    /**
     * Create a new session
     */
    async createSession(sessionData: any): Promise<SessionData> {
        try {
            const response = await fetch(this.baseUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(sessionData),
            });

            if (!response.ok) {
                throw new Error(`Failed to create session: ${response.statusText}`);
            }

            const result = await response.json();

            // Also save to local storage as backup
            this.saveToLocalStorage('current_session', result.data);

            return result.data;
        } catch (error) {
            console.error('Error creating session:', error);

            // Fallback to local storage
            const localSession = this.createLocalSession(sessionData);
            return localSession;
        }
    }

    /**
     * Get session by ID
     */
    async getSession(sessionId: string): Promise<SessionData | null> {
        try {
            const response = await fetch(`${this.baseUrl}/${sessionId}`);

            if (response.status === 404) {
                return null;
            }

            if (!response.ok) {
                throw new Error(`Failed to get session: ${response.statusText}`);
            }

            const result = await response.json();
            return result.data;
        } catch (error) {
            console.error('Error getting session:', error);

            // Fallback to local storage
            return this.getFromLocalStorage(`session_${sessionId}`);
        }
    }

    /**
     * Update session data
     */
    async updateSession(
        sessionId: string,
        sessionData: any,
        extendExpiry: boolean = true
    ): Promise<SessionData | null> {
        try {
            const params = new URLSearchParams();
            if (extendExpiry !== undefined) {
                params.append('extend_expiry', extendExpiry.toString());
            }

            const response = await fetch(`${this.baseUrl}/${sessionId}?${params.toString()}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(sessionData),
            });

            if (response.status === 404) {
                return null;
            }

            if (!response.ok) {
                throw new Error(`Failed to update session: ${response.statusText}`);
            }

            const result = await response.json();

            // Update local storage backup
            this.saveToLocalStorage(`session_${sessionId}`, result.data);
            this.saveToLocalStorage('current_session', result.data);

            return result.data;
        } catch (error) {
            console.error('Error updating session:', error);

            // Fallback to local storage
            const localSession = this.updateLocalSession(sessionId, sessionData);
            return localSession;
        }
    }

    /**
     * Delete session
     */
    async deleteSession(sessionId: string): Promise<boolean> {
        try {
            const response = await fetch(`${this.baseUrl}/${sessionId}`, {
                method: 'DELETE',
            });

            if (response.status === 404) {
                return false;
            }

            if (!response.ok) {
                throw new Error(`Failed to delete session: ${response.statusText}`);
            }

            // Remove from local storage
            this.removeFromLocalStorage(`session_${sessionId}`);

            return true;
        } catch (error) {
            console.error('Error deleting session:', error);

            // Remove from local storage anyway
            this.removeFromLocalStorage(`session_${sessionId}`);
            return false;
        }
    }

    /**
     * List all sessions
     */
    async listSessions(includeExpired: boolean = false, limit: number = 100): Promise<SessionData[]> {
        try {
            const params = new URLSearchParams();
            params.append('include_expired', includeExpired.toString());
            params.append('limit', limit.toString());

            const response = await fetch(`${this.baseUrl}?${params.toString()}`);

            if (!response.ok) {
                throw new Error(`Failed to list sessions: ${response.statusText}`);
            }

            const result = await response.json();
            return result.data;
        } catch (error) {
            console.error('Error listing sessions:', error);
            return [];
        }
    }

    /**
     * Extend session expiry
     */
    async extendSession(sessionId: string, hours: number = 24): Promise<SessionData | null> {
        try {
            const params = new URLSearchParams();
            params.append('hours', hours.toString());

            const response = await fetch(`${this.baseUrl}/${sessionId}/extend?${params.toString()}`, {
                method: 'POST',
            });

            if (response.status === 404) {
                return null;
            }

            if (!response.ok) {
                throw new Error(`Failed to extend session: ${response.statusText}`);
            }

            const result = await response.json();
            return result.data;
        } catch (error) {
            console.error('Error extending session:', error);
            return null;
        }
    }

    /**
     * Get session statistics
     */
    async getSessionStatistics(): Promise<SessionStatistics | null> {
        try {
            const response = await fetch(`${this.baseUrl}/statistics`);

            if (!response.ok) {
                throw new Error(`Failed to get session statistics: ${response.statusText}`);
            }

            const result = await response.json();
            return result.data;
        } catch (error) {
            console.error('Error getting session statistics:', error);
            return null;
        }
    }

    /**
     * Save data for offline use
     */
    async saveOfflineData(userId: string, dataType: string, data: any): Promise<string | null> {
        try {
            const response = await fetch(`${this.baseUrl}/offline/${userId}/${dataType}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data),
            });

            if (!response.ok) {
                throw new Error(`Failed to save offline data: ${response.statusText}`);
            }

            const result = await response.json();

            // Also save to local storage
            this.saveToLocalStorage(`offline_${userId}_${dataType}`, data);

            return result.data.file_path;
        } catch (error) {
            console.error('Error saving offline data:', error);

            // Fallback to local storage only
            this.saveToLocalStorage(`offline_${userId}_${dataType}`, data);
            return null;
        }
    }

    /**
     * Load offline data
     */
    async loadOfflineData(userId: string, dataType: string): Promise<any | null> {
        try {
            const response = await fetch(`${this.baseUrl}/offline/${userId}/${dataType}`);

            if (response.status === 404) {
                // Try local storage fallback
                return this.getFromLocalStorage(`offline_${userId}_${dataType}`);
            }

            if (!response.ok) {
                throw new Error(`Failed to load offline data: ${response.statusText}`);
            }

            const result = await response.json();
            return result.data;
        } catch (error) {
            console.error('Error loading offline data:', error);

            // Fallback to local storage
            return this.getFromLocalStorage(`offline_${userId}_${dataType}`);
        }
    }

    /**
     * List offline data files
     */
    async listOfflineData(userId: string): Promise<OfflineDataFile[]> {
        try {
            const response = await fetch(`${this.baseUrl}/offline/${userId}`);

            if (!response.ok) {
                throw new Error(`Failed to list offline data: ${response.statusText}`);
            }

            const result = await response.json();
            return result.data;
        } catch (error) {
            console.error('Error listing offline data:', error);
            return [];
        }
    }

    /**
     * Auto-save functionality
     */
    startAutoSave(
        sessionId: string,
        getData: () => any,
        intervalMs: number = 30000
    ): () => void {
        const interval = setInterval(async () => {
            try {
                const data = getData();
                if (data) {
                    await this.updateSession(sessionId, data);
                    console.log('Auto-saved session data');
                }
            } catch (error) {
                console.error('Auto-save failed:', error);
            }
        }, intervalMs);

        // Return cleanup function
        return () => clearInterval(interval);
    }

    /**
     * Check if offline mode is available
     */
    isOfflineMode(): boolean {
        return !navigator.onLine;
    }

    /**
     * Local storage fallback methods
     */
    private createLocalSession(sessionData: any): SessionData {
        const sessionId = this.generateId();
        const session: SessionData = {
            id: sessionId,
            data: sessionData,
            expiresAt: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(), // 24 hours
            createdAt: new Date().toISOString(),
        };

        this.saveToLocalStorage(`session_${sessionId}`, session);
        return session;
    }

    private updateLocalSession(sessionId: string, sessionData: any): SessionData | null {
        const existing = this.getFromLocalStorage(`session_${sessionId}`);
        if (!existing) return null;

        const updated: SessionData = {
            ...existing,
            data: sessionData,
            updatedAt: new Date().toISOString(),
        };

        this.saveToLocalStorage(`session_${sessionId}`, updated);
        return updated;
    }

    private saveToLocalStorage(key: string, data: any): void {
        try {
            const prefixedKey = this.localStoragePrefix + key;
            localStorage.setItem(prefixedKey, JSON.stringify(data));
        } catch (error) {
            console.error('Error saving to local storage:', error);
        }
    }

    private getFromLocalStorage(key: string): any | null {
        try {
            const prefixedKey = this.localStoragePrefix + key;
            const item = localStorage.getItem(prefixedKey);
            return item ? JSON.parse(item) : null;
        } catch (error) {
            console.error('Error getting from local storage:', error);
            return null;
        }
    }

    private removeFromLocalStorage(key: string): void {
        try {
            const prefixedKey = this.localStoragePrefix + key;
            localStorage.removeItem(prefixedKey);
        } catch (error) {
            console.error('Error removing from local storage:', error);
        }
    }

    private generateId(): string {
        return Math.random().toString(36).substr(2, 9) + Date.now().toString(36);
    }

    /**
     * Sync local data with server when online
     */
    async syncOfflineData(): Promise<void> {
        if (this.isOfflineMode()) return;

        try {
            // Get all local storage items with our prefix
            const localItems: { [key: string]: any } = {};

            for (let i = 0; i < localStorage.length; i++) {
                const key = localStorage.key(i);
                if (key && key.startsWith(this.localStoragePrefix)) {
                    const cleanKey = key.replace(this.localStoragePrefix, '');
                    const value = this.getFromLocalStorage(cleanKey);
                    if (value) {
                        localItems[cleanKey] = value;
                    }
                }
            }

            // Sync sessions
            for (const [key, value] of Object.entries(localItems)) {
                if (key.startsWith('session_') && key !== 'current_session') {
                    try {
                        await this.updateSession(value.id, value.data);
                    } catch (error) {
                        console.error(`Failed to sync session ${key}:`, error);
                    }
                }
            }

            console.log('Offline data sync completed');
        } catch (error) {
            console.error('Error syncing offline data:', error);
        }
    }
}

// Create singleton instance
export const sessionService = new SessionService();
export default sessionService;