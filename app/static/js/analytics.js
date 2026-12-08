/**
 * OCEANIA — Scientific Analytics & Exploration Workspace Orchestrator
 * Manages universal selection state, tab transitions, lazy API data loading,
 * and floating workspace presentation with Anime.js animations.
 */

class AnalyticsWorkspaceController {
    constructor(state) {
        this.state = state;
        this.isOpen = false;
        this.activeTab = 'profile'; // 'profile' | 'timeseries' | 'comparison' | 'transect'
        this.currentProfileId = null;
        this.currentPlatformId = null;
        this.currentProfileAnalysis = null;
        this.lastAnalysisPayload = null;
        this.activeProfileVar = 'temperature';

        this.workspaceEl = document.getElementById('analytics-workspace');
        this.pillBtnEl = document.getElementById('btn-open-analytics-pill');

        this._setupStateSubscriptions();
        this._setupEventListeners();
    }

    _setupStateSubscriptions() {
        // Listen to float selection from ARGO layer
        this.state.subscribe('selectedArgoFloat', (floatData) => {
            if (floatData) {
                this.onFloatSelected(floatData);
            }
        });

        // Listen to globe clicks for point coordinate selection
        this.state.subscribe('selectedLocation', (loc) => {
            if (loc && this.isOpen && this.activeTab === 'timeseries') {
                this.loadPointTimeSeries(loc.lat, loc.lon);
            }
        });
    }

    _setupEventListeners() {
        // Tab switcher buttons
        const tabBtns = document.querySelectorAll('.analytics-tab-btn');
        tabBtns.forEach((btn) => {
            btn.addEventListener('click', (e) => {
                const tab = btn.getAttribute('data-tab');
                this.switchTab(tab);
            });
        });

        // Close / Minimize buttons
        const closeBtn = document.getElementById('btn-close-analytics');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => this.closeWorkspace());
        }

        const collapseBtn = document.getElementById('btn-collapse-analytics');
        if (collapseBtn) {
            collapseBtn.addEventListener('click', () => this.toggleWorkspace());
        }

        // Open analytics floating pill trigger
        if (this.pillBtnEl) {
            this.pillBtnEl.addEventListener('click', () => {
                this.openWorkspace();
            });
        }

        // Export active analysis button
        const exportBtn = document.getElementById('btn-export-active-analysis');
        if (exportBtn) {
            exportBtn.addEventListener('click', () => {
                const payload = this.activeTab === 'profile' ? this.currentProfileAnalysis : this.lastAnalysisPayload;
                if (window.scientificExportController) {
                    window.scientificExportController.openExportModal('analysis', this.activeTab, payload);
                }
            });
        }
    }

    /**
     * Triggered when an ARGO float is selected on the globe
     */
    async onFloatSelected(floatData) {
        this.currentPlatformId = floatData.platform_id;
        this.currentProfileId = `${floatData.platform_id}_${floatData.latest_cycle}`;

        // Show floating analytics pill trigger
        if (this.pillBtnEl) {
            this.pillBtnEl.classList.remove('hidden');
        }

        // Update workspace metadata banner
        const metaEl = document.getElementById('workspace-target-meta');
        if (metaEl) {
            metaEl.textContent = `WMO ${floatData.wmo_number} • ${floatData.dac.toUpperCase()} • Cycle ${floatData.latest_cycle} • ${floatData.basin}`;
        }

        // Automatically load profile analysis
        await this.loadProfileAnalysis(this.currentProfileId);
        this.openWorkspace();
    }

    /**
     * Open floating analytics workspace with smooth Anime.js transition
     */
    openWorkspace() {
        if (!this.workspaceEl || this.isOpen) return;

        this.isOpen = true;
        this.workspaceEl.classList.remove('hidden');

        if (typeof anime !== 'undefined') {
            anime({
                targets: this.workspaceEl,
                translateY: ['100%', '0%'],
                opacity: [0, 1],
                duration: 280,
                easing: 'easeOutCubic'
            });
        }

        this.refreshCurrentTab();
    }

    /**
     * Close analytics workspace
     */
    closeWorkspace() {
        if (!this.workspaceEl || !this.isOpen) return;

        this.isOpen = false;

        if (typeof anime !== 'undefined') {
            anime({
                targets: this.workspaceEl,
                translateY: ['0%', '100%'],
                opacity: [1, 0],
                duration: 220,
                easing: 'easeInQuad',
                complete: () => {
                    this.workspaceEl.classList.add('hidden');
                }
            });
        } else {
            this.workspaceEl.classList.add('hidden');
        }
    }

    toggleWorkspace() {
        if (this.isOpen) {
            this.closeWorkspace();
        } else {
            this.openWorkspace();
        }
    }

    /**
     * Switch active analytical workspace tab
     */
    switchTab(tabName) {
        this.activeTab = tabName;

        document.querySelectorAll('.analytics-tab-btn').forEach((btn) => {
            btn.classList.toggle('active', btn.getAttribute('data-tab') === tabName);
        });

        document.querySelectorAll('.analytics-tab-panel').forEach((panel) => {
            panel.classList.toggle('hidden', panel.getAttribute('id') !== `panel-${tabName}`);
        });

        this.refreshCurrentTab();
    }

    /**
     * Refresh active tab content
     */
    async refreshCurrentTab() {
        if (this.activeTab === 'profile') {
            if (this.currentProfileAnalysis) {
                this.renderProfileView();
            } else if (this.currentProfileId) {
                await this.loadProfileAnalysis(this.currentProfileId);
            }
        } else if (this.activeTab === 'timeseries') {
            const loc = this.state.get('selectedLocation') || { lat: 35.0, lon: -40.0 };
            await this.loadPointTimeSeries(loc.lat, loc.lon);
        } else if (this.activeTab === 'comparison') {
            if (this.currentProfileId) {
                await this.loadComparisonAnalysis(this.currentProfileId, this.activeProfileVar);
            }
        } else if (this.activeTab === 'transect') {
            await this.loadTransectCrossSection();
        }
    }

    /**
     * Load authentic ARGO vertical profile analysis
     */
    async loadProfileAnalysis(profileId) {
        try {
            const res = await fetch(`/api/analytics/profile/${profileId}`);
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            this.currentProfileAnalysis = await res.json();
            this.lastAnalysisPayload = this.currentProfileAnalysis;
            this.renderProfileView();
        } catch (err) {
            console.warn('[AnalyticsWorkspace] Failed to load profile analysis:', err);
        }
    }

    /**
     * Render Profile tab UI and Chart.js profile curve
     */
    renderProfileView() {
        if (!this.currentProfileAnalysis) return;

        const varsAvailable = this.currentProfileAnalysis.variables_available || [];
        const btnContainer = document.getElementById('profile-vars-selector');

        if (btnContainer) {
            btnContainer.innerHTML = '';
            varsAvailable.forEach((v) => {
                const btn = document.createElement('button');
                btn.className = `profile-var-pill ${v === this.activeProfileVar ? 'active' : ''}`;
                btn.textContent = v.toUpperCase();
                btn.addEventListener('click', () => {
                    this.activeProfileVar = v;
                    this.renderProfileView();
                });
                btnContainer.appendChild(btn);
            });
        }

        // Render profile chart with reverse Y-axis
        if (window.argoProfileRenderer) {
            window.argoProfileRenderer.renderProfile('profile-chart-canvas', this.currentProfileAnalysis, this.activeProfileVar);
        }

        // Update QC & metadata badge
        const qcBadge = document.getElementById('profile-qc-badge');
        if (qcBadge) {
            qcBadge.textContent = `ARGO QC Standard v3.4 • Data Mode: ${this.currentProfileAnalysis.data_mode} • Depth: 0–${Math.round(this.currentProfileAnalysis.max_pressure_dbar)} dbar`;
        }
    }

    /**
     * Load authentic point temporal time series
     */
    async loadPointTimeSeries(lat, lon) {
        const varId = this.state.get('currentVariable') || 'temperature';
        const depth = this.state.get('currentDepth') || 0;

        try {
            const res = await fetch('/api/analytics/timeseries', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    latitude: lat,
                    longitude: lon,
                    variable: varId === 'argo' ? 'temperature' : varId,
                    depth_m: Number(depth),
                    start_time: '2025-10-01T00:00:00Z',
                    end_time: '2026-08-21T00:00:00Z',
                    step_days: 10
                })
            });

            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const data = await res.json();
            this.lastAnalysisPayload = data;

            if (window.timeSeriesRenderer) {
                window.timeSeriesRenderer.renderTimeSeries('timeseries-chart-canvas', data);
            }

            const tsMeta = document.getElementById('timeseries-loc-meta');
            if (tsMeta) {
                tsMeta.textContent = `Point: ${lat.toFixed(2)}° N, ${lon.toFixed(2)}° E • Depth: ${depth} m • Source: ${data.dataset_id}`;
            }
        } catch (err) {
            console.warn('[AnalyticsWorkspace] Failed to load time-series:', err);
        }
    }

    /**
     * Load ARGO x Copernicus comparison
     */
    async loadComparisonAnalysis(profileId, variableId) {
        try {
            const res = await fetch('/api/analytics/compare', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    profile_id: profileId,
                    variable: variableId || 'temperature',
                    spatial_tolerance_km: 50.0,
                    temporal_tolerance_hours: 24.0
                })
            });

            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const data = await res.json();
            this.lastAnalysisPayload = data;

            if (window.comparisonRenderer) {
                window.comparisonRenderer.renderComparison('comparison-chart-canvas', data);
            }

            const compMeta = document.getElementById('comparison-stats-badge');
            if (compMeta) {
                compMeta.textContent = `Spatial Dist: ${data.spatial_distance_km} km • Temporal Offset: ${data.temporal_offset_hours} h • Status: ${data.matching_status} • Mean Residual Δ: ${data.mean_difference > 0 ? '+' : ''}${data.mean_difference} ${data.unit}`;
            }
        } catch (err) {
            console.warn('[AnalyticsWorkspace] Failed to load comparison analysis:', err);
        }
    }

    /**
     * Load vertical transect cross-section
     */
    async loadTransectCrossSection() {
        const transectWaypoints = [
            { lat: 25.0, lon: -70.0 },
            { lat: 35.0, lon: -40.0 },
            { lat: 45.0, lon: -20.0 }
        ];

        try {
            const res = await fetch('/api/analytics/cross-section', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    transect_points: transectWaypoints,
                    variable: 'temperature'
                })
            });

            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const data = await res.json();
            this.lastAnalysisPayload = data;

            if (window.crossSectionRenderer) {
                window.crossSectionRenderer.renderCrossSection('crosssection-chart-canvas', data);
            }

            const transectMeta = document.getElementById('transect-stats-badge');
            if (transectMeta) {
                transectMeta.textContent = `North Atlantic Transect • Total Distance: ${data.total_distance_km} km • Depths: 0–2000 m (12 Levels)`;
            }
        } catch (err) {
            console.warn('[AnalyticsWorkspace] Failed to load transect cross-section:', err);
        }
    }
}

// Global Singleton Instance
window.analyticsWorkspaceController = new AnalyticsWorkspaceController(window.appState);
