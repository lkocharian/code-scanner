# code_scanner/scanner.py
from pathlib import Path

from code_scanner.discovery import discover_files
from code_scanner.analyzers.complexity import analyze_complexity
from code_scanner.analyzers.test_coverage import analyze_test_coverage
from code_scanner.analyzers.duplication import analyze_duplication
from code_scanner.analyzers.documentation import analyze_documentation
from code_scanner.scoring import compute_composite


def run(path: str) -> None:
    root = Path(path).resolve()
    file_set = discover_files(root)

    if not file_set.source_files and not file_set.test_files:
        print("No Python files found.")
        return

    complexity_result = analyze_complexity(file_set.source_files)
    test_result = analyze_test_coverage(
        source_count=len(file_set.source_files),
        test_count=len(file_set.test_files),
    )
    duplication_result = analyze_duplication(file_set.all_files)
    documentation_result = analyze_documentation(file_set.source_files)

    composite = compute_composite(
        complexity=complexity_result.score,
        test_coverage=test_result.score,
        duplication=duplication_result.score,
        documentation=documentation_result.score,
    )

    _print_report(
        source_count=len(file_set.source_files),
        test_count=len(file_set.test_files),
        complexity=complexity_result,
        test_coverage=test_result,
        duplication=duplication_result,
        documentation=documentation_result,
        composite=composite,
    )


def _print_report(
    source_count,
    test_count,
    complexity,
    test_coverage,
    duplication,
    documentation,
    composite,
) -> None:
    print("Code Quality Report")
    print("=" * 50)
    print(f"\nFiles scanned: {source_count} source, {test_count} test\n")

    print(f"  Code Complexity ............ {complexity.score}/100 (weight: 35%)")
    print(f"    Avg cyclomatic complexity: {complexity.avg_cyclomatic}")
    print(f"    Avg max nesting depth: {complexity.avg_nesting_depth}")
    print()

    print(f"  Test Coverage .............. {test_coverage.score}/100 (weight: 30%)")
    print(f"    Test file ratio: {test_coverage.ratio} ({test_coverage.test_count} test / {test_coverage.source_count} source)")
    print()

    print(f"  Code Duplication ........... {duplication.score}/100 (weight: 20%)")
    print(f"    Duplication ratio: {duplication.duplication_ratio}% ({duplication.duplicated_lines} / {duplication.total_lines} lines)")
    print()

    print(f"  Documentation Coverage ..... {documentation.score}/100 (weight: 15%)")
    print(f"    Documented: {documentation.documented_count} / {documentation.total_count} items ({documentation.coverage_ratio * 100:.1f}%)")
    print()

    print("-" * 50)
    print(f"  COMPOSITE SCORE            {composite}/100")


def run_duplicates(path: str) -> None:
    root = Path(path).resolve()
    file_set = discover_files(root)

    if not file_set.all_files:
        print("No Python files found.")
        return

    result = analyze_duplication(file_set.all_files)

    print("Code Duplication — Detailed Report")
    print("=" * 50)
    print()
    print(f"Duplication ratio: {result.duplication_ratio}% ({result.duplicated_lines} / {result.total_lines} lines)")

    if not result.blocks:
        print("\nNo duplicated blocks found.")
        return

    print(f"Duplicated blocks: {len(result.blocks)}")
    print()

    for i, block in enumerate(result.blocks, 1):
        print(f"  Block {i} ({block.line_count} lines):")
        for filepath, start, end in block.locations:
            print(f"    {filepath}:{start}-{end}")
        print()
