# tests/test_complexity.py
import tempfile
from pathlib import Path

from code_scanner.analyzers.complexity import analyze_complexity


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
