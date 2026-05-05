# code_scanner/analyzers/test_coverage.py
from dataclasses import dataclass


@dataclass
class TestCoverageResult:
    score: int
    ratio: float
    source_count: int
    test_count: int


def analyze_test_coverage(source_count: int, test_count: int) -> TestCoverageResult:
    if source_count == 0:
        return TestCoverageResult(score=100, ratio=0.0, source_count=0, test_count=test_count)

    ratio = test_count / source_count
    score = min(round(ratio * 100), 100)

    return TestCoverageResult(
        score=score,
        ratio=round(ratio, 2),
        source_count=source_count,
        test_count=test_count,
    )
