---
name: review-animations
description: "Auditing skill to evaluate web animations, micro-interactions, numerical interpolations, and transition curves against high-craft design standards. Detects unmotivated motion, jank, inappropriate easing, duration mismatch, and visual distractions."
---

# Review Animations: Motion Audit & Craft Checklist

Use this checklist to perform rigorous motion audits on existing or proposed animated interactions.

## Motion Audit Checklist

1. **Purpose & Motivation**:
   - Does this animation communicate spatial origin, state change, or quantitative progression?
   - Is there any infinite loop or idle pulsating that draws attention away from the primary visualization?

2. **Duration Check**:
   - Is the duration appropriate for the physical distance and scale? (Too slow = sluggish feeling; too fast = flash of unstyled content).
   - Are micro-interactions sub-200ms?
   - Are spatial transitions sub-350ms?

3. **Easing Verification**:
   - Are entrance transitions decelerating?
   - Are exit transitions accelerating?
   - Is bounce/elastic easing completely absent?

4. **Numerical Interpolation**:
   - Do rapidly changing numbers (e.g. coordinates, timeline dates, sensor metrics) interpolate smoothly or jump discontinuously?
   - Are values formatted with fixed decimal places and tabular font figures (`font-variant-numeric: tabular-nums`) to prevent horizontal jitter?

5. **Interactivity & Interruptibility**:
   - Can the user interrupt or reverse the animation mid-flight without getting stuck or lagging?
   - Does timeline dragging immediately cancel auto-playback or smoothly take over?

6. **Hardware & Frame Rate Impact**:
   - Does the animation trigger layout recalculations (`reflow`) on every frame?
   - Is it compositor-friendly (`transform`, `opacity`)?
