/**
 * OCEANIA — Main Application Bootstrap & UI Orchestrator
 * Integrates state, Cesium globe engine, layer managers, MyOcean Learn navigation,
 * timeline seekbar, AI copilot, and scientific modals.
 */

document.addEventListener('DOMContentLoaded', async () => {
    console.log('🌌 [Oceania] Bootstrapping MyOcean Learn UI & Cesium Globe Engine...');

    // 1. Initialize Cesium Globe Engine & Base Satellite Layer
    await window.globeEngine.init('cesium-viewer');

    // 2. Refresh initial active ocean layer
    if (window.oceanLayerManager) {
        window.oceanLayerManager.refreshLayer();
    }

    // 3. Setup Left Navigation Cards (MyOcean Learn layout)
    setupVariableNavigation();

    // 4. Setup Depth Menu & Scene Mode / Quality Controls
    setupViewAndDepthControls();

    // 5. Setup Learn More Scientific Information Modal
    setupLearnMoreModal();

    // 6. Setup Floating AI Copilot Widget
    setupAIAssistantWidget();

    // 7. Setup Credits & Settings Triggers
    setupCreditsAndLanguage();

    // 8. Check Backend Health
    checkBackendHealth();

    console.log('✅ [Oceania] Platform initialized successfully.');
});

/**
 * Left Variable Navigation System (MyOcean Learn layout)
 */
function setupVariableNavigation() {
    const navItems = document.querySelectorAll('.main-navigation .nav-item');

    // Item Selection
    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            // Ignore click if it originated from the .learn-more button
            if (e.target.closest('.learn-more')) return;

            const varId = item.getAttribute('data-variable');
            if (varId) {
                window.appState.set('currentVariable', varId);
            }
        });
    });

    // Sync active styling with appState
    window.appState.subscribe('currentVariable', (varId) => {
        navItems.forEach(item => {
            const itemVar = item.getAttribute('data-variable');
            if (itemVar === varId) {
                item.classList.add('active');
            } else {
                item.classList.remove('active');
            }
        });
    });
}

/**
 * Learn More Scientific Info Modal
 */
function setupLearnMoreModal() {
    const modal = document.getElementById('learn-more-modal');
    const closeBtn = document.getElementById('btn-close-info-modal');
    const learnMoreBtns = document.querySelectorAll('.learn-more');

    const headingEl = document.getElementById('info-variable-name');
    const categoryEl = document.getElementById('info-variable-category');
    const descEl = document.getElementById('info-variable-description');
    const unitEl = document.getElementById('info-spec-unit');
    const resEl = document.getElementById('info-spec-res');
    const providerEl = document.getElementById('info-spec-provider');
    const depthEl = document.getElementById('info-spec-depth');

    learnMoreBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            const varId = btn.getAttribute('data-info');
            const variable = OceanVariables.get(varId);
            if (!variable || !modal) return;

            if (headingEl) headingEl.textContent = variable.displayName;
            if (categoryEl) categoryEl.textContent = `${variable.subtitle} • ${variable.sourceType.toUpperCase()}`;
            if (descEl) descEl.textContent = variable.description;
            if (unitEl) unitEl.textContent = variable.unit;
            if (resEl) resEl.textContent = variable.resolution;
            if (providerEl) providerEl.textContent = variable.sourceType;
            if (depthEl) {
                depthEl.textContent = variable.depthSupport && variable.depthSupport.length > 1
                    ? `Surface (0m) down to ${Math.max(...variable.depthSupport)}m`
                    : 'Surface (0m) Only';
            }

            modal.classList.remove('hidden');
        });
    });

    if (closeBtn && modal) {
        closeBtn.addEventListener('click', () => modal.classList.add('hidden'));
    }

    if (modal) {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) modal.classList.add('hidden');
        });
    }
}

/**
 * Contextual Depth & 3D/2D View & Quality Controls
 */
function setupViewAndDepthControls() {
    const btn3D = document.getElementById('btn-mode-3d');
    const btn2D = document.getElementById('btn-mode-2d');
    const btnHd = document.getElementById('btn-quality-hd');
    const btnSd = document.getElementById('btn-quality-sd');

    // 3D / 2D Mode Switch
    if (btn3D) {
        btn3D.addEventListener('click', () => {
            window.appState.set('sceneMode', '3D');
            window.globeEngine.setSceneMode('3D');
        });
    }

    if (btn2D) {
        btn2D.addEventListener('click', () => {
            window.appState.set('sceneMode', '2D');
            window.globeEngine.setSceneMode('2D');
        });
    }

    window.appState.subscribe('sceneMode', (mode) => {
        if (btn3D && btn2D) {
            if (mode === '3D') {
                btn3D.classList.add('active');
                btn2D.classList.remove('active');
            } else {
                btn2D.classList.add('active');
                btn3D.classList.remove('active');
            }
        }
    });

    // Quality HD / SD Switch
    if (btnHd) {
        btnHd.addEventListener('click', () => {
            btnHd.classList.add('active');
            if (btnSd) btnSd.classList.remove('active');
            window.globeEngine.setQuality('HD');
        });
    }

    if (btnSd) {
        btnSd.addEventListener('click', () => {
            btnSd.classList.add('active');
            if (btnHd) btnHd.classList.remove('active');
            window.globeEngine.setQuality('SD');
        });
    }

    // Contextual Floating Depth Dropdown
    const depthToggleBtn = document.getElementById('btn-depth-toggle');
    const depthDropdown = document.getElementById('depth-dropdown-menu');
    const depthLabel = document.getElementById('depth-current-label');
    const depthOptBtns = document.querySelectorAll('.depth-opt-btn');

    if (depthToggleBtn && depthDropdown) {
        depthToggleBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            const isCurrentlyHidden = depthDropdown.classList.contains('hidden');
            if (window.oceaniaMotion) {
                window.oceaniaMotion.animateDepthMenu(depthDropdown, isCurrentlyHidden);
            } else {
                depthDropdown.classList.toggle('hidden', !isCurrentlyHidden);
            }
            depthToggleBtn.setAttribute('aria-expanded', String(isCurrentlyHidden));
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', (e) => {
            if (!depthDropdown.classList.contains('hidden') && !depthDropdown.contains(e.target) && e.target !== depthToggleBtn) {
                if (window.oceaniaMotion) {
                    window.oceaniaMotion.animateDepthMenu(depthDropdown, false);
                } else {
                    depthDropdown.classList.add('hidden');
                }
                depthToggleBtn.setAttribute('aria-expanded', 'false');
            }
        });
    }

    // Depth Option Selection
    depthOptBtns.forEach(optBtn => {
        optBtn.addEventListener('click', () => {
            const depth = Number(optBtn.getAttribute('data-depth'));
            window.appState.set('currentDepth', depth);

            if (depthDropdown) {
                if (window.oceaniaMotion) {
                    window.oceaniaMotion.animateDepthMenu(depthDropdown, false);
                } else {
                    depthDropdown.classList.add('hidden');
                }
                if (depthToggleBtn) depthToggleBtn.setAttribute('aria-expanded', 'false');
            }
        });
    });

    window.appState.subscribe('currentDepth', (depth) => {
        const text = depth === 0 ? 'Surface (0m)' : `${depth}m`;
        if (depthLabel) depthLabel.textContent = text;

        depthOptBtns.forEach(btn => {
            if (Number(btn.getAttribute('data-depth')) === Number(depth)) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });
    });

    // Disable unsupported depth options per active variable
    window.appState.subscribe('currentVariable', (varId) => {
        const variable = OceanVariables.get(varId);
        if (variable && variable.depthSupport) {
            depthOptBtns.forEach(btn => {
                const optVal = Number(btn.getAttribute('data-depth'));
                const supported = variable.depthSupport.includes(optVal);
                btn.disabled = !supported;
                if (!supported && window.appState.get('currentDepth') === optVal) {
                    window.appState.set('currentDepth', 0);
                }
            });
        }
    });
}

/**
 * Floating AI Copilot Widget Lifecycle (Managed by AICopilotController in copilot.js)
 */
function setupAIAssistantWidget() {
    // Delegated to AICopilotController instance in copilot.js to prevent duplicate event listener execution
}

/**
 * Credits & Language Settings
 */
function setupCreditsAndLanguage() {
    const creditsBtn = document.getElementById('btn-credits-trigger');
    const modal = document.getElementById('oceania-modal');
    const langItems = document.querySelectorAll('.lang-item');

    if (creditsBtn && modal) {
        creditsBtn.addEventListener('click', () => {
            if (window.settingsController) {
                window.settingsController.open();
            } else {
                modal.classList.remove('hidden');
            }
        });
    }

    langItems.forEach(item => {
        item.addEventListener('click', () => {
            langItems.forEach(l => l.classList.remove('active'));
            item.classList.add('active');
        });
    });
}

/**
 * Backend Health Check
 */
async function checkBackendHealth() {
    try {
        const response = await fetch('/api/health');
        if (response.ok) {
            const data = await response.json();
            console.log('✅ [Oceania Backend Connected]:', data);
        }
    } catch (err) {
        console.warn('⚠️ [Oceania Backend Standby]:', err);
    }
}
