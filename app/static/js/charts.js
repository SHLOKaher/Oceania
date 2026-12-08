/**
 * OCEANIA — Analytical Charting Foundation (Chart.js Integration)
 * Prepares reusable time-series and depth-profile graphing infrastructure.
 */

class OceanChartManager {
    constructor() {
        this.activeChart = null;
        this.isChartJsAvailable = typeof Chart !== 'undefined';
    }

    /**
     * Initialize chart canvas instance
     */
    init(canvasId) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return null;

        if (typeof Chart === 'undefined') {
            console.warn('[OceanChartManager] Chart.js dependency not loaded yet.');
            return null;
        }

        return canvas;
    }

    /**
     * Prepares configuration for future time-series graphs (Step 3/4)
     */
    createTimeSeriesConfig(variableName, unit, dataSeries = []) {
        return {
            type: 'line',
            data: {
                datasets: dataSeries
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 } }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(10, 18, 32, 0.9)',
                        titleColor: '#ffffff',
                        bodyColor: '#38bdf8',
                        borderColor: 'rgba(255, 255, 255, 0.1)',
                        borderWidth: 1
                    }
                },
                scales: {
                    x: {
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#64748b', font: { family: 'Inter', size: 10 } }
                    },
                    y: {
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 10 } },
                        title: { display: true, text: `${variableName} (${unit})`, color: '#94a3b8' }
                    }
                }
            }
        };
    }

    /**
     * Render empty / unconnected state
     */
    renderEmptyState(containerId, message = 'Analytical time-series will be connected in Step 3/4.') {
        const container = document.getElementById(containerId);
        if (!container) return;

        container.innerHTML = `
            <div class="chart-empty-state">
                <span class="chart-empty-icon">📊</span>
                <p class="chart-empty-text">${message}</p>
            </div>
        `;
    }
}

// Global Singleton Instance
window.oceanChartManager = new OceanChartManager();
