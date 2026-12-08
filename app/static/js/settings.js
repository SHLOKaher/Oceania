/**
 * OCEANIA — Settings & Display Preferences Controller
 * Handles modal dialog, base terrain switching, colorblind mode, and layer opacity.
 */

class SettingsController {
    constructor(state, globeEngine) {
        this.state = state;
        this.globe = globeEngine;
        this._setupDOM();
    }

    _setupDOM() {
        this.settingsBtn = document.getElementById('btn-open-settings');
        this.modal = document.getElementById('oceania-modal');
        this.dialog = this.modal ? this.modal.querySelector('.modal-dialog') : null;
        this.closeBtn = document.getElementById('btn-close-modal');
        this.basemapSelect = document.getElementById('modal-basemap-select');
        this.colorblindCheck = document.getElementById('modal-colorblind-check');
        this.opacitySlider = document.getElementById('modal-opacity-slider');
        this.opacityValLabel = document.getElementById('modal-opacity-val');

        if (this.settingsBtn) {
            this.settingsBtn.addEventListener('click', () => this.open());
        }

        if (this.closeBtn) {
            this.closeBtn.addEventListener('click', () => this.close());
        }

        if (this.modal) {
            this.modal.addEventListener('click', (e) => {
                if (e.target === this.modal) this.close();
            });
        }

        if (this.basemapSelect) {
            this.basemapSelect.addEventListener('change', (e) => {
                this.globe.setBaseTerrain(e.target.value);
            });
        }

        if (this.colorblindCheck) {
            this.colorblindCheck.addEventListener('change', (e) => {
                this.state.set('colorblindMode', e.target.checked);
                console.log(`👁️ [Settings] Colorblind mode: ${e.target.checked ? 'ENABLED' : 'DISABLED'}`);
            });
        }

        if (this.opacitySlider) {
            this.opacitySlider.addEventListener('input', (e) => {
                const val = Number(e.target.value);
                this.state.set('layerOpacity', val / 100);
                if (this.opacityValLabel) {
                    this.opacityValLabel.textContent = `${val}%`;
                }
            });
        }
    }

    open() {
        if (!this.modal) return;
        if (window.oceaniaMotion && this.dialog) {
            window.oceaniaMotion.animateModal(this.modal, this.dialog, true);
        } else {
            this.modal.classList.remove('hidden');
        }
    }

    close() {
        if (!this.modal) return;
        if (window.oceaniaMotion && this.dialog) {
            window.oceaniaMotion.animateModal(this.modal, this.dialog, false);
        } else {
            this.modal.classList.add('hidden');
        }
    }
}

// Global Singleton Instance
window.settingsController = new SettingsController(window.appState, window.globeEngine);
