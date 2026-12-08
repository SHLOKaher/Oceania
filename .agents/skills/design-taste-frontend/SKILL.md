---
name: design-taste-frontend
description: "Anti-slop frontend design reasoning skill. Infers brief requirements, sets visual dials (DESIGN_VARIANCE, MOTION_INTENSITY, VISUAL_DENSITY), enforces authentic design systems, typography pairings, and layout restraint for web applications and visualization platforms."
---

# Taste Skill: Anti-Slop Frontend Design Guide

Provides design discernment to prevent AI coding agents from generating generic, templated, or visually cramped interfaces.

## 1. Brief Inference & Dial Settings
Before generating or auditing designs, infer the context and calibrate the three core design dials:

For **Scientific Visualization Platforms (Oceania)**:
- **`DESIGN_VARIANCE: 4`** (Balanced, structured, geometric clarity over erratic chaos)
- **`MOTION_INTENSITY: 4`** (Subtle, mathematical, calm, purposeful physical transitions)
- **`VISUAL_DENSITY: 3`** (Airy, spacious, high negative space, floating instruments)

## 2. Anti-Default Biases
- Overcome the LLM reflex to fill empty space. Negative space around scientific instruments provides cognitive breathing room.
- Reject generic "Cyberpunk / Crypto / Gaming HUD" styling for scientific tools.
- Never hand-roll inconsistent SVG icon styles; maintain uniform stroke width and optical weight across all glyphs.
- Avoid centered alignment for dense control lists; use left-aligned hierarchies with tabular data right-aligned.

## 3. Typography & Proportion
- **Display**: High-character grotesque or geometric display font for branding and major category heads (`Space Grotesk`).
- **Interface**: Clean, neutral, highly legible sans for navigation and body (`Inter`).
- **Scientific Data**: Monospace font with tabular figures for coordinates, measurements, time, and scale ticks (`JetBrains Mono`).

## 4. Materials & Surfaces
- Avoid stacking multiple blurry glass layers.
- When using `backdrop-filter`, pair with ultra-thin hairline borders (`rgba(255, 255, 255, 0.08)`) and deep dark neutral fills to preserve contrast.
- Ensure the background canvas/globe remains razor-sharp and un-occluded.
