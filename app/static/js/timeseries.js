/**
 * OCEANIA — Point Temporal Time-Series Chart Renderer
 * Renders authentic physical/BGC model time-series with hover crosshairs.
 */

class TimeSeriesRenderer {
    constructor() {
        this.chart = null;
    }

    renderTimeSeries(canvasId, timeSeriesAnalysis) {
        const canvas = document.getElementById(canvasId);
        if (!canvas || typeof Chart === 'undefined') return;

        const points = timeSeriesAnalysis.points || [];
        const labels = points.map((p) => {
            const dt = new Date(p.timestamp);
            return dt.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: '2-digit' });
        });
        const values = points.map((p) => p.value);
        const unit = timeSeriesAnalysis.unit;

        if (this.chart) {
            this.chart.destroy();
        }

        const ctx = canvas.getContext('2d');
        this.chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: `${timeSeriesAnalysis.display_name} (${unit})`,
                    data: values,
                    borderColor: '#fbbf24',
                    backgroundColor: 'rgba(251, 191, 36, 0.08)',
                    borderWidth: 2,
                    pointBackgroundColor: '#fbbf24',
                    pointBorderColor: '#01040a',
                    pointRadius: 3,
                    pointHoverRadius: 6,
                    fill: true,
                    tension: 0.2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: 'rgba(6, 12, 24, 0.95)',
                        titleColor: '#ffffff',
                        titleFont: { family: 'Space Grotesk', size: 12, weight: '600' },
                        bodyColor: '#fbbf24',
                        bodyFont: { family: 'JetBrains Mono', size: 11 },
                        borderColor: 'rgba(255, 255, 255, 0.12)',
                        borderWidth: 1,
                        padding: 10,
                        callbacks: {
                            label: (item) => `Value: ${item.raw} ${unit}`
                        }
                    }
                },
                scales: {
                    x: {
                        grid: { color: 'rgba(255, 255, 255, 0.06)' },
                        ticks: {
                            color: '#94a3b8',
                            font: { family: 'JetBrains Mono', size: 9 },
                            maxRotation: 0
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
                            text: `${timeSeriesAnalysis.display_name} (${unit})`,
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

window.timeSeriesRenderer = new TimeSeriesRenderer();
