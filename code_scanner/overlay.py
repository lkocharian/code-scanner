# code_scanner/overlay.py
import textwrap

from code_scanner.issues import Issue


def format_overlay_lines(issue: Issue, suggestion: str | None, width: int, height: int) -> list[str]:
    inner_width = width - 4
    lines: list[str] = []

    def add_border_top():
        lines.append("+" + "-" * (width - 2) + "+")

    def add_border_bottom():
        lines.append("+" + "-" * (width - 2) + "+")

    def add_line(text: str = ""):
        truncated = text[:inner_width]
        padding = inner_width - len(truncated)
        lines.append("| " + truncated + " " * padding + " |")

    def add_wrapped(text: str):
        wrapped = textwrap.wrap(text, width=inner_width)
        for wline in wrapped:
            add_line(wline)

    add_border_top()
    add_line("ISSUE DETECTED")
    add_line("-" * inner_width)
    add_line("")
    add_line(f"Type: {issue.type.replace('_', ' ').title()}")
    add_line(f"File: {issue.file_path}")
    if issue.function_name:
        add_line(f"Function: {issue.function_name} (line {issue.line_number})")
    else:
        add_line(f"Line: {issue.line_number}")
    add_line(f"Severity: {issue.severity}")
    add_line("")

    if issue.metrics:
        for key, value in issue.metrics.items():
            add_line(f"  {key}: {value}")
        add_line("")

    add_line("-" * min(inner_width, 30))

    if suggestion is None:
        add_line("")
        add_line("Consulting AI systems...")
        add_line("")
    else:
        add_line("REFACTOR SUGGESTION:")
        add_line("")
        add_wrapped(suggestion)
        add_line("")

    add_line("[Esc] to close")
    add_border_bottom()

    while len(lines) < height:
        lines.insert(-1, "| " + " " * inner_width + " |")
    lines = lines[:height - 1] + [lines[-1]]

    return lines
