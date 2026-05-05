# code_scanner/scoring.py
WEIGHTS = {
    "complexity": 0.35,
    "test_coverage": 0.30,
    "duplication": 0.20,
    "documentation": 0.15,
}


def compute_composite(
    complexity: int,
    test_coverage: int,
    duplication: int,
    documentation: int,
) -> int:
    composite = (
        complexity * WEIGHTS["complexity"]
        + test_coverage * WEIGHTS["test_coverage"]
        + duplication * WEIGHTS["duplication"]
        + documentation * WEIGHTS["documentation"]
    )
    return round(composite)
