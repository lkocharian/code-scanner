# tests/test_documentation.py
import tempfile
from pathlib import Path

from code_scanner.analyzers.documentation import analyze_documentation


def test_fully_documented_scores_100():
    code = '''"""Module docstring."""


def greet(name):
    """Greet someone."""
    return f"Hello, {name}"


class User:
    """A user."""

    def __init__(self, name):
        """Init user."""
        self.name = name
'''
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(code)
        path = Path(f.name)

    result = analyze_documentation([path])

    assert result.score == 100


def test_undocumented_scores_0():
    code = '''
def greet(name):
    return f"Hello, {name}"


class User:
    def __init__(self, name):
        self.name = name
'''
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(code)
        path = Path(f.name)

    result = analyze_documentation([path])

    assert result.score < 30


def test_empty_file_list_returns_perfect_score():
    result = analyze_documentation([])
    assert result.score == 100


def test_documentation_returns_issues():
    code = '''
def undocumented_func():
    pass

def documented_func():
    """This has docs."""
    pass
'''
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(code)
        path = Path(f.name)

    result = analyze_documentation([path])

    assert hasattr(result, "issues")
    assert isinstance(result.issues, list)
    assert len(result.issues) >= 1
    func_issues = [i for i in result.issues if i.function_name == "undocumented_func"]
    assert len(func_issues) == 1
    assert func_issues[0].type == "documentation"
