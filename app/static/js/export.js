/**
 * OCEANIA — Scientific Data Export Instrument & Query Modal Controller
 * Provides compact floating export modal with format selector (CSV, JSON, NetCDF),
 * pre-flight record/provenance summary, and direct analytical payload streaming.
 * Adheres strictly to "The Globe is the Hero" (dark glassmorphism, no card soup).
 */

class ScientificExportController {
    constructor(state) {
        this.state = state;
        this.isOpen = false;
        this.currentExportMode = 'analysis'; // 'analysis' | 'query'
        this.currentPayload = null;
        this.currentAnalysisType = 'profile';

        this.modalEl = document.getElementById('export-modal');
        this._setupEventListeners();
    }

    _setupEventListeners() {
        // Global export triggers
        const triggerBtns = document.querySelectorAll('.btn-trigger-export');
        triggerBtns.forEach((btn) => {
            btn.addEventListener('click', () => {
                const mode = btn.getAttribute('data-export-mode') || 'analysis';
                this.openExportModal(mode);
            });
        });

        // Close modal
        const closeBtn = document.getElementById('btn-close-export-modal');
        if (closeBtn) {
            closeBtn.addEventListener('click', () => this.closeExportModal());
        }

        // Format selection pills
        const formatPills = document.querySelectorAll('.export-format-pill');
        formatPills.forEach((pill) => {
            pill.addEventListener('click', () => {
                formatPills.forEach(p => p.classList.remove('active'));
                pill.classList.add('active');
            });
        });

        // Confirm download button
        const confirmBtn = document.getElementById('btn-confirm-export');
        if (confirmBtn) {
            confirmBtn.addEventListener('click', () => this.executeExport());
        }
    }

    /**
     * Open floating export instrument with pre-flight summary
     */
    openExportModal(mode = 'analysis', analysisType = null, payload = null) {
        this.currentExportMode = mode;
        this.currentAnalysisType = analysisType || (window.analyticsWorkspaceController ? window.analyticsWorkspaceController.activeTab : 'profile');

        if (payload) {
            this.currentPayload = payload;
        } else if (window.analyticsWorkspaceController) {
            if (this.currentAnalysisType === 'profile') {
                this.currentPayload = window.analyticsWorkspaceController.currentProfileAnalysis;
            } else if (window.analyticsWorkspaceController.lastAnalysisPayload) {
                this.currentPayload = window.analyticsWorkspaceController.lastAnalysisPayload;
            }
        }

        this.renderPreflightSummary();

        if (!this.modalEl) return;
        this.isOpen = true;
        this.modalEl.classList.remove('hidden');

        if (typeof anime !== 'undefined') {
            anime({
                targets: this.modalEl.querySelector('.export-dialog'),
                scale: [0.95, 1],
                opacity: [0, 1],
                duration: 220,
                easing: 'easeOutCubic'
            });
        }
    }

    closeExportModal() {
        if (!this.modalEl) return;
        this.isOpen = false;
        this.modalEl.classList.add('hidden');
    }

    /**
     * Compute and render pre-flight metadata summary
     */
    renderPreflightSummary() {
        const sourceValEl = document.getElementById('export-summary-source');
        const varsValEl = document.getElementById('export-summary-vars');
        const recordsValEl = document.getElementById('export-summary-records');
        const provValEl = document.getElementById('export-summary-provenance');

        let source = 'ARGO Autonomous In-Situ Network';
        let vars = 'Temperature, Salinity';
        let records = '—';
        let prov = 'Authentic In-Situ (GDAC)';

        if (this.currentExportMode === 'analysis' && this.currentPayload) {
            if (this.currentAnalysisType === 'profile') {
                source = `ARGO Float (WMO ${this.currentPayload.wmo_number || this.currentPayload.platform_id})`;
                vars = (this.currentPayload.variables_available || ['temperature', 'salinity']).join(', ').toUpperCase();
                let count = 0;
                if (this.currentPayload.profiles_by_variable) {
                    Object.values(this.currentPayload.profiles_by_variable).forEach(arr => count += arr.length);
                }
                records = `${count} Depth Levels`;
                prov = this.currentPayload.provenance_status || 'Authentic In-Situ';
            } else if (this.currentAnalysisType === 'timeseries') {
                source = `Copernicus Marine Physics/BGC Model`;
                vars = (this.currentPayload.variable || 'temperature').toUpperCase();
                records = `${(this.currentPayload.points || []).length} Time Slices`;
                prov = this.currentPayload.provenance_status || 'DERIVED (Analytical Model)';
            } else if (this.currentAnalysisType === 'comparison') {
                source = `ARGO × Copernicus Colocated Match`;
                vars = (this.currentPayload.variable || 'temperature').toUpperCase();
                records = `${(this.currentPayload.comparison_points || []).length} Matched Pairs`;
                prov = 'DERIVED (Colocated Residuals)';
            } else if (this.currentAnalysisType === 'transect') {
                source = `Copernicus Marine 3D Model Transect`;
                vars = (this.currentPayload.variable || 'temperature').toUpperCase();
                records = `${(this.currentPayload.grid_points || []).length} Grid Points`;
                prov = 'DERIVED (Vertical Cross-Section)';
            }
        }

        if (sourceValEl) sourceValEl.textContent = source;
        if (varsValEl) varsValEl.textContent = vars;
        if (recordsValEl) recordsValEl.textContent = records;
        if (provValEl) provValEl.textContent = prov;
    }

    /**
     * Submit export request and trigger browser file download
     */
    async executeExport() {
        const activePill = document.querySelector('.export-format-pill.active');
        const format = activePill ? activePill.getAttribute('data-format') : 'csv';
        const includeQc = document.getElementById('export-qc-check') ? document.getElementById('export-qc-check').checked : true;
        const includeProv = document.getElementById('export-prov-check') ? document.getElementById('export-prov-check').checked : true;

        const confirmBtn = document.getElementById('btn-confirm-export');
        if (confirmBtn) {
            confirmBtn.disabled = true;
            confirmBtn.textContent = 'GENERATING...';
        }

        try {
            let res;
            if (this.currentExportMode === 'analysis' && this.currentPayload) {
                res = await fetch('/api/export/analysis', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        analysis_type: this.currentAnalysisType,
                        analysis_data: this.currentPayload,
                        format: format,
                        include_provenance: includeProv,
                        include_qc: includeQc
                    })
                });
            } else {
                res = await fetch('/api/export', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        query: {
                            source: 'argo',
                            limit: 500
                        },
                        format: format,
                        include_provenance: includeProv,
                        include_qc: includeQc
                    })
                });
            }

            if (!res.ok) {
                const errData = await res.json();
                throw new Error(errData.detail || `Export failed with HTTP ${res.status}`);
            }

            const exportResult = await res.json();

            // Trigger instant download via hidden anchor
            const downloadUrl = exportResult.download_url;
            const a = document.createElement('a');
            a.href = downloadUrl;
            a.download = exportResult.filename;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);

            this.closeExportModal();
        } catch (err) {
            console.error('[ScientificExport] Download failed:', err);
            alert(`Export failed: ${err.message}`);
        } finally {
            if (confirmBtn) {
                confirmBtn.disabled = false;
                confirmBtn.textContent = 'DOWNLOAD EXPORT';
            }
        }
    }
}

// Global Singleton Instance
window.scientificExportController = new ScientificExportController(window.appState);
