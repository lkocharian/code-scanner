# code_scanner/analyzers/complexity.py
import ast
from dataclasses import dataclass, field
from pathlib import Path

from code_scanner.issues import Issue


@dataclass
class ComplexityResult:
    score: int
    avg_cyclomatic: float
    avg_nesting_depth: float
    issues: list[Issue] = field(default_factory=list)


def _cyclomatic_complexity(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    complexity = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.With)):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            complexity += len(child.values) - 1
        elif isinstance(child, ast.Assert):
            complexity += 1
        elif isinstance(child, ast.IfExp):
            complexity += 1
    return complexity


def _max_nesting_depth(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    def _walk_depth(node: ast.AST, current_depth: int) -> int:
        max_depth = current_depth
        nesting_nodes = (ast.If, ast.For, ast.While, ast.With, ast.Try, ast.ExceptHandler)
        for child in ast.iter_child_nodes(node):
            if isinstance(child, nesting_nodes):
                child_depth = _walk_depth(child, current_depth + 1)
                max_depth = max(max_depth, child_depth)
            else:
                child_depth = _walk_depth(child, current_depth)
                max_depth = max(max_depth, child_depth)
        return max_depth

    return _walk_depth(node, 0)


def _score_cyclomatic(avg: float) -> float:
    bands = [(5, 100), (10, 80), (15, 60), (20, 40), (30, 20)]
    if avg <= bands[0][0]:
        return 100.0
    for i in range(len(bands) - 1):
        low_val, low_score = bands[i]
        high_val, high_score = bands[i + 1]
        if avg <= high_val:
            ratio = (avg - low_val) / (high_val - low_val)
            return low_score - ratio * (low_score - high_score)
    return 0.0


def _score_nesting(avg: float) -> float:
    bands = [(2, 100), (3, 80), (4, 60), (5, 40), (6, 20)]
    if avg <= bands[0][0]:
        return 100.0
    for i in range(len(bands) - 1):
        low_val, low_score = bands[i]
        high_val, high_score = bands[i + 1]
        if avg <= high_val:
            ratio = (avg - low_val) / (high_val - low_val)
            return low_score - ratio * (low_score - high_score)
    return 0.0


def analyze_complexity(files: list[Path]) -> ComplexityResult:
    if not files:
        return ComplexityResult(score=100, avg_cyclomatic=0.0, avg_nesting_depth=0.0, issues=[])

    all_cyclomatic: list[int] = []
    all_nesting: list[int] = []
    issues: list[Issue] = []

    for path in files:
        try:
            tree = ast.parse(path.read_text())
        except SyntaxError:
            continue

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                cc = _cyclomatic_complexity(node)
                nd = _max_nesting_depth(node)
                all_cyclomatic.append(cc)
                all_nesting.append(nd)

                if cc > 10 or nd > 3:
                    severity = "high" if cc > 15 or nd > 5 else "medium"
                    issues.append(Issue(
                        type="complexity",
                        file_path=str(path),
                        function_name=node.name,
                        line_number=node.lineno,
                        severity=severity,
                        message=f"Cyclomatic complexity {cc}, nesting depth {nd}",
                        metrics={"cyclomatic": cc, "nesting_depth": nd},
                    ))

    if not all_cyclomatic:
        return ComplexityResult(score=100, avg_cyclomatic=0.0, avg_nesting_depth=0.0, issues=[])

    avg_cc = sum(all_cyclomatic) / len(all_cyclomatic)
    avg_nd = sum(all_nesting) / len(all_nesting)

    cyclomatic_score = _score_cyclomatic(avg_cc)
    nesting_score = _score_nesting(avg_nd)
    combined = cyclomatic_score * 0.6 + nesting_score * 0.4

    return ComplexityResult(
        score=round(combined),
        avg_cyclomatic=round(avg_cc, 1),
        avg_nesting_depth=round(avg_nd, 1),
        issues=issues,
    )
