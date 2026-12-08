/**
 * OCEANIA — ARGO Observation vs Copernicus Model Comparison Renderer
 * Renders dual observation vs model profiles with depth increasing downward and residual delta display.
 */

class ComparisonRenderer {
    constructor() {
        this.chart = null;
    }

    renderComparison(canvasId, comparisonAnalysis) {
        const canvas = document.getElementById(canvasId);
        if (!canvas || typeof Chart === 'undefined') return;

        const points = comparisonAnalysis.comparison_points || [];
        if (points.length === 0) return;

        const obsData = points.map((p) => ({ x: p.observation_value, y: p.depth_m, diff: p.difference }));
        const modelData = points.map((p) => ({ x: p.model_value, y: p.depth_m, diff: p.difference }));
        const unit = comparisonAnalysis.unit;

        const maxDepth = Math.max(...points.map((p) => p.depth_m), 2000.0);

        if (this.chart) {
            this.chart.destroy();
        }

        const ctx = canvas.getContext('2d');
        this.chart = new Chart(ctx, {
            type: 'line',
            data: {
                datasets: [
                    {
                        label: `ARGO Observation (WMO ${comparisonAnalysis.platform_id})`,
                        data: obsData,
                        borderColor: '#38bdf8',
                        backgroundColor: 'transparent',
                        borderWidth: 2,
                        pointBackgroundColor: '#38bdf8',
                        pointBorderColor: '#01040a',
                        pointRadius: 4,
                        tension: 0.15
                    },
                    {
                        label: `Copernicus Model (${comparisonAnalysis.model_dataset_id.split('_')[0]}...)`,
                        data: modelData,
                        borderColor: '#fbbf24',
                        backgroundColor: 'transparent',
                        borderWidth: 2,
                        borderDash: [5, 4],
                        pointBackgroundColor: '#fbbf24',
                        pointBorderColor: '#01040a',
                        pointRadius: 3,
                        tension: 0.15
                    }
                ]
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
                    legend: {
                        display: true,
                        labels: {
                            color: '#94a3b8',
                            font: { family: 'Inter', size: 10, weight: '500' },
                            boxWidth: 12
                        }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(6, 12, 24, 0.95)',
                        titleColor: '#ffffff',
                        titleFont: { family: 'Space Grotesk', size: 12, weight: '600' },
                        bodyFont: { family: 'JetBrains Mono', size: 11 },
                        borderColor: 'rgba(255, 255, 255, 0.12)',
                        borderWidth: 1,
                        padding: 10,
                        callbacks: {
                            title: (items) => `Depth: ${items[0].raw.y.toFixed(1)} m`,
                            afterBody: (items) => {
                                const diff = items[0].raw.diff;
                                return `Residual Δ (Obs - Model): ${diff > 0 ? '+' : ''}${diff} ${unit}`;
                            }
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
                            text: `${comparisonAnalysis.display_name} (${unit})`,
                            color: '#cbd5e1',
                            font: { family: 'Inter', size: 11, weight: '500' }
                        }
                    },
                    y: {
                        reverse: true,
                        min: 0,
                        max: Math.ceil(maxDepth),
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

window.comparisonRenderer = new ComparisonRenderer();
