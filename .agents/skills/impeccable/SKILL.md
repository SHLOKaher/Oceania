---
name: impeccable
description: "Use when designing, auditing, critiquing, polishing, distilling, typeset, layout, colorizing, or refining frontend interfaces. Enforces anti-patterns (no card soup, no nested cards, no purple-blue gradients, no un-tinted grays, no bouncy animation), spatial hierarchy, typography craft, cognitive load reduction, and intentional visual direction. Compatible with Oceania's vanilla HTML/CSS/JS, CesiumJS, and Anime.js architecture."
---

# Impeccable: Expert Design Director Skill

This skill provides design direction, critique, and audit reasoning to elevate user interfaces to exceptional craft and eliminate AI-generated frontend design tropes.

## Core Anti-Patterns & Bans
- **Never default to "Card Soup"**: Do not wrap every control, metric, or variable in a heavy bordered box or nest cards inside cards.
- **Never use AI-default colors**: Ban generic purple-to-blue gradients, saturated neon cyan-magenta meshes, and un-tinted grays (`#808080`). All dark surfaces must be subtly tinted (e.g. oceanic blue-black `#01040a`, `#020612`).
- **Never overuse generic fonts**: Avoid using a single sans font for every purpose. Establish distinct roles: Display (e.g., Space Grotesk), Body (e.g., Inter), and Scientific Data/Numeric (e.g., JetBrains Mono).
- **Never animate without purpose**: Ban unmotivated constant loops, bouncy/elastic easing, and decorative motion that competes with primary visualization.
- **Never trap the primary visualization**: The primary interactive canvas/globe must remain dominant (>80% visual field), not confined inside a dashboard widget.

## Command Operations
- **`audit`**: Comprehensive quality check for visual clutter, contrast, accessibility, rendering sharpness, and performance bottlenecks.
- **`critique`**: Review visual hierarchy, information density, typography balance, and aesthetic alignment.
- **`distill`**: Strip non-essential decorative borders, labels, redundant controls, and fake telemetry.
- **`polish`**: Precision alignment, micro-spacing, hairline borders, consistent typography leading, and finish quality.
- **`typeset`**: Enforce strict typographic scale, weight hierarchy, tabular figures for numeric metrics, and character width constraints.
- **`animate`**: Calibrate purposeful, physical transitions (easing, durations, spatial continuity) using purposeful timing.

## Design Execution Principles
1. **The Brief Wins**: In scientific platforms, clarity, precision, and spatial immersion take priority over decorative marketing flourishes.
2. **Visual Hierarchy Over Borders**: Use whitespace, font size, weight, and color luminance to group controls rather than drawing borders around everything.
3. **Restrained Accent Colors**: Accent colors must carry specific semantic meaning (e.g., ice-cyan for active selection, amber for temporal markers, red for errors).
