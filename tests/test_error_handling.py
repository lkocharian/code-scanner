# tests/test_error_handling.py
import subprocess
import sys
import tempfile
from pathlib import Path


def test_syntax_error_file_is_skipped_gracefully():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "good.py").write_text('"""Good."""\n\ndef foo():\n    """Foo."""\n    return 1\n')
        (root / "bad.py").write_text("def broken(\n")

        result = subprocess.run(
            [sys.executable, "-m", "code_scanner", str(root)],
            capture_output=True,
            text=True,
        )

    assert result.returncode == 0
    assert "Code Quality Report" in result.stdout


def test_nonexistent_path_exits_with_error():
    result = subprocess.run(
        [sys.executable, "-m", "code_scanner", "/nonexistent/path"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "not found" in result.stdout.lower() or "not found" in result.stderr.lower()
