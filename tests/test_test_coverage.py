# tests/test_test_coverage.py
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
