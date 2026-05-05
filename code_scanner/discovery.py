from dataclasses import dataclass
from pathlib import Path


EXCLUDED_DIRS = {
    ".git", ".venv", "venv", "__pycache__",
    "node_modules", ".tox", ".eggs", "build", "dist",
}


@dataclass
class FileSet:
    source_files: list[Path]
    test_files: list[Path]

    @property
    def all_files(self) -> list[Path]:
        return self.source_files + self.test_files


def _is_excluded(path: Path) -> bool:
    return any(part in EXCLUDED_DIRS for part in path.parts)


def _is_test_file(path: Path) -> bool:
    if any(part in ("tests", "test") for part in path.parent.parts):
        return True
    name = path.name
    return name.startswith("test_") or name.endswith("_test.py")


def discover_files(root: Path) -> FileSet:
    source_files: list[Path] = []
    test_files: list[Path] = []

    for path in root.rglob("*.py"):
        if _is_excluded(path.relative_to(root)):
            continue
        if _is_test_file(path.relative_to(root)):
            test_files.append(path)
        else:
            source_files.append(path)

    return FileSet(source_files=source_files, test_files=test_files)
