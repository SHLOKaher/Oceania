/**
 * OCEANIA — Dynamic Scientific Temporal Timeline Controller
 * Interactive seekbar with smooth dragging, transport controls, and dynamic date formatting.
 * Matches Copernicus MyOcean Learn seekbar UI.
 */

class TimelineController {
    constructor(state) {
        this.state = state;
        this.isPlaying = false;
        this.timer = null;
        this.stepIntervalMs = 240;
        this.isDragging = false;

        this._setupDOM();
        this._setupStateSubscriptions();
    }

    _setupDOM() {
        this.playBtn = document.getElementById('btn-play-pause');
        this.iconPlay = document.getElementById('icon-timeline-play');
        this.iconPause = document.getElementById('icon-timeline-pause');
        this.prevBtn = document.getElementById('btn-step-prev');
        this.nextBtn = document.getElementById('btn-step-next');

        this.seekbarContainer = document.getElementById('seekbar-container');
        this.track = document.getElementById('seekbar-track');
        this.handle = document.getElementById('seekbar-handle');
        this.dateReadout = document.getElementById('timeline-date-readout');
        this.scaleContainer = document.getElementById('timeline-scale');

        // Play / Pause Button
        if (this.playBtn) {
            this.playBtn.addEventListener('click', () => this.togglePlay());
        }

        // Backward / Forward Buttons
        if (this.prevBtn) {
            this.prevBtn.addEventListener('click', () => this.stepPrev());
        }

        if (this.nextBtn) {
            this.nextBtn.addEventListener('click', () => this.stepNext());
        }

        // Seekbar Click & Drag
        if (this.seekbarContainer) {
            this.seekbarContainer.addEventListener('mousedown', (e) => {
                this.isDragging = true;
                this._handleSeekbarEvent(e);
            });

            window.addEventListener('mousemove', (e) => {
                if (this.isDragging) {
                    this._handleSeekbarEvent(e);
                }
            });

            window.addEventListener('mouseup', () => {
                this.isDragging = false;
            });

            // Touch support
            this.seekbarContainer.addEventListener('touchstart', (e) => {
                this.isDragging = true;
                if (e.touches.length > 0) this._handleSeekbarEvent(e.touches[0]);
            }, { passive: true });

            window.addEventListener('touchmove', (e) => {
                if (this.isDragging && e.touches.length > 0) {
                    this._handleSeekbarEvent(e.touches[0]);
                }
            }, { passive: true });

            window.addEventListener('touchend', () => {
                this.isDragging = false;
            });
        }
    }

    _setupStateSubscriptions() {
        // Subscribe to temporal bounds
        this.state.subscribe('timelineStartDate', () => this._rebuildTimelineScale());
        this.state.subscribe('timelineEndDate', () => this._rebuildTimelineScale());

        // Subscribe to current date
        this.state.subscribe('currentDate', (date) => {
            this._updateDateDisplay(date);
            this._syncSeekbar(date);
        });
    }

    get startDate() {
        return this.state.get('timelineStartDate') || new Date(2025, 9, 1);
    }

    get endDate() {
        return this.state.get('timelineEndDate') || new Date(2026, 8, 30);
    }

    get totalDurationMs() {
        return Math.max(1, this.endDate.getTime() - this.startDate.getTime());
    }

    get stepDays() {
        return this.state.get('timelineStepDays') || 7;
    }

    /**
     * Compute progress from mouse/touch event on seekbar
     */
    _handleSeekbarEvent(e) {
        if (!this.seekbarContainer) return;
        const rect = this.seekbarContainer.getBoundingClientRect();
        const offsetX = Math.max(0, Math.min(rect.width, e.clientX - rect.left));
        const fraction = offsetX / rect.width;
        this.seek(fraction);
    }

    /**
     * Dynamically rebuild scale ticks
     */
    _rebuildTimelineScale() {
        if (!this.scaleContainer) return;
        this.scaleContainer.innerHTML = '';

        const startYear = this.startDate.getFullYear();
        const endYear = this.endDate.getFullYear();

        // If span is multi-year, display years; if within 1-2 years, display months
        const yearsSpan = endYear - startYear;
        if (yearsSpan >= 3) {
            const step = Math.max(1, Math.round(yearsSpan / 8));
            for (let y = startYear; y <= endYear; y += step) {
                const div = document.createElement('div');
                div.textContent = y;
                this.scaleContainer.appendChild(div);
            }
        } else {
            const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
            const cur = new Date(this.startDate);
            while (cur <= this.endDate) {
                const div = document.createElement('div');
                div.textContent = `${monthNames[cur.getMonth()]} '${String(cur.getFullYear()).slice(-2)}`;
                this.scaleContainer.appendChild(div);
                cur.setMonth(cur.getMonth() + 2);
            }
        }
    }

    /**
     * Toggle timeline playback
     */
    togglePlay() {
        if (this.isPlaying) {
            this.pause();
        } else {
            this.play();
        }
    }

    /**
     * Start temporal playback
     */
    play() {
        if (this.isPlaying) return;
        this.isPlaying = true;

        if (this.iconPlay) this.iconPlay.classList.add('hidden');
        if (this.iconPause) this.iconPause.classList.remove('hidden');

        this.timer = setInterval(() => {
            this.stepNext();
        }, this.stepIntervalMs);

        console.log('▶ [TimelineController] Temporal animation playing.');
    }

    /**
     * Pause temporal playback
     */
    pause() {
        if (!this.isPlaying) return;
        this.isPlaying = false;

        if (this.iconPlay) this.iconPlay.classList.remove('hidden');
        if (this.iconPause) this.iconPause.classList.add('hidden');

        if (this.timer) {
            clearInterval(this.timer);
            this.timer = null;
        }

        console.log('⏸ [TimelineController] Temporal animation paused.');
    }

    /**
     * Step forward by configured stepDays
     */
    stepNext() {
        const current = this.state.get('currentDate') || new Date();
        const nextTime = current.getTime() + this.stepDays * 86400000;

        if (nextTime > this.endDate.getTime()) {
            this.state.set('currentDate', new Date(this.startDate.getTime()));
        } else {
            this.state.set('currentDate', new Date(nextTime));
        }
    }

    /**
     * Step backward by configured stepDays
     */
    stepPrev() {
        const current = this.state.get('currentDate') || new Date();
        const prevTime = current.getTime() - this.stepDays * 86400000;

        if (prevTime < this.startDate.getTime()) {
            this.state.set('currentDate', new Date(this.endDate.getTime()));
        } else {
            this.state.set('currentDate', new Date(prevTime));
        }
    }

    /**
     * Seek to normalized progress fraction [0.0 - 1.0]
     */
    seek(fraction) {
        const clamped = Math.max(0, Math.min(1, fraction));
        const targetMs = this.startDate.getTime() + clamped * this.totalDurationMs;
        this.state.set('currentDate', new Date(targetMs));
    }

    /**
     * Update formatted date label (e.g. "21 August 2026")
     */
    _updateDateDisplay(date) {
        if (!this.dateReadout || !(date instanceof Date)) return;
        const d = date.getDate();
        const months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
        const m = months[date.getMonth()];
        const y = date.getFullYear();

        this.dateReadout.textContent = `${d} ${m} ${y}`;
    }

    /**
     * Sync seekbar track width and handle position
     */
    _syncSeekbar(date) {
        if (!(date instanceof Date)) return;
        const progress = Math.max(0, Math.min(1, (date.getTime() - this.startDate.getTime()) / this.totalDurationMs));
        const pct = (progress * 100).toFixed(3);

        if (this.track) {
            this.track.style.width = `${pct}%`;
        }
        if (this.handle) {
            this.handle.style.left = `${pct}%`;
        }
    }
}

// Global Singleton Instance
window.timelineController = new TimelineController(window.appState);
