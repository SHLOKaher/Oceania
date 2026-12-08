/**
 * OCEANIA — ARGO In-Situ Observation Layer Manager
 * Integrates authentic ARGO autonomous profiling float positions, drift trajectories,
 * and vertical profile inspection into Cesium with zero simulated telemetry.
 * Adheres strictly to "The Globe is the Hero".
 */

class ArgoLayerManager {
    constructor(globeEngine, state) {
        this.globe = globeEngine;
        this.state = state;
        this.floatsMap = new Map();
        this.selectedFloatId = null;
        this.pointCollection = null;
        this.trajectoryPrimitive = null;
        this.clickHandler = null;
        this.isActive = false;

        this._setupStateSubscriptions();
    }

    _setupStateSubscriptions() {
        this.state.subscribe('currentVariable', (varId) => {
            if (varId === 'argo') {
                this.activateArgoMode();
            } else {
                this.deactivateArgoMode();
            }
        });
    }

    /**
     * Activate ARGO in-situ observation layer
     */
    async activateArgoMode() {
        this.isActive = true;
        console.log('📡 [ArgoLayerManager] Activating ARGO In-Situ Observation Layer...');

        this.state.set('layerStatus', 'IN_SITU_OBSERVATIONS');
        this.state.set('statusMessage', 'Connecting to ARGO Global Data Assembly Centre (GDAC)...');

        await this.loadFloats();
        this._setupGlobePicking();
    }

    /**
     * Deactivate ARGO mode and clear Cesium primitives
     */
    deactivateArgoMode() {
        this.isActive = false;
        this.clearFloats();
        this._removeGlobePicking();
    }

    /**
     * Fetch authentic float positions from FastAPI backend and render on Cesium
     */
    async loadFloats() {
        if (!this.globe || !this.globe.viewer || typeof Cesium === 'undefined') return;

        try {
            const res = await fetch('/api/argo/floats?limit=200');
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const data = await res.json();
            const floats = data.floats || [];

            this.clearFloats();

            // Create high-performance hardware-accelerated PointPrimitiveCollection
            this.pointCollection = this.globe.viewer.scene.primitives.add(new Cesium.PointPrimitiveCollection());

            floats.forEach((f) => {
                this.floatsMap.set(f.platform_id, f);

                const isBgc = f.sensors && f.sensors.some((s) => ['DOXY', 'CHLA', 'BBP700', 'PH'].includes(s));
                const color = isBgc
                    ? Cesium.Color.fromCssColorString('#38bdf8').withAlpha(0.9)
                    : Cesium.Color.fromCssColorString('#72c9d8').withAlpha(0.85);

                const point = this.pointCollection.add({
                    position: Cesium.Cartesian3.fromDegrees(f.latest_lon, f.latest_lat, 15000.0),
                    pixelSize: isBgc ? 7 : 6,
                    color: color,
                    outlineColor: Cesium.Color.fromCssColorString('#ffffff').withAlpha(0.7),
                    outlineWidth: 1,
                    id: `argo_${f.platform_id}`
                });
            });

            this.state.set('statusMessage', `ARGO: ${floats.length} Autonomous Profiling Floats Active (GDAC / Ifremer)`);
            console.log(`[ArgoLayerManager] Loaded and rendered ${floats.length} authentic ARGO floats.`);
        } catch (err) {
            console.warn('[ArgoLayerManager] Error loading ARGO float index:', err);
            this.state.set('statusMessage', 'ARGO GDAC connection standby.');
        }
    }

    /**
     * Setup screen-space click handling to select floats
     */
    _setupGlobePicking() {
        if (!this.globe || !this.globe.viewer || this.clickHandler) return;

        this.clickHandler = new Cesium.ScreenSpaceEventHandler(this.globe.viewer.scene.canvas);
        this.clickHandler.setInputAction((click) => {
            if (!this.isActive) return;

            const pickedObject = this.globe.viewer.scene.pick(click.position);
            if (Cesium.defined(pickedObject) && typeof pickedObject.id === 'string' && pickedObject.id.startsWith('argo_')) {
                const platformId = pickedObject.id.replace('argo_', '');
                this.selectFloat(platformId);
            }
        }, Cesium.ScreenSpaceEventType.LEFT_CLICK);
    }

    _removeGlobePicking() {
        if (this.clickHandler) {
            this.clickHandler.destroy();
            this.clickHandler = null;
        }
    }

    /**
     * Select a specific float platform by ID (fetching if necessary)
     */
    async selectFloatById(platformId) {
        if (!this.floatsMap.has(platformId)) {
            try {
                const res = await fetch(`/api/argo/floats/${platformId}`);
                if (res.ok) {
                    const fData = await res.json();
                    this.floatsMap.set(platformId, fData);
                }
            } catch (err) {
                console.warn('[ArgoLayerManager] Error loading float by ID:', err);
            }
        }
        await this.selectFloat(platformId);
    }

    /**
     * Select a specific float platform, display trajectory, and update status
     */
    async selectFloat(platformId) {
        const floatData = this.floatsMap.get(platformId);
        if (!floatData) return;

        this.selectedFloatId = platformId;
        console.log(`📡 [ArgoLayerManager] Selected ARGO Float WMO ${floatData.wmo_number} (${floatData.dac.toUpperCase()})`);

        const sensorsList = (floatData.sensors || []).join(', ');
        this.state.set('statusMessage', `ARGO Float WMO ${floatData.wmo_number} • ${floatData.dac.toUpperCase()} • Cycle ${floatData.latest_cycle} • ${floatData.basin} • Sensors: ${sensorsList}`);
        this.state.set('selectedArgoFloat', floatData);

        // Fetch and display authentic drift trajectory
        await this.showTrajectory(platformId);
    }

    /**
     * Fetch trajectory from backend and render as Cesium Polyline
     */
    async showTrajectory(platformId) {
        if (!this.globe || !this.globe.viewer || typeof Cesium === 'undefined') return;

        this.hideTrajectory();

        try {
            const res = await fetch(`/api/argo/floats/${platformId}/trajectory`);
            if (!res.ok) return;
            const trajPoints = await res.json();

            if (!trajPoints || trajPoints.length < 2) return;

            const positions = trajPoints.map((p) => Cesium.Cartesian3.fromDegrees(p.longitude, p.latitude, 10000.0));

            // Create trajectory polyline
            this.trajectoryPrimitive = this.globe.viewer.entities.add({
                name: `Trajectory WMO ${platformId}`,
                polyline: {
                    positions: positions,
                    width: 2.2,
                    material: new Cesium.PolylineGlowMaterialProperty({
                        glowPower: 0.25,
                        color: Cesium.Color.fromCssColorString('#fbbf24')
                    })
                }
            });

            console.log(`[ArgoLayerManager] Displayed ${trajPoints.length} trajectory points for WMO ${platformId}`);
        } catch (err) {
            console.warn('[ArgoLayerManager] Error loading trajectory:', err);
        }
    }

    hideTrajectory() {
        if (this.trajectoryPrimitive && this.globe && this.globe.viewer) {
            this.globe.viewer.entities.remove(this.trajectoryPrimitive);
            this.trajectoryPrimitive = null;
        }
    }

    /**
     * Clear all float markers and trajectories
     */
    clearFloats() {
        this.hideTrajectory();
        if (this.pointCollection && this.globe && this.globe.viewer) {
            this.globe.viewer.scene.primitives.remove(this.pointCollection);
            this.pointCollection = null;
        }
        this.floatsMap.clear();
        this.selectedFloatId = null;
    }
}

// Global Singleton Instance
window.argoLayerManager = new ArgoLayerManager(window.globeEngine, window.appState);
