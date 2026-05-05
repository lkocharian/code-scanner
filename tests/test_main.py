import subprocess
import sys


def test_cli_runs_without_error():
    result = subprocess.run(
        [sys.executable, "-m", "code_scanner"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "Code Quality Report" in result.stdout
