/**
 * OCEANIA — Dynamic Scientific Legend Controller
 * Renders docked vertical scientific legend with colormaps, units, and numeric ticks.
 * Integrates smoothly with Copernicus MyOcean Learn design.
 */

class LegendController {
    constructor(state) {
        this.state = state;
        this._setupDOM();
        this._setupStateSubscriptions();
    }

    _setupDOM() {
        this.legendContainer = document.getElementById('right-legend-pill');
        this.pillTitle = document.getElementById('pill-var-title');
        this.pillBar = document.getElementById('pill-gradient-bar');
        this.pillUnit = document.getElementById('pill-unit-label');
        this.pillTicksColumn = document.getElementById('pill-ticks-column');
    }

    _setupStateSubscriptions() {
        this.state.subscribe('currentVariable', () => this.render());
        this.state.subscribe('colorblindMode', () => this.render());
    }

    /**
     * Render legend based on active variable configuration
     */
    render() {
        const varId = this.state.get('currentVariable');
        const colorblind = this.state.get('colorblindMode');
        const variable = OceanVariables.get(varId);
        if (!variable) return;

        const colormapClass = colorblind ? variable.colorblindGradClass : variable.gradClass;

        // 1. Update Title & Unit
        if (this.pillTitle) {
            this.pillTitle.textContent = variable.shortName.toUpperCase();
        }

        if (this.pillUnit) {
            this.pillUnit.textContent = variable.unit;
        }

        // 2. Update Gradient Bar Class
        if (this.pillBar) {
            this.pillBar.className = `pill-gradient-bar ${colormapClass}`;
        }

        // 3. Render Numeric Ticks Column (Top = Max, Bottom = Min)
        if (this.pillTicksColumn && variable.ticks) {
            this.pillTicksColumn.innerHTML = '';
            const reversedTicks = [...variable.ticks].reverse();
            reversedTicks.forEach((tickVal) => {
                const item = document.createElement('div');
                item.className = 'tick-item';
                item.innerHTML = `<span class="tick-mark">—</span><span class="tick-num">${tickVal}</span>`;
                this.pillTicksColumn.appendChild(item);
            });
        }
    }
}

// Global Singleton Instance
window.legendController = new LegendController(window.appState);
