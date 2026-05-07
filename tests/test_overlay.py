# tests/test_overlay.py
from code_scanner.overlay import format_overlay_lines
from code_scanner.issues import Issue


def test_format_overlay_shows_issue_details():
    issue = Issue(
        type="complexity",
        file_path="code_scanner/ui.py",
        function_name="print_radar_chart",
        line_number=112,
        severity="high",
        message="Cyclomatic complexity 14, nesting depth 5",
        metrics={"cyclomatic": 14, "nesting_depth": 5},
    )
    lines = format_overlay_lines(issue, suggestion=None, width=50, height=20)

    text = "\n".join(lines)
    assert "ISSUE DETECTED" in text
    assert "complexity" in text.lower()
    assert "print_radar_chart" in text
    assert "code_scanner/ui.py" in text
    assert "Consulting AI" in text


def test_format_overlay_with_suggestion():
    issue = Issue(
        type="complexity",
        file_path="x.py",
        function_name="f",
        line_number=1,
        severity="high",
        message="test",
        metrics={},
    )
    suggestion = "Extract the loop body into a helper function."
    lines = format_overlay_lines(issue, suggestion=suggestion, width=50, height=20)

    text = "\n".join(lines)
    assert "Extract the loop" in text
    assert "Consulting" not in text


def test_format_overlay_respects_width():
    issue = Issue(
        type="complexity",
        file_path="x.py",
        function_name="f",
        line_number=1,
        severity="high",
        message="test",
        metrics={},
    )
    lines = format_overlay_lines(issue, suggestion=None, width=40, height=15)
    for line in lines:
        assert len(line) <= 40
