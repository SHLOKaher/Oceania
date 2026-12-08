/**
 * OCEANIA — Centralized Application State Manager
 * Single reactive source of truth for UI, Timeline, and Data Architecture.
 */

class ApplicationState {
    constructor() {
        this._state = {
            currentVariable: 'salinity',
            currentDepth: 0,
            
            // Dynamic Timeline Temporal Range & Current Value
            // Configurable by future Copernicus ingestion in Step 3
            timelineStartDate: new Date(2025, 9, 1), // Default 1 Oct 2025
            timelineEndDate: new Date(2026, 8, 30),   // Default 30 Sep 2026
            currentDate: new Date(2026, 7, 21),       // Default 21 Aug 2026
            timelineStepDays: 7,                      // Step increment (days)

            sceneMode: '3D', // '3D' | '2D'
            layerOpacity: 0.85,
            layerVisible: true,
            argoTrajectoryEnabled: false,
            colorblindMode: false,
            layerStatus: 'NOT_CONNECTED',
            statusMessage: 'Copernicus Marine data provider will be connected in Step 3.'
        };

        this._listeners = new Map();
    }

    /**
     * Get snapshot of current state
     */
    get(key) {
        return this._state[key];
    }

    /**
     * Update a single state property and notify listeners
     */
    set(key, value) {
        if (this._state[key] === value) return;
        const previous = this._state[key];
        this._state[key] = value;
        this._notify(key, value, previous);
    }

    /**
     * Update multiple state properties atomically
     */
    update(updates) {
        Object.entries(updates).forEach(([key, value]) => {
            this.set(key, value);
        });
    }

    /**
     * Subscribe to state property changes
     */
    subscribe(key, callback) {
        if (!this._listeners.has(key)) {
            this._listeners.set(key, new Set());
        }
        this._listeners.get(key).add(callback);

        // Immediate invocation with current value
        callback(this._state[key], this._state[key]);

        // Return unsubscribe function
        return () => {
            const set = this._listeners.get(key);
            if (set) {
                set.delete(callback);
            }
        };
    }

    /**
     * Internal notification dispatcher
     */
    _notify(key, newValue, oldValue) {
        const callbacks = this._listeners.get(key);
        if (callbacks) {
            callbacks.forEach(cb => {
                try {
                    cb(newValue, oldValue);
                } catch (err) {
                    console.error(`[State Listener Error] on key "${key}":`, err);
                }
            });
        }
    }
}

// Global Singleton Instance
window.appState = new ApplicationState();
