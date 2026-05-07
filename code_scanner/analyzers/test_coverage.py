# code_scanner/analyzers/test_coverage.py
from dataclasses import dataclass, field
from pathlib import Path

from code_scanner.issues import Issue


@dataclass
class TestCoverageResult:
    score: int
    ratio: float
    source_count: int
    test_count: int
    issues: list[Issue] = field(default_factory=list)


def _find_untested_files(source_files: list[Path], test_files: list[Path]) -> list[Issue]:
    test_names = set()
    for t in test_files:
        name = t.stem
        if name.startswith("test_"):
            test_names.add(name[5:])
        elif name.endswith("_test"):
            test_names.add(name[:-5])

    issues = []
    for src in source_files:
        if src.stem == "__init__":
            continue
        if src.stem not in test_names:
            issues.append(Issue(
                type="test_coverage",
                file_path=str(src),
                function_name=None,
                line_number=1,
                severity="medium",
                message=f"No test file found for {src.name}",
                metrics={},
            ))
    return issues


def analyze_test_coverage(
    source_count: int,
    test_count: int,
    source_files: list[Path] | None = None,
    test_files: list[Path] | None = None,
) -> TestCoverageResult:
    if source_count == 0:
        return TestCoverageResult(score=100, ratio=0.0, source_count=0, test_count=test_count, issues=[])

    ratio = test_count / source_count
    score = min(round(ratio * 100), 100)

    issues = []
    if source_files is not None and test_files is not None:
        issues = _find_untested_files(source_files, test_files)

    return TestCoverageResult(
        score=score,
        ratio=round(ratio, 2),
        source_count=source_count,
        test_count=test_count,
        issues=issues,
    )
