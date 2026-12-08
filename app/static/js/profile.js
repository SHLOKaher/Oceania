/**
 * OCEANIA — ARGO Vertical Profile Interactive Chart Renderer
 * Renders authentic depth profiles with reverse Y-axis (depth increasing downward),
 * authentic variable discovery, and per-level QC flag inspection using Chart.js.
 */

class ArgoProfileRenderer {
    constructor() {
        this.chart = null;
        this.currentAnalysis = null;
        this.activeVariable = 'temperature';
    }

    renderProfile(canvasId, profileAnalysis, variableId = 'temperature') {
        const canvas = document.getElementById(canvasId);
        if (!canvas || typeof Chart === 'undefined') return;

        this.currentAnalysis = profileAnalysis;
        const availableVars = profileAnalysis.variables_available || [];
        this.activeVariable = availableVars.includes(variableId) ? variableId : (availableVars[0] || 'temperature');

        const points = profileAnalysis.profiles_by_variable[this.activeVariable] || [];
        if (points.length === 0) {
            console.warn(`[ArgoProfileRenderer] No points for variable ${this.activeVariable}`);
            return;
        }

        // Extract coordinate data for Chart.js: x = value, y = depth_m
        const chartData = points.map((p) => ({
            x: p.value,
            y: p.depth_m,
            pressure: p.pressure_dbar,
            qc: p.qc_flag,
            unit: p.unit
        }));

        const varColors = {
            temperature: { border: '#38bdf8', fill: 'rgba(56, 189, 248, 0.08)' },
            salinity: { border: '#72c9d8', fill: 'rgba(114, 201, 216, 0.08)' },
            oxygen: { border: '#34d399', fill: 'rgba(52, 211, 153, 0.08)' },
            chlorophyll: { border: '#a3e635', fill: 'rgba(163, 230, 53, 0.08)' }
        };
        const color = varColors[this.activeVariable] || { border: '#38bdf8', fill: 'rgba(56, 189, 248, 0.08)' };
        const unit = points[0].unit;

        if (this.chart) {
            this.chart.destroy();
        }

        const ctx = canvas.getContext('2d');
        this.chart = new Chart(ctx, {
            type: 'line',
            data: {
                datasets: [{
                    label: `${this.activeVariable.toUpperCase()} (${unit})`,
                    data: chartData,
                    borderColor: color.border,
                    backgroundColor: color.fill,
                    borderWidth: 2,
                    pointBackgroundColor: color.border,
                    pointBorderColor: '#01040a',
                    pointBorderWidth: 1,
                    pointRadius: 3,
                    pointHoverRadius: 6,
                    fill: false,
                    tension: 0.15
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false,
                    mode: 'nearest',
                    axis: 'y'
                },
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: 'rgba(6, 12, 24, 0.95)',
                        titleColor: '#ffffff',
                        titleFont: { family: 'Space Grotesk', size: 12, weight: '600' },
                        bodyColor: color.border,
                        bodyFont: { family: 'JetBrains Mono', size: 11 },
                        borderColor: 'rgba(255, 255, 255, 0.12)',
                        borderWidth: 1,
                        padding: 10,
                        callbacks: {
                            title: (items) => `Depth: ${items[0].raw.y.toFixed(1)} m (${items[0].raw.pressure} dbar)`,
                            label: (item) => `${this.activeVariable.toUpperCase()}: ${item.raw.x} ${item.raw.unit}  [QC: ${item.raw.qc}]`
                        }
                    }
                },
                scales: {
                    x: {
                        position: 'top',
                        grid: { color: 'rgba(255, 255, 255, 0.06)' },
                        ticks: {
                            color: '#94a3b8',
                            font: { family: 'JetBrains Mono', size: 10 }
                        },
                        title: {
                            display: true,
                            text: `${this.activeVariable.toUpperCase()} (${unit})`,
                            color: '#cbd5e1',
                            font: { family: 'Inter', size: 11, weight: '500' }
                        }
                    },
                    y: {
                        reverse: true, // Depth increasing downward
                        min: 0,
                        max: Math.ceil(profileAnalysis.max_pressure_dbar),
                        grid: { color: 'rgba(255, 255, 255, 0.06)' },
                        ticks: {
                            color: '#94a3b8',
                            font: { family: 'JetBrains Mono', size: 10 }
                        },
                        title: {
                            display: true,
                            text: 'Depth (m)',
                            color: '#cbd5e1',
                            font: { family: 'Inter', size: 11, weight: '500' }
                        }
                    }
                }
            }
        });
    }

    destroy() {
        if (this.chart) {
            this.chart.destroy();
            this.chart = null;
        }
    }
}

window.argoProfileRenderer = new ArgoProfileRenderer();
