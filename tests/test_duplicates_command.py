# tests/test_duplicates_command.py
import subprocess
import sys
import tempfile
from pathlib import Path


def test_duplicates_command_shows_detailed_blocks():
    block = "\n".join(f"    x_{i} = {i}" for i in range(20))
    code_a = f"def func_a():\n{block}\n"
    code_b = f"def func_b():\n{block}\n"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "a.py").write_text(code_a)
        (root / "b.py").write_text(code_b)

        result = subprocess.run(
            [sys.executable, "-m", "code_scanner", "duplicates", str(root)],
            capture_output=True,
            text=True,
        )

    assert result.returncode == 0
    assert "Detailed Report" in result.stdout
    # pylint may report just the filename without extension
    assert ("a.py" in result.stdout or "a:" in result.stdout)
    assert ("b.py" in result.stdout or "b:" in result.stdout)


def test_duplicates_command_no_duplication():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "a.py").write_text("def foo():\n    return 1\n")
        (root / "b.py").write_text("def bar():\n    return 2\n")

        result = subprocess.run(
            [sys.executable, "-m", "code_scanner", "duplicates", str(root)],
            capture_output=True,
            text=True,
        )

    assert result.returncode == 0
    assert "No duplicated blocks found" in result.stdout
