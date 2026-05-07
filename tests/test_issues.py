from code_scanner.issues import Issue


def test_issue_creation():
    issue = Issue(
        type="complexity",
        file_path="code_scanner/ui.py",
        function_name="print_radar_chart",
        line_number=112,
        severity="high",
        message="Cyclomatic complexity of 14 exceeds threshold",
        metrics={"cyclomatic": 14, "nesting_depth": 5},
    )
    assert issue.type == "complexity"
    assert issue.file_path == "code_scanner/ui.py"
    assert issue.function_name == "print_radar_chart"
    assert issue.line_number == 112
    assert issue.severity == "high"
    assert issue.metrics["cyclomatic"] == 14


def test_issue_without_function():
    issue = Issue(
        type="documentation",
        file_path="code_scanner/scanner.py",
        function_name=None,
        line_number=1,
        severity="low",
        message="Missing module docstring",
        metrics={},
    )
    assert issue.function_name is None
    assert issue.metrics == {}
