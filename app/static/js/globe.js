/**
 * OCEANIA — CesiumJS 3-Tier Layered Scientific Globe Engine
 * Layer Architecture:
 * - Tier 0 (Bottom): Deep Ocean Bathymetry & Base Satellite Layer (ESRI World Imagery)
 * - Tier 1 (Middle): Dynamic Ocean Variable Layer (Salinity, Temp, Currents, BGC)
 * - Tier 2 (Top):    Crisp Continent Landscape, Topography & Real-Life Coastlines (ESRI World Reference)
 * Ensures variable layers NEVER encroach on landmasses while ocean and landscape remain distinct.
 */

class GlobeEngine {
    constructor() {
        this.viewer = null;
        this.baseOceanLayer = null;
        this.topLandscapeLayer = null;
        this.currentMode = '3D';
        this.currentTerrainStyle = 'satellite';
        this.currentQuality = 'HD';
        this.eventHandler = null;

        // Numerical coordinate state for smooth Anime.js interpolation
        this.coordState = {
            lon: 160.0,
            lat: 35.0,
            elev: 0
        };

        this.selectedPoint = null;
        this.isHoveringGlobe = false;
    }

    /**
     * Initialize Cesium Viewer with cinematic high-DPI rendering and 3-Tier Layering
     */
    async init(containerId = 'cesium-viewer') {
        const container = document.getElementById(containerId);
        if (!container) {
            console.error(`[GlobeEngine] Container #${containerId} not found.`);
            return null;
        }

        if (typeof Cesium === 'undefined') {
            console.warn('[GlobeEngine] Cesium library unavailable, initializing canvas fallback.');
            this._initFallback(container);
            return null;
        }

        try {
            Cesium.Ion.defaultAccessToken = '';

            // 1. Instantiate Cesium Viewer
            this.viewer = new Cesium.Viewer(containerId, {
                baseLayerPicker: false,
                geocoder: false,
                homeButton: false,
                infoBox: false,
                sceneModePicker: false,
                selectionIndicator: false,
                timeline: false,
                animation: false,
                navigationHelpButton: false,
                fullscreenButton: false,
                scene3DOnly: false,
                orderIndependentTranslucency: true,
                skyAtmosphere: new Cesium.SkyAtmosphere(),
            });

            // 2. Initialize 3-Tier Layer Hierarchy:
            // Tier 0 (Base Ocean/Globe) & Tier 2 (Top Landscape Reference)
            await this.initBaseLayer(this.currentTerrainStyle);
            await this.initTopLandscapeLayer();

            // 3. High-DPI Resolution & FXAA Antialiasing
            this.setQuality(this.currentQuality);
            this.viewer.scene.postProcessStages.fxaa.enabled = true;

            // 4. Cinematic Dynamic Lighting & Atmosphere
            this.viewer.scene.globe.enableLighting = true;
            this.viewer.scene.globe.showGroundAtmosphere = true;
            this.viewer.scene.globe.atmosphereLightIntensity = 9.5;
            this.viewer.scene.globe.lightingFadeInDistance = 25000000.0;
            this.viewer.scene.globe.lightingFadeOutDistance = 10000000.0;
            this.viewer.scene.globe.nightFadeInDistance = 10000000.0;
            this.viewer.scene.globe.nightFadeOutDistance = 45000000.0;
            this.viewer.scene.globe.baseColor = Cesium.Color.fromCssColorString('#020612');

            // 5. Deep True-Black Space & Atmospheric Fog
            this.viewer.scene.backgroundColor = Cesium.Color.fromCssColorString('#020612');
            this.viewer.scene.skyBox.show = true;
            this.viewer.scene.fog.enabled = true;
            this.viewer.scene.fog.density = 0.00012;
            this.viewer.scene.fog.screenSpaceErrorFactor = 2.0;

            // 6. Subtle Blue Earth Limb Glow
            if (this.viewer.scene.skyAtmosphere) {
                this.viewer.scene.skyAtmosphere.show = true;
                this.viewer.scene.skyAtmosphere.brightnessShift = 0.05;
                this.viewer.scene.skyAtmosphere.saturationShift = 0.25;
                this.viewer.scene.skyAtmosphere.hueShift = 0.0;
            }

            // 7. Sun Lighting Angle
            this.viewer.clock.currentTime = Cesium.JulianDate.fromIso8601('2026-08-21T11:00:00Z');
            this.viewer.clock.multiplier = 1;
            this.viewer.clock.shouldAnimate = false;

            // 8. Camera Framing the Global Ocean
            this.resetCamera();

            // 9. Contextual Globe Ray Picking & Interaction Handlers
            this._setupGlobeInteractions();

            // 10. Window Resize Handler
            window.addEventListener('resize', () => {
                if (this.viewer && !this.viewer.isDestroyed()) {
                    this.viewer.resize();
                }
            });

            console.log('🌍 [GlobeEngine] 3-Tier Layered Globe Engine initialized successfully.');
            return this.viewer;
        } catch (err) {
            console.error('[GlobeEngine] Initialization failed:', err);
            this._initFallback(container);
            return null;
        }
    }

    /**
     * Tier 0: Load & configure High-Resolution Base Imagery Provider (Index 0)
     */
    async initBaseLayer(style) {
        if (!this.viewer) return;

        try {
            let provider = null;

            if (style === 'satellite') {
                // High-resolution real-world satellite basemap (ESRI World Imagery)
                if (typeof Cesium.ArcGisMapServerImageryProvider.fromUrl === 'function') {
                    try {
                        provider = await Cesium.ArcGisMapServerImageryProvider.fromUrl(
                            'https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer',
                            { enablePickFeatures: false }
                        );
                    } catch (e) {
                        console.warn('[GlobeEngine] ArcGisMapServerImageryProvider failed, falling back to UrlTemplate:', e);
                    }
                }

                if (!provider) {
                    provider = new Cesium.UrlTemplateImageryProvider({
                        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
                        maximumLevel: 19,
                        credit: 'Esri, Maxar, Earthstar Geographics'
                    });
                }
            } else if (style === 'shaded-relief' || style === 'topo') {
                if (typeof Cesium.ArcGisMapServerImageryProvider.fromUrl === 'function') {
                    try {
                        provider = await Cesium.ArcGisMapServerImageryProvider.fromUrl(
                            'https://services.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer',
                            { enablePickFeatures: false }
                        );
                    } catch (e) {
                        console.warn(e);
                    }
                }

                if (!provider) {
                    provider = new Cesium.UrlTemplateImageryProvider({
                        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}',
                        maximumLevel: 17,
                        credit: 'Esri, USGS'
                    });
                }
            } else if (style === 'dark-matter') {
                provider = new Cesium.UrlTemplateImageryProvider({
                    url: 'https://basemaps.cartocdn.com/rastertiles/dark_all/{z}/{x}/{y}.png',
                    subdomains: ['a', 'b', 'c', 'd'],
                    maximumLevel: 18,
                    credit: 'CARTO, OpenStreetMap'
                });
            } else {
                provider = new Cesium.OpenStreetMapImageryProvider({
                    url: 'https://tile.openstreetmap.org/',
                    credit: 'OpenStreetMap'
                });
            }

            if (this.baseOceanLayer) {
                this.viewer.imageryLayers.remove(this.baseOceanLayer, true);
            }

            // Insert at bottom (index 0)
            this.baseOceanLayer = this.viewer.imageryLayers.addImageryProvider(provider, 0);
            if (this.baseOceanLayer) {
                this.baseOceanLayer.brightness = 1.15;
                this.baseOceanLayer.contrast = 1.25;
                this.baseOceanLayer.saturation = 1.25;
                this.baseOceanLayer.gamma = 1.05;
            }

            console.log(`🗺️ [GlobeEngine] Tier 0 Base layer loaded: ${style}`);
        } catch (err) {
            console.error('[GlobeEngine] Error setting base ocean layer:', err);
        }
    }

    /**
     * Tier 2: Load & configure Top Continent Landscape Reference Layer
     * Renders crisp coastlines, topography outlines, and borders ABOVE variable layers
     */
    async initTopLandscapeLayer() {
        if (!this.viewer) return;

        try {
            let refProvider = null;

            // Official ESRI World Boundaries and Places Reference Layer
            if (typeof Cesium.ArcGisMapServerImageryProvider.fromUrl === 'function') {
                try {
                    refProvider = await Cesium.ArcGisMapServerImageryProvider.fromUrl(
                        'https://services.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer',
                        { enablePickFeatures: false }
                    );
                } catch (e) {
                    console.warn('[GlobeEngine] Reference provider fromUrl failed, fallback to UrlTemplate:', e);
                }
            }

            if (!refProvider) {
                refProvider = new Cesium.UrlTemplateImageryProvider({
                    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}',
                    maximumLevel: 18,
                    credit: 'Esri, Garmin, HERE'
                });
            }

            if (this.topLandscapeLayer) {
                this.viewer.imageryLayers.remove(this.topLandscapeLayer, true);
            }

            // Add at top layer index
            this.topLandscapeLayer = this.viewer.imageryLayers.addImageryProvider(refProvider);
            if (this.topLandscapeLayer) {
                this.topLandscapeLayer.alpha = 0.88;
                this.topLandscapeLayer.brightness = 1.1;
                this.topLandscapeLayer.contrast = 1.3;
            }

            console.log('🏔️ [GlobeEngine] Tier 2 Top Landscape & Continental Reference layer active.');
        } catch (err) {
            console.warn('[GlobeEngine] Error configuring top landscape layer:', err);
        }
    }

    /**
     * Switch Base Terrain / Imagery Provider
     */
    async setBaseTerrain(style) {
        this.currentTerrainStyle = style;
        await this.initBaseLayer(style);
    }

    /**
     * Setup Contextual Ray Picking & Screen Space Event Handlers
     */
    _setupGlobeInteractions() {
        if (!this.viewer || !this.viewer.scene) return;

        const badge = document.getElementById('contextual-coord-badge');
        const latVal = document.getElementById('coord-lat-val');
        const lonVal = document.getElementById('coord-lon-val');
        const elevVal = document.getElementById('coord-elev-val');
        const parentContainer = document.getElementById('webgl') || document.getElementById('globe-container');

        this.eventHandler = new Cesium.ScreenSpaceEventHandler(this.viewer.scene.canvas);

        // MOUSE MOVE: Ray-pick real geographic coordinate & interpolate numbers smoothly
        this.eventHandler.setInputAction((movement) => {
            if (!this.viewer || !this.viewer.scene) return;

            const ray = this.viewer.camera.getPickRay(movement.endPosition);
            let cartesian = this.viewer.scene.globe.pick(ray, this.viewer.scene);

            if (!cartesian) {
                cartesian = this.viewer.scene.camera.pickEllipsoid(
                    movement.endPosition,
                    this.viewer.scene.globe.ellipsoid
                );
            }

            if (cartesian) {
                const carto = Cesium.Cartographic.fromCartesian(cartesian);
                const targetLon = Cesium.Math.toDegrees(carto.longitude);
                const targetLat = Cesium.Math.toDegrees(carto.latitude);
                const targetElev = Math.max(0, Math.round(carto.height));

                this.isHoveringGlobe = true;

                if (badge) {
                    badge.classList.remove('hidden');
                    const badgeX = Math.min(window.innerWidth - 200, Math.max(20, movement.endPosition.x + 18));
                    const badgeY = Math.min(window.innerHeight - 80, Math.max(20, movement.endPosition.y + 18));
                    badge.style.transform = `translate(${badgeX}px, ${badgeY}px)`;
                }

                if (window.oceaniaMotion) {
                    window.oceaniaMotion.interpolateCoordinates(
                        this.coordState,
                        targetLon,
                        targetLat,
                        targetElev,
                        (s) => this._renderCoordinateValues(s, latVal, lonVal, elevVal)
                    );
                } else {
                    this.coordState.lon = targetLon;
                    this.coordState.lat = targetLat;
                    this.coordState.elev = targetElev;
                    this._renderCoordinateValues(this.coordState, latVal, lonVal, elevVal);
                }
            } else {
                this.isHoveringGlobe = false;
                if (badge && !this.selectedPoint) {
                    badge.classList.add('hidden');
                }
            }
        }, Cesium.ScreenSpaceEventType.MOUSE_MOVE);

        // LEFT CLICK: Select location & create subtle ocean wave ripple
        this.eventHandler.setInputAction((click) => {
            if (!this.viewer || !this.viewer.scene) return;

            const ray = this.viewer.camera.getPickRay(click.position);
            const cartesian = this.viewer.scene.globe.pick(ray, this.viewer.scene) ||
                              this.viewer.scene.camera.pickEllipsoid(click.position, this.viewer.scene.globe.ellipsoid);

            if (cartesian) {
                const carto = Cesium.Cartographic.fromCartesian(cartesian);
                this.selectedPoint = {
                    lon: Cesium.Math.toDegrees(carto.longitude),
                    lat: Cesium.Math.toDegrees(carto.latitude)
                };

                if (window.appState) {
                    window.appState.set('selectedLocation', this.selectedPoint);
                    const pill = document.getElementById('btn-open-analytics-pill');
                    if (pill) pill.classList.remove('hidden');
                }

                if (window.oceaniaMotion && parentContainer) {
                    window.oceaniaMotion.createLocationRipple(
                        parentContainer,
                        click.position.x,
                        click.position.y
                    );
                }
            }
        }, Cesium.ScreenSpaceEventType.LEFT_CLICK);
    }

    _renderCoordinateValues(state, latElem, lonElem, elevElem) {
        if (!state) return;

        const latAbs = Math.abs(state.lat).toFixed(4);
        const latDir = state.lat >= 0 ? 'N' : 'S';
        const lonAbs = Math.abs(state.lon).toFixed(4);
        const lonDir = state.lon >= 0 ? 'E' : 'W';

        if (latElem) latElem.textContent = `${latAbs}° ${latDir}`;
        if (lonElem) lonElem.textContent = `${lonAbs}° ${lonDir}`;
        if (elevElem) elevElem.textContent = `${state.elev} m`;
    }

    /**
     * Switch Scene Mode between 3D Globe and 2D Planar Map
     */
    setSceneMode(mode) {
        if (!this.viewer || !this.viewer.scene) return;
        this.currentMode = mode;

        if (mode === '2D') {
            this.viewer.scene.morphTo2D(1.0);
            document.body.classList.add('mode-2d');
            console.log('🗺️ [GlobeEngine] Scene morphed to 2D Planar Map.');
        } else {
            this.viewer.scene.morphTo3D(1.0);
            document.body.classList.remove('mode-2d');
            console.log('🌐 [GlobeEngine] Scene morphed to 3D Spherical Globe.');
        }
    }

    /**
     * Switch rendering quality between HD and SD
     */
    setQuality(quality) {
        if (!this.viewer) return;
        this.currentQuality = quality;

        const dpr = window.devicePixelRatio || 1.0;
        if (quality === 'HD') {
            this.viewer.resolutionScale = Math.min(dpr, 1.5);
            this.viewer.scene.globe.maximumScreenSpaceError = 1.3;
        } else {
            this.viewer.resolutionScale = 0.85;
            this.viewer.scene.globe.maximumScreenSpaceError = 2.8;
        }
        console.log(`⚡ [GlobeEngine] Rendering quality set to ${quality}`);
    }

    /**
     * Smoothly fly camera to target geographic coordinate
     */
    flyTo(lat, lon, height = 6000000.0) {
        if (!this.viewer || !this.viewer.camera) return;
        this.viewer.camera.flyTo({
            destination: Cesium.Cartesian3.fromDegrees(lon, lat, height),
            duration: 1.6,
            easingFunction: Cesium.EasingFunction.QUADRATIC_OUT
        });
    }

    /**
     * Reset camera to default global ocean overview
     */
    resetCamera() {
        if (!this.viewer) return;
        this.viewer.camera.setView({
            destination: Cesium.Cartesian3.fromDegrees(160.0, 35.0, 14500000.0),
            orientation: {
                heading: Cesium.Math.toRadians(0.0),
                pitch: Cesium.Math.toRadians(-90.0),
                roll: 0.0
            }
        });
    }

    /**
     * Procedural fallback if Cesium CDN fails
     */
    _initFallback(container) {
        container.innerHTML = '<canvas id="ocean-fallback" style="width:100%;height:100%;display:block;"></canvas>';
        const canvas = document.getElementById('ocean-fallback');
        if (!canvas) return;

        const ctx = canvas.getContext('2d');
        let width = canvas.width = window.innerWidth;
        let height = canvas.height = window.innerHeight;

        window.addEventListener('resize', () => {
            width = canvas.width = window.innerWidth;
            height = canvas.height = window.innerHeight;
        });

        const render = () => {
            ctx.fillStyle = '#020612';
            ctx.fillRect(0, 0, width, height);

            const cx = width * 0.5;
            const cy = height * 0.5;
            const radius = Math.min(width, height) * 0.42;

            const glow = ctx.createRadialGradient(cx, cy, radius * 0.95, cx, cy, radius * 1.12);
            glow.addColorStop(0, 'rgba(0, 229, 255, 0.28)');
            glow.addColorStop(0.5, 'rgba(0, 229, 255, 0.05)');
            glow.addColorStop(1, 'rgba(0, 0, 0, 0)');
            ctx.fillStyle = glow;
            ctx.fillRect(0, 0, width, height);

            const grad = ctx.createRadialGradient(cx - radius * 0.3, cy - radius * 0.3, radius * 0.1, cx, cy, radius);
            grad.addColorStop(0, '#00E5FF');
            grad.addColorStop(0.4, '#0077B6');
            grad.addColorStop(0.8, '#03045E');
            grad.addColorStop(1, '#020612');

            ctx.beginPath();
            ctx.arc(cx, cy, radius, 0, Math.PI * 2);
            ctx.fillStyle = grad;
            ctx.fill();

            requestAnimationFrame(render);
        };
        render();
    }
}

// Global Singleton Instance
window.globeEngine = new GlobeEngine();
