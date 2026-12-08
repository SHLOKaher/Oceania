# DESIGN.md — Oceania Design System & Guidelines

## 1. Visual Hierarchy & Composition
- **Globe Dominance**: The Cesium 3D/2D canvas is full-screen (`100vw` × `100vh`).
- **Floating Layer Architecture**: All UI elements float over the canvas with `pointer-events: none` on the overlay and `pointer-events: auto` on interactive instruments.
- **Visual Density**: Low (Airy). Controls occupy peripheral anchors (Top-Left: Brand; Left: Variables; Top-Right: Depth; Right: Legend; Bottom: Timeline; Bottom-Right: Copilot).

## 2. Typography System
Strict 3-tier hierarchy separating display character, interface legibility, and numeric precision:

| Tier | Font Family | Weights | Usage | Sample Specs |
| :--- | :--- | :--- | :--- | :--- |
| **Display** | `Space Grotesk` | 600, 700 | Brand mark, Category headers, Layer titles, Modal titles | `11px - 20px`, `letter-spacing: 0.8px - 2px`, uppercase |
| **Interface / Body** | `Inter` | 400, 500, 600 | Navigation item titles, UI labels, descriptions, dropdown items | `11px - 13px`, `line-height: 1.4` |
| **Scientific / Numeric** | `JetBrains Mono` | 400, 500, 600 | Coordinates (`LAT/LON`), colormap ticks, units, dates, elevations | `9.5px - 12px`, `tabular-nums` |

## 3. Color Palette & Semantics
All dark neutrals are subtly tinted with deep oceanic space blue:

```css
:root {
    /* Cosmic Void & Oceanic Neutrals */
    --bg-void: #01040a;               /* Root universe canvas */
    --bg-space: #020612;              /* Earth base backdrop */
    --bg-floating: rgba(6, 12, 24, 0.65); /* Floating instrument glass */
    --bg-floating-hover: rgba(12, 20, 36, 0.82);
    --bg-floating-solid: #070d1a;     /* Dropdowns and popups */
    --bg-item-active: rgba(56, 189, 248, 0.10);

    /* Hairline Glass Borders */
    --border-hairline: rgba(255, 255, 255, 0.08);
    --border-hover: rgba(255, 255, 255, 0.16);
    --border-active: rgba(56, 189, 248, 0.35);

    /* Semantic Accents */
    --accent-ice: #72c9d8;            /* Calm data readouts & secondary icons */
    --accent-cyan: #38bdf8;           /* Active variable selection & interaction */
    --accent-amber: #fbbf24;          /* Live temporal date & current state marker */
    --accent-red: #ef4444;            /* Error states only */

    /* Typography Luminance */
    --text-pure: #ffffff;             /* Primary titles, active values */
    --text-dim: #cbd5e1;              /* Secondary labels, body text */
    --text-muted: #64748b;            /* Subtitles, inactive category tags */
    --text-subtle: #475569;           /* Ticks, inactive chevrons */
}
```

## 4. Surface & Glass Treatment
- **Blur**: Restrained `backdrop-filter: blur(16px)` to `blur(24px)`.
- **Borders**: 1px solid hairline (`rgba(255, 255, 255, 0.08)`).
- **Shadows**: Soft, deep ambient diffusion (`0 16px 40px rgba(0, 0, 0, 0.5)`). Never use harsh neon dropshadows.
- **Corner Radii**:
  - Small pills / badges: `20px` - `30px`
  - Floating panels / accordions: `12px` - `14px`
  - Dropdown items / chips: `6px`

## 5. Motion Laws (Anime.js)
1. **Coordinate Numerical Easing**: 360ms `easeOutQuad` decay for smooth spatial latitude/longitude transitions.
2. **Variable Indicator Gliding**: 300ms `easeOutCubic` single-pill sliding motion.
3. **Category Accordion**: 260ms `easeOutQuart` (open), 200ms `easeInOutQuad` (close).
4. **Contextual Dropdowns / Popups**: 220ms - 280ms scale (`[0.96, 1]`) and translateY (`[14px, 0]`).
5. **Oceanic Click Pulse**: 800ms `easeOutExpo` radial expansion (`[0.15, 2.2]`) with opacity decay (`[0.85, 0]`).
6. **No Elastic or Bouncy Easing**: Always use decelerating or smooth polynomial curves.
