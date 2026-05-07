# tests/test_complexity.py
import tempfile
import textwrap
from pathlib import Path

from code_scanner.analyzers.complexity import analyze_complexity
from code_scanner.issues import Issue


def test_simple_function_scores_high():
    code = '''
def greet(name):
    return f"Hello, {name}"
'''
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(code)
        path = Path(f.name)

    result = analyze_complexity([path])

    assert result.score >= 90
    assert result.avg_cyclomatic <= 2
    assert result.avg_nesting_depth <= 1


def test_complex_function_scores_low():
    code = '''
def process(data):
    for item in data:
        if item.valid:
            for sub in item.children:
                if sub.active:
                    if sub.value > 10:
                        for x in sub.elements:
                            if x.ready:
                                yield x
'''
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(code)
        path = Path(f.name)

    result = analyze_complexity([path])

    assert result.score < 60
    assert result.avg_nesting_depth >= 4


def test_empty_file_list_returns_perfect_score():
    result = analyze_complexity([])
    assert result.score == 100


def test_complexity_returns_issues():
    code = textwrap.dedent("""
        def simple():
            return 1

        def complex_func():
            for i in range(10):
                if i > 5:
                    for j in range(i):
                        if j > 2:
                            while j > 0:
                                j -= 1
            return i
    """)
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(code)
        f.flush()
        result = analyze_complexity([Path(f.name)])

    assert hasattr(result, "issues")
    assert isinstance(result.issues, list)
    complex_issues = [i for i in result.issues if i.function_name == "complex_func"]
    assert len(complex_issues) > 0
    assert complex_issues[0].type == "complexity"
    assert complex_issues[0].severity in ("high", "medium")
    assert "cyclomatic" in complex_issues[0].metrics


def test_complexity_no_issues_for_simple_code():
    code = textwrap.dedent("""
        def hello():
            return "hi"
    """)
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(code)
        f.flush()
        result = analyze_complexity([Path(f.name)])

    assert result.issues == []
