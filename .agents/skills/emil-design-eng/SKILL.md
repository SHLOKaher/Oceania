---
name: emil-design-eng
description: "Design engineering principles for motion, micro-interactions, spatial continuity, and animation craft. Enforces restraint-first animation, physical easing curves, interruptibility, and smooth numerical interpolations using Anime.js and native web standards."
---

# Emil Design Engineering & Motion Craft

Codifies high-craft interaction design and animation rules for web interfaces, ensuring motion feels natural, snappy, and intentional rather than decorative or distracting.

## 1. The Restraint-First Rule
- Never animate an element simply because it can be animated.
- Every animation must answer: *What state or spatial transition does this communicate to the user?*
- If an animation does not improve comprehension, orient the user, or provide tactile feedback, remove it.

## 2. Animation Timing & Durations
- **Micro-interactions (Hovers, Toggles, Chevrons)**: 120ms – 180ms.
- **Contextual Panels & Dropdowns (Depth Menu, Copilot, Modals)**: 200ms – 300ms.
- **Spatial Layout Morphs (Accordion, Sliding Indicators, 2D/3D Mode)**: 260ms – 360ms.
- **Continuous Interpolations (Coordinates, Time Scrubber, Value Pointers)**: 300ms – 400ms with fast damping.

## 3. Easing & Velocity
- **No Bouncy/Elastic Easing**: Avoid `easeOutElastic` or `bounce` in scientific tools; it feels frivolous and dated.
- **Entering Elements**: Decelerating curve (`easeOutQuart`, `easeOutCubic`, `cubic-bezier(0.16, 1, 0.3, 1)`). Fast start, gentle settle.
- **Exiting Elements**: Accelerating curve (`easeInQuad`, `easeInCubic`). Fast departure without lingering.
- **Numerical Interpolation**: Smooth quadratic/cubic decay (`easeOutQuad`) to prevent jarring jumps between discrete values.

## 4. Continuity & Morphing
- When selection changes (such as active variable navigation), move a single shared indicator element smoothly to the new target rather than fading out and fading in distinct rectangular cards.
- Layout expansion must compute height dynamically and cleanly transition overflow without clipping text abruptly.

## 5. Performance & Compositor Rules
- Animate only `transform` and `opacity` where possible.
- Avoid animating `width`, `height`, `top`, `left` directly during high-frequency frame loops; use `translate` or canvas rendering.
- For high-DPI viewports, keep canvas renders decoupled from DOM transition loops.
