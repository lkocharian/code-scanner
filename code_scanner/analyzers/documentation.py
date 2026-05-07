# code_scanner/analyzers/documentation.py
import ast
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from code_scanner.issues import Issue


@dataclass
class DocumentationResult:
    score: int
    documented_count: int
    total_count: int
    coverage_ratio: float
    issues: list[Issue] = field(default_factory=list)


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


def _extract_name_at_line(filepath: str, lineno: int) -> str | None:
    try:
        tree = ast.parse(Path(filepath).read_text())
    except (SyntaxError, OSError):
        return None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.lineno == lineno:
                return node.name
    return None


def _find_missing_docstrings(files: list[Path]) -> list[Issue]:
    if not files:
        return []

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

    issues: list[Issue] = []
    for line in result.stdout.splitlines():
        match = re.match(r"^(.+?):(\d+):\d+: C\d+: (.+?) \((missing-\w+-docstring)\)", line)
        if match:
            filepath = match.group(1)
            lineno = int(match.group(2))
            message = match.group(3)
            check_type = match.group(4)

            func_name = None
            if check_type in ("missing-function-docstring", "missing-class-docstring"):
                func_name = _extract_name_at_line(filepath, lineno)

            issues.append(Issue(
                type="documentation",
                file_path=filepath,
                function_name=func_name,
                line_number=lineno,
                severity="low",
                message=message,
                metrics={},
            ))

    return issues


def analyze_documentation(files: list[Path]) -> DocumentationResult:
    if not files:
        return DocumentationResult(score=100, documented_count=0, total_count=0, coverage_ratio=0.0, issues=[])

    total = _count_documentable_items(files)
    if total == 0:
        return DocumentationResult(score=100, documented_count=0, total_count=0, coverage_ratio=0.0, issues=[])

    issues = _find_missing_docstrings(files)
    missing = len(issues)
    documented = total - missing
    ratio = documented / total
    score = round(ratio * 100)

    return DocumentationResult(
        score=score,
        documented_count=documented,
        total_count=total,
        coverage_ratio=round(ratio, 3),
        issues=issues,
    )
