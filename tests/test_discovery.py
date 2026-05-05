import tempfile
from pathlib import Path

from code_scanner.discovery import discover_files


def test_discovers_python_files():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "app.py").write_text("x = 1")
        (root / "utils.py").write_text("y = 2")

        result = discover_files(root)

        assert len(result.source_files) == 2
        assert len(result.test_files) == 0


def test_classifies_test_files_by_directory():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "app.py").write_text("x = 1")
        (root / "tests").mkdir()
        (root / "tests" / "test_app.py").write_text("assert True")

        result = discover_files(root)

        assert len(result.source_files) == 1
        assert len(result.test_files) == 1


def test_classifies_test_files_by_prefix():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "app.py").write_text("x = 1")
        (root / "test_app.py").write_text("assert True")

        result = discover_files(root)

        assert len(result.source_files) == 1
        assert len(result.test_files) == 1


def test_classifies_test_files_by_suffix():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "app.py").write_text("x = 1")
        (root / "app_test.py").write_text("assert True")

        result = discover_files(root)

        assert len(result.source_files) == 1
        assert len(result.test_files) == 1


def test_excludes_venv_and_pycache():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "app.py").write_text("x = 1")
        (root / ".venv").mkdir()
        (root / ".venv" / "lib.py").write_text("z = 3")
        (root / "__pycache__").mkdir()
        (root / "__pycache__" / "app.cpython-311.pyc").write_text("")

        result = discover_files(root)

        assert len(result.source_files) == 1
        assert len(result.test_files) == 0
