# tests/test_scoring.py
from code_scanner.scoring import compute_composite


def test_all_perfect_scores_100():
    result = compute_composite(
        complexity=100, test_coverage=100, duplication=100, documentation=100
    )
    assert result == 100


def test_all_zero_scores_0():
    result = compute_composite(
        complexity=0, test_coverage=0, duplication=0, documentation=0
    )
    assert result == 0


def test_weighted_calculation():
    # complexity=80*0.35 + test=60*0.30 + dup=90*0.20 + doc=70*0.15
    # = 28 + 18 + 18 + 10.5 = 74.5 -> 74
    result = compute_composite(
        complexity=80, test_coverage=60, duplication=90, documentation=70
    )
    assert result == 74


def test_rounds_to_nearest_integer():
    # complexity=73*0.35 + test=61*0.30 + dup=85*0.20 + doc=44*0.15
    # = 25.55 + 18.3 + 17.0 + 6.6 = 67.45 -> 67
    result = compute_composite(
        complexity=73, test_coverage=61, duplication=85, documentation=44
    )
    assert result == 67
