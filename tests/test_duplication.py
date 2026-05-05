# tests/test_duplication.py
import tempfile
from pathlib import Path

from code_scanner.analyzers.duplication import analyze_duplication


def test_no_duplication_scores_100():
    code_a = '''
def foo():
    return 1

def bar():
    return 2
'''
    code_b = '''
def baz():
    return 3

def qux():
    return 4
'''
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "a.py").write_text(code_a)
        (root / "b.py").write_text(code_b)

        result = analyze_duplication([root / "a.py", root / "b.py"])

    assert result.score >= 90


def test_heavy_duplication_scores_low():
    block = "\n".join(f"    x_{i} = {i}" for i in range(20))
    code_a = f"def func_a():\n{block}\n"
    code_b = f"def func_b():\n{block}\n"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "a.py").write_text(code_a)
        (root / "b.py").write_text(code_b)

        result = analyze_duplication([root / "a.py", root / "b.py"])

    assert result.score < 80
    assert result.duplicated_lines > 0


def test_empty_file_list_returns_perfect_score():
    result = analyze_duplication([])
    assert result.score == 100
