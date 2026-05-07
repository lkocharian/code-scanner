# tests/test_test_coverage.py
from pathlib import Path

from code_scanner.analyzers.test_coverage import analyze_test_coverage


def test_equal_ratio_scores_100():
    result = analyze_test_coverage(source_count=10, test_count=10)
    assert result.score == 100
    assert result.ratio == 1.0


def test_no_tests_scores_0():
    result = analyze_test_coverage(source_count=10, test_count=0)
    assert result.score == 0
    assert result.ratio == 0.0


def test_half_ratio_scores_50():
    result = analyze_test_coverage(source_count=10, test_count=5)
    assert result.score == 50
    assert result.ratio == 0.5


def test_more_tests_than_source_caps_at_100():
    result = analyze_test_coverage(source_count=5, test_count=10)
    assert result.score == 100


def test_zero_source_files_scores_100():
    result = analyze_test_coverage(source_count=0, test_count=0)
    assert result.score == 100


def test_test_coverage_returns_issues():
    source_files = [
        Path("code_scanner/scanner.py"),
        Path("code_scanner/ui.py"),
        Path("code_scanner/report.py"),
    ]
    test_files = [
        Path("tests/test_scanner.py"),
    ]
    result = analyze_test_coverage(
        source_count=len(source_files),
        test_count=len(test_files),
        source_files=source_files,
        test_files=test_files,
    )
    assert hasattr(result, "issues")
    assert isinstance(result.issues, list)
    untested = [i for i in result.issues if "ui.py" in i.file_path]
    assert len(untested) == 1
    assert untested[0].type == "test_coverage"


def test_test_coverage_no_issues_when_all_tested():
    source_files = [Path("src/app.py")]
    test_files = [Path("tests/test_app.py")]
    result = analyze_test_coverage(
        source_count=1, test_count=1,
        source_files=source_files, test_files=test_files,
    )
    assert result.issues == []


def test_test_coverage_skips_init():
    source_files = [Path("src/__init__.py"), Path("src/app.py")]
    test_files = []
    result = analyze_test_coverage(
        source_count=2, test_count=0,
        source_files=source_files, test_files=test_files,
    )
    assert len(result.issues) == 1
    assert "app.py" in result.issues[0].file_path


def test_test_coverage_backwards_compatible():
    result = analyze_test_coverage(source_count=5, test_count=3)
    assert result.score == 60
    assert result.issues == []
