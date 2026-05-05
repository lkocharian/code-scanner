# code_scanner/analyzers/documentation.py
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
import ast


@dataclass
class DocumentationResult:
    score: int
    documented_count: int
    total_count: int
    coverage_ratio: float


def _count_documentable_items(files: list[Path]) -> int:
    count = 0
    for path in files:
        try:
            tree = ast.parse(path.read_text())
        except SyntaxError:
            continue
        count += 1  # module itself
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                count += 1
    return count


def _count_missing_docstrings(files: list[Path]) -> int:
    if not files:
        return 0

    file_args = [str(f) for f in files]
    result = subprocess.run(
        [
            sys.executable, "-m", "pylint",
            "--disable=all",
            "--enable=missing-module-docstring,missing-class-docstring,missing-function-docstring",
            "--score=no",
            *file_args,
        ],
        capture_output=True,
        text=True,
    )

    output = result.stdout
    missing = 0
    for line in output.splitlines():
        if "missing-module-docstring" in line:
            missing += 1
        elif "missing-class-docstring" in line:
            missing += 1
        elif "missing-function-docstring" in line:
            missing += 1

    return missing


def analyze_documentation(files: list[Path]) -> DocumentationResult:
    if not files:
        return DocumentationResult(score=100, documented_count=0, total_count=0, coverage_ratio=0.0)

    total = _count_documentable_items(files)
    if total == 0:
        return DocumentationResult(score=100, documented_count=0, total_count=0, coverage_ratio=0.0)

    missing = _count_missing_docstrings(files)
    documented = total - missing
    ratio = documented / total
    score = round(ratio * 100)

    return DocumentationResult(
        score=score,
        documented_count=documented,
        total_count=total,
        coverage_ratio=round(ratio, 3),
    )
