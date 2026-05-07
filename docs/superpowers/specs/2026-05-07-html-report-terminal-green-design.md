# Terminal Green HTML Report Design

## Overview

Restyle the HTML report output with a CRT terminal green aesthetic, custom inline SVG robotic icons, and a monospace-driven layout that mirrors the CLI's robotic personality.

## Color Scheme

- Background: `#0a0a0a` (near-black)
- Primary text: `#33ff33` (phosphor green)
- Dim text/borders: `#1a8c1a` (darker green)
- Glow effect: green `text-shadow` on headings
- All monospace font (`Courier New`, `monospace`)

## CRT Effects

- Subtle scanline overlay via repeating linear gradient on `body::after`
- Green text-shadow glow on `h1`, `h2`, composite score
- Sharp borders (no border-radius) with green outlines

## SVG Icons (Monochrome Green Line-Art)

All icons rendered as inline SVG, stroke-only, in phosphor green (`#33ff33`):

| Section | Icon |
|---------|------|
| Report header | Robot mascot (simplified CLI robot) |
| Complexity | Gear |
| Test Coverage | Shield |
| Duplication | Copy/layers |
| Documentation | Book |
| Composite Score | Circuit-brain |
| Score >= 70 | Checkmark (inline, small) |
| Score < 70 | Warning triangle (inline, small) |

## Layout Structure

1. **Header** — centered robot mascot SVG + "CODE SCANNER REPORT" title with glow + `>>> SCAN DATE: YYYY-MM-DD`
2. **Sections** — each module gets:
   - Bordered box header: icon + module name
   - Content below with metrics
   - Score indicator icon (checkmark or warning) next to the score value
3. **Radar chart** — keep existing SVG but restyle: green axis lines/borders, green polygon stroke, green-tinted fill (`rgba(51, 255, 51, 0.15)`)
4. **Composite score** — bottom section with circuit-brain icon, larger font, glow emphasis

## Files Modified

- `code_scanner/report.py` — complete restyle of HTML generation, add SVG icon functions, update radar chart colors

## Constraints

- No external dependencies (all inline CSS + inline SVG)
- Single standalone HTML file
- No JavaScript
