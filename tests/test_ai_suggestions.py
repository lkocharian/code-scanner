# tests/test_ai_suggestions.py
from code_scanner.ai_suggestions import get_suggestion
from code_scanner.issues import Issue


def test_get_suggestion_returns_complexity_advice():
    issue = Issue(
        type="complexity",
        file_path="code_scanner/ui.py",
        function_name="print_radar_chart",
        line_number=112,
        severity="high",
        message="Cyclomatic complexity 14",
        metrics={"cyclomatic": 14},
    )
    result = get_suggestion(issue, "def print_radar_chart(): pass")
    assert "print_radar_chart" in result
    assert "break" in result.lower() or "extract" in result.lower() or "smaller" in result.lower()


def test_get_suggestion_returns_documentation_advice():
    issue = Issue(
        type="documentation",
        file_path="code_scanner/scanner.py",
        function_name="run",
        line_number=1,
        severity="low",
        message="Missing docstring",
        metrics={},
    )
    result = get_suggestion(issue, "def run(): pass")
    assert "docstring" in result.lower()


def test_get_suggestion_returns_default_for_unknown_type():
    issue = Issue(
        type="unknown_type",
        file_path="foo.py",
        function_name=None,
        line_number=1,
        severity="low",
        message="Something",
        metrics={},
    )
    result = get_suggestion(issue, "x = 1")
    assert len(result) > 0
