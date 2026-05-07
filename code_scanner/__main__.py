import sys
from pathlib import Path

from code_scanner.scanner import run, run_duplicates, run_selected, ALL_ANALYZERS


ANALYZER_DISPLAY_NAMES = {
    "complexity": "complexity",
    "test_coverage": "test coverage",
    "duplication": "duplication",
    "documentation": "documentation",
}


def _interactive_menu(root: Path) -> None:
    from InquirerPy import inquirer
    from InquirerPy.validator import EmptyInputValidator

    from code_scanner.explore import run_explore
    from code_scanner.report import export_html
    from code_scanner.ui import (
        print_welcome,
        print_scan_progress,
        print_scan_complete,
        print_results,
    )

    SCAN_CHOICES = [
        {"name": "Complexity", "value": "complexity"},
        {"name": "Test Coverage", "value": "test_coverage"},
        {"name": "Code Duplication", "value": "duplication"},
        {"name": "Documentation Coverage", "value": "documentation"},
        {"name": "Full Scan", "value": "full_scan"},
    ]

    print_welcome()

    selected = inquirer.checkbox(
        message="Select scans to run:",
        choices=SCAN_CHOICES,
        instruction="(Space to select, Enter to confirm)",
        validate=EmptyInputValidator("You must select at least one scan."),
    ).execute()

    if "full_scan" in selected:
        analyzers = ALL_ANALYZERS
    else:
        analyzers = selected

    print()
    for i, analyzer in enumerate(analyzers, 1):
        print_scan_progress(ANALYZER_DISPLAY_NAMES[analyzer], i, len(analyzers))

    results = run_selected(str(root), analyzers)

    if not results:
        print("  >>> NO PYTHON FILES DETECTED. ABORTING.")
        return

    print_scan_complete()
    print_results(results)

    action = inquirer.select(
        message=">>> NEXT ACTION:",
        choices=[
            {"name": "Explore Codebase", "value": "explore"},
            {"name": "Export to HTML", "value": "export"},
            {"name": "Exit", "value": "exit"},
        ],
    ).execute()

    if action == "export":
        filename = export_html(results)
        print(f"  >>> REPORT SAVED TO: {filename}")
    elif action == "explore":
        issues = results.get("issues", [])
        run_explore(issues)


def main():
    args = sys.argv[1:]

    if args and args[0] == "duplicates":
        path = args[1] if len(args) > 1 else "."
        root = Path(path).resolve()
        if not root.exists():
            print(f"Error: Path not found: {root}", file=sys.stderr)
            sys.exit(1)
        run_duplicates(str(root))
        return

    path = args[0] if args else "."
    root = Path(path).resolve()

    if not root.exists():
        print(f"Error: Path not found: {root}", file=sys.stderr)
        sys.exit(1)

    if sys.stdin.isatty():
        _interactive_menu(root)
    else:
        run(str(root))


if __name__ == "__main__":
    main()
