/**
 * OCEANIA — Centralized Motion & Animation Engine
 * Powered by Anime.js for smooth mathematical interpolations, micro-interactions,
 * sliding indicators, accordion transitions, and contextual ripples.
 */

class OceaniaMotionEngine {
    constructor() {
        this.currentCoordAnim = null;
        this.currentScrubberAnim = null;
        this.currentLegendAnim = null;
    }

    /**
     * Check if Anime.js is loaded
     */
    get hasAnime() {
        return typeof anime !== 'undefined';
    }

    /**
     * Interpolate coordinate numbers smoothly between previous and new values
     * @param {Object} stateObj - { lon: Number, lat: Number, elev: Number }
     * @param {Number} targetLon - Target Longitude in degrees
     * @param {Number} targetLat - Target Latitude in degrees
     * @param {Number} targetElev - Target Elevation in meters
     * @param {Function} onUpdate - Callback receiving interpolated { lon, lat, elev }
     */
    interpolateCoordinates(stateObj, targetLon, targetLat, targetElev, onUpdate) {
        if (!stateObj) return;

        if (this.currentCoordAnim) {
            this.currentCoordAnim.pause();
        }

        if (!this.hasAnime) {
            stateObj.lon = targetLon;
            stateObj.lat = targetLat;
            stateObj.elev = targetElev;
            if (onUpdate) onUpdate(stateObj);
            return;
        }

        this.currentCoordAnim = anime({
            targets: stateObj,
            lon: targetLon,
            lat: targetLat,
            elev: targetElev,
            duration: 360,
            easing: 'easeOutQuad',
            update: () => {
                if (onUpdate) onUpdate(stateObj);
            }
        });
    }

    /**
     * Animate sliding active indicator to the selected variable item
     * @param {HTMLElement} indicatorElem - The indicator pill element
     * @param {HTMLElement} targetItemElem - The target button element
     * @param {HTMLElement} containerElem - The parent scrollable list container
     */
    slideVariableIndicator(indicatorElem, targetItemElem, containerElem) {
        if (!indicatorElem || !targetItemElem || !containerElem) return;

        const containerRect = containerElem.getBoundingClientRect();
        const itemRect = targetItemElem.getBoundingClientRect();
        const topOffset = itemRect.top - containerRect.top + containerElem.scrollTop;
        const targetHeight = itemRect.height;

        if (!this.hasAnime) {
            indicatorElem.style.transform = `translateY(${topOffset}px)`;
            indicatorElem.style.height = `${targetHeight}px`;
            indicatorElem.style.opacity = '1';
            return;
        }

        anime({
            targets: indicatorElem,
            translateY: topOffset,
            height: targetHeight,
            opacity: [0.6, 1],
            duration: 300,
            easing: 'easeOutCubic'
        });
    }

    /**
     * Animate collapsible scientific category accordion
     * @param {HTMLElement} contentElem - Accordion body container
     * @param {Boolean} isExpanding - True if opening, False if collapsing
     * @param {Function} onComplete - Callback on transition end
     */
    animateAccordion(contentElem, isExpanding, onComplete) {
        if (!contentElem) return;

        if (!this.hasAnime) {
            contentElem.style.height = isExpanding ? 'auto' : '0px';
            contentElem.style.opacity = isExpanding ? '1' : '0';
            contentElem.style.display = isExpanding ? 'flex' : 'none';
            if (onComplete) onComplete();
            return;
        }

        contentElem.style.overflow = 'hidden';

        if (isExpanding) {
            contentElem.style.display = 'flex';
            contentElem.style.height = '0px';
            contentElem.style.opacity = '0';
            const fullHeight = contentElem.scrollHeight;

            anime({
                targets: contentElem,
                height: [0, fullHeight],
                opacity: [0, 1],
                duration: 260,
                easing: 'easeOutQuart',
                complete: () => {
                    contentElem.style.height = 'auto';
                    if (onComplete) onComplete();
                }
            });
        } else {
            const currentHeight = contentElem.scrollHeight;

            anime({
                targets: contentElem,
                height: [currentHeight, 0],
                opacity: [1, 0],
                duration: 200,
                easing: 'easeInOutQuad',
                complete: () => {
                    contentElem.style.display = 'none';
                    if (onComplete) onComplete();
                }
            });
        }
    }

    /**
     * Animate Contextual Depth Dropdown Menu
     * @param {HTMLElement} dropdownElem - Floating depth menu container
     * @param {Boolean} isOpen - True to open, False to close
     */
    animateDepthMenu(dropdownElem, isOpen) {
        if (!dropdownElem) return;

        if (!this.hasAnime) {
            dropdownElem.classList.toggle('hidden', !isOpen);
            return;
        }

        if (isOpen) {
            dropdownElem.classList.remove('hidden');
            anime({
                targets: dropdownElem,
                opacity: [0, 1],
                translateY: [-6, 0],
                scale: [0.97, 1],
                duration: 220,
                easing: 'easeOutCubic'
            });
        } else {
            anime({
                targets: dropdownElem,
                opacity: [1, 0],
                translateY: [0, -6],
                scale: [1, 0.97],
                duration: 160,
                easing: 'easeInQuad',
                complete: () => {
                    dropdownElem.classList.add('hidden');
                }
            });
        }
    }

    /**
     * Animate Floating Copilot Assistant Shell
     * @param {HTMLElement} copilotElem - Floating assistant card
     * @param {Boolean} isOpen - True to open, False to close
     */
    animateCopilot(copilotElem, isOpen) {
        if (!copilotElem) return;

        if (!this.hasAnime) {
            copilotElem.classList.toggle('hidden', !isOpen);
            return;
        }

        if (isOpen) {
            copilotElem.classList.remove('hidden');
            anime({
                targets: copilotElem,
                opacity: [0, 1],
                translateY: [14, 0],
                scale: [0.96, 1],
                duration: 280,
                easing: 'easeOutQuart'
            });
        } else {
            anime({
                targets: copilotElem,
                opacity: [1, 0],
                translateY: [0, 10],
                scale: [1, 0.96],
                duration: 180,
                easing: 'easeInCubic',
                complete: () => {
                    copilotElem.classList.add('hidden');
                }
            });
        }
    }

    /**
     * Animate Floating Settings / Info Modal
     * @param {HTMLElement} modalOverlay - Fullscreen modal backdrop
     * @param {HTMLElement} modalDialog - Floating dialog box
     * @param {Boolean} isOpen - True to open, False to close
     */
    animateModal(modalOverlay, modalDialog, isOpen) {
        if (!modalOverlay || !modalDialog) return;

        if (!this.hasAnime) {
            modalOverlay.classList.toggle('hidden', !isOpen);
            return;
        }

        if (isOpen) {
            modalOverlay.classList.remove('hidden');
            anime({
                targets: modalOverlay,
                opacity: [0, 1],
                duration: 200,
                easing: 'linear'
            });
            anime({
                targets: modalDialog,
                opacity: [0, 1],
                scale: [0.95, 1],
                translateY: [16, 0],
                duration: 280,
                easing: 'easeOutQuart'
            });
        } else {
            anime({
                targets: modalOverlay,
                opacity: [1, 0],
                duration: 180,
                easing: 'linear'
            });
            anime({
                targets: modalDialog,
                opacity: [1, 0],
                scale: [1, 0.95],
                translateY: [0, 12],
                duration: 180,
                easing: 'easeInQuad',
                complete: () => {
                    modalOverlay.classList.add('hidden');
                }
            });
        }
    }

    /**
     * Animate Legend Indicator / Pointer
     * @param {HTMLElement} pointerElem - Legend indicator element
     * @param {Number} targetPercent - Percentage [0 - 100] along gradient
     */
    animateLegendPointer(pointerElem, targetPercent) {
        if (!pointerElem) return;

        if (!this.hasAnime) {
            pointerElem.style.top = `${targetPercent}%`;
            return;
        }

        anime({
            targets: pointerElem,
            top: `${targetPercent}%`,
            duration: 260,
            easing: 'easeOutCubic'
        });
    }

    /**
     * Create a calm, subtle oceanic ripple pulse on globe click
     * @param {HTMLElement} container - DOM container for ripple layer
     * @param {Number} screenX - Viewport client X coordinate
     * @param {Number} screenY - Viewport client Y coordinate
     */
    createLocationRipple(container, screenX, screenY) {
        if (!container) return;

        const ripple = document.createElement('div');
        ripple.className = 'ocean-click-ripple';
        ripple.style.left = `${screenX}px`;
        ripple.style.top = `${screenY}px`;
        container.appendChild(ripple);

        if (!this.hasAnime) {
            setTimeout(() => ripple.remove(), 800);
            return;
        }

        anime({
            targets: ripple,
            scale: [0.15, 2.2],
            opacity: [0.85, 0],
            duration: 800,
            easing: 'easeOutExpo',
            complete: () => {
                ripple.remove();
            }
        });
    }
}

// Global Singleton Instance
window.oceaniaMotion = new OceaniaMotionEngine();
