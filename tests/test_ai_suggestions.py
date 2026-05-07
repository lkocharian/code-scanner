# tests/test_ai_suggestions.py
from unittest.mock import patch, MagicMock

from code_scanner.ai_suggestions import build_prompt, get_suggestion
from code_scanner.issues import Issue


def test_build_prompt_includes_issue_context():
    issue = Issue(
        type="complexity",
        file_path="code_scanner/ui.py",
        function_name="print_radar_chart",
        line_number=112,
        severity="high",
        message="Cyclomatic complexity 14, nesting depth 5",
        metrics={"cyclomatic": 14, "nesting_depth": 5},
    )
    source_snippet = "def print_radar_chart(scores):\n    # lots of code\n    pass"
    prompt = build_prompt(issue, source_snippet)

    assert "print_radar_chart" in prompt
    assert "complexity" in prompt.lower()
    assert "code_scanner/ui.py" in prompt
    assert source_snippet in prompt


@patch("code_scanner.ai_suggestions.anthropic")
def test_get_suggestion_returns_text(mock_anthropic):
    mock_client = MagicMock()
    mock_anthropic.Anthropic.return_value = mock_client
    mock_client.messages.create.return_value = MagicMock(
        content=[MagicMock(text="Extract the ring-drawing loop into a helper function.")]
    )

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
    assert "Extract" in result


@patch("code_scanner.ai_suggestions.anthropic")
def test_get_suggestion_handles_timeout(mock_anthropic):
    mock_client = MagicMock()
    mock_anthropic.Anthropic.return_value = mock_client
    mock_client.messages.create.side_effect = Exception("Connection timeout")

    issue = Issue(
        type="complexity",
        file_path="unique_file.py",
        function_name="f",
        line_number=1,
        severity="high",
        message="test",
        metrics={},
    )
    result = get_suggestion(issue, "def f(): pass")
    assert "unavailable" in result.lower()
