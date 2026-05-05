# tests/test_main.py
import subprocess
import sys
import tempfile
from pathlib import Path


def test_full_report_output():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = '''"""Module."""


def greet(name):
    """Greet."""
    return f"Hello, {name}"
'''
        (root / "app.py").write_text(source)
        (root / "tests").mkdir()
        (root / "tests" / "test_app.py").write_text("def test_greet(): pass")

        result = subprocess.run(
            [sys.executable, "-m", "code_scanner", str(root)],
            capture_output=True,
            text=True,
        )

    assert result.returncode == 0
    assert "Code Quality Report" in result.stdout
    assert "Code Complexity" in result.stdout
    assert "Test Coverage" in result.stdout
    assert "Code Duplication" in result.stdout
    assert "Documentation Coverage" in result.stdout
    assert "COMPOSITE SCORE" in result.stdout


def test_no_python_files_exits_cleanly():
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run(
            [sys.executable, "-m", "code_scanner", tmp],
            capture_output=True,
            text=True,
        )

    assert result.returncode == 0
    assert "No Python files found" in result.stdout
