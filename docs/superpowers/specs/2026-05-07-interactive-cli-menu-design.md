# Interactive CLI Menu Design

## Overview

Replace the current argv-based `__main__.py` with an InquirerPy-driven interactive flow that presents a welcome banner, lets users select scans via checkbox, displays results, and offers HTML export.

## User Flow

1. User runs `python -m code_scanner`
2. ASCII art banner displayed (pyfiglet, "Code Scanner" text)
3. Checkbox prompt appears with options:
   - Complexity
   - Test Coverage
   - Code Duplication
   - Documentation Coverage
   - Full Scan (last item; selects all analyzers)
4. Selected analyzers run against the current directory (or provided path)
5. Results display in terminal using existing formatting
6. Follow-up prompt: "Export to HTML" / "Exit"
7. If export: write `scan_report_YYYY-MM-DD.html` to current directory, print file path, then exit

## Architecture

### File Changes

| File | Change |
|------|--------|
| `code_scanner/__main__.py` | Rewrite as interactive menu using InquirerPy |
| `code_scanner/scanner.py` | Add `run_selected(path, analyzers)` returning result dict without printing |
| `code_scanner/report.py` (new) | HTML report generation from analyzer result objects |

### Design Constraints

- Existing `run()` and `run_duplicates()` remain available for non-interactive/scripted usage
- No changes to analyzer modules — they already return structured dataclass results
- Menu logic lives entirely in `__main__.py`; scanner.py stays a pure orchestration layer
- Result objects are passed to both terminal display and HTML export — single source of truth

### Checkbox Behavior

- "Full Scan" when selected means run all analyzers, regardless of other selections
- If user selects nothing and submits, re-prompt (InquirerPy validation)
- Composite score only displayed when all four analyzers are selected (i.e., Full Scan or all individually checked)

### HTML Report

- File name: `scan_report_YYYY-MM-DD.html`
- Contains the same information shown in terminal output
- Minimal styling (inline CSS, no external dependencies)
- Standalone single-file HTML

### Dependencies

- `InquirerPy` — interactive checkbox and select prompts
- `pyfiglet` — ASCII art banner generation

## Out of Scope

- Console script entry point (`scan_repo` command) — future enhancement
- AI-assisted refactoring workflow — separate follow-up project
- JSON/other export formats — can be added later to the follow-up prompt
