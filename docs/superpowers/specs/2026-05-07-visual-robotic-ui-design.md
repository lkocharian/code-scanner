# Visual & Robotic UI Overhaul

## Overview

Add visual flair to the CLI scanner output: an ASCII robot mascot, HUD-style status indicators, a radar/spider chart for scores, and robotic personality throughout.

## Visual Elements

### Welcome Screen
- Custom ASCII art robot mascot with the tool title
- Robotic greeting: `>>> SYSTEMS ONLINE... AWAITING INSTRUCTIONS`

### Scan Progress
- HUD-style progress indicators per analyzer: `[■■■□□] Analyzing complexity...`
- Displayed sequentially as each analyzer runs

### Results Display (Dual View)

**View 1 — Radar/Spider Chart:**
- ASCII-rendered radar chart with axes for each selected scan type
- Scores plotted as vertices, connected to form a shape
- Rendered using basic trigonometry and Unicode characters
- Displayed above the metrics list

**View 2 — Metrics List:**
- Existing detailed breakdown retained
- Section headers restyled as HUD readouts: `>>> COMPLEXITY MODULE`
- Score bars next to numeric values: `[■■■■■■■■░░] 80/100`

### Scan Complete
- Small robot face: `[◉‿◉]` with message `>>> ANALYSIS COMPLETE`

### Post-Scan Prompt
- Same export/exit menu, with HUD-style border or prefix

## Architecture

### New File
- `code_scanner/ui.py` — all visual rendering:
  - Robot ASCII art (large welcome, small complete)
  - Radar chart renderer (trig-based ASCII plotting)
  - HUD-style formatters (section headers, progress bars, score bars)
  - Robotic messages

### Modified Files
- `code_scanner/__main__.py` — use `ui.py` functions for display instead of plain print
- `code_scanner/report.py` — no changes (HTML stays clean/minimal)

### Constraints
- No new dependencies — pure Python math + Unicode box-drawing
- pyfiglet removed (replaced by custom robot art)
- Terminal width assumed 80+ columns for radar chart
- Radar chart gracefully degrades to just the metrics list if fewer than 3 axes selected

## Out of Scope
- Color/ANSI codes (keep it monochrome for now, can add later)
- Animation or real-time progress (just sequential print statements)
