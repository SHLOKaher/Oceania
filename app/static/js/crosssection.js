/**
 * OCEANIA — Transect Depth Cross-Section Renderer
 * Renders 2D distance-vs-depth contour slices along multi-point transect paths.
 */

class CrossSectionRenderer {
    constructor() {
        this.chart = null;
    }

    renderCrossSection(canvasId, crossSectionAnalysis) {
        const canvas = document.getElementById(canvasId);
        if (!canvas || typeof Chart === 'undefined') return;

        const gridPoints = crossSectionAnalysis.grid_points || [];
        if (gridPoints.length === 0) return;

        const unit = crossSectionAnalysis.unit;

        // Group points by depth level to render depth contour lines
        const depths = crossSectionAnalysis.depth_levels_m || [];
        const datasets = depths.map((depth, idx) => {
            const levelPoints = gridPoints.filter((p) => p.depth_m === depth);
            const data = levelPoints.map((p) => ({ x: p.distance_km, y: p.value }));
            const opacity = Math.max(0.2, 1.0 - (idx / depths.length) * 0.7);

            return {
                label: `Depth ${depth} m`,
                data: data,
                borderColor: `rgba(56, 189, 248, ${opacity})`,
                backgroundColor: 'transparent',
                borderWidth: idx === 0 ? 2.5 : 1.2,
                pointRadius: 2,
                tension: 0.2
            };
        });

        if (this.chart) {
            this.chart.destroy();
        }

        const ctx = canvas.getContext('2d');
        this.chart = new Chart(ctx, {
            type: 'line',
            data: { datasets: datasets },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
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
                            title: (items) => `Transect Distance: ${items[0].raw.x} km`,
                            label: (item) => `${item.dataset.label}: ${item.raw.y} ${unit}`
                        }
                    }
                },
                scales: {
                    x: {
                        grid: { color: 'rgba(255, 255, 255, 0.06)' },
                        ticks: {
                            color: '#94a3b8',
                            font: { family: 'JetBrains Mono', size: 10 }
                        },
                        title: {
                            display: true,
                            text: 'Distance along Transect (km)',
                            color: '#cbd5e1',
                            font: { family: 'Inter', size: 11, weight: '500' }
                        }
                    },
                    y: {
                        grid: { color: 'rgba(255, 255, 255, 0.06)' },
                        ticks: {
                            color: '#94a3b8',
                            font: { family: 'JetBrains Mono', size: 10 }
                        },
                        title: {
                            display: true,
                            text: `${crossSectionAnalysis.display_name} (${unit})`,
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

window.crossSectionRenderer = new CrossSectionRenderer();
