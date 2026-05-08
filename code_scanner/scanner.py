# code_scanner/scanner.py
from pathlib import Path

from code_scanner.discovery import discover_files
from code_scanner.issues import Issue
from code_scanner.analyzers.complexity import analyze_complexity
from code_scanner.analyzers.test_coverage import analyze_test_coverage
from code_scanner.analyzers.duplication import analyze_duplication
from code_scanner.analyzers.documentation import analyze_documentation
from code_scanner.scoring import compute_composite

ALL_ANALYZERS = ["complexity", "test_coverage", "duplication", "documentation"]


def run_selected(path: str, analyzers: list[str]) -> dict:
    root = Path(path).resolve()
    file_set = discover_files(root)

    if not file_set.source_files and not file_set.test_files:
        return {}

    results = {
        "source_count": len(file_set.source_files),
        "test_count": len(file_set.test_files),
    }

    if "complexity" in analyzers:
        results["complexity"] = analyze_complexity(file_set.source_files)
    if "test_coverage" in analyzers:
        results["test_coverage"] = analyze_test_coverage(
            source_count=len(file_set.source_files),
            test_count=len(file_set.test_files),
            source_files=file_set.source_files,
            test_files=file_set.test_files,
        )
    if "duplication" in analyzers:
        results["duplication"] = analyze_duplication(file_set.all_files)
    if "documentation" in analyzers:
        results["documentation"] = analyze_documentation(file_set.source_files)

    if all(k in results for k in ALL_ANALYZERS):
        results["composite"] = compute_composite(
            complexity=results["complexity"].score,
            test_coverage=results["test_coverage"].score,
            duplication=results["duplication"].score,
            documentation=results["documentation"].score,
        )

    all_issues: list[Issue] = []
    if "complexity" in results:
        all_issues.extend(results["complexity"].issues)
    if "documentation" in results:
        all_issues.extend(results["documentation"].issues)
    if "test_coverage" in results:
        all_issues.extend(results["test_coverage"].issues)
    if "duplication" in results:
        for block in results["duplication"].blocks:
            for filepath, start, end in block.locations:
                resolved = filepath
                if "/" not in filepath and not filepath.endswith(".py"):
                    candidate = Path(filepath.replace(".", "/") + ".py")
                    if candidate.exists():
                        resolved = str(candidate)
                all_issues.append(Issue(
                    type="duplication",
                    file_path=resolved,
                    function_name=None,
                    line_number=start,
                    severity="medium" if block.line_count > 10 else "low",
                    message=f"Duplicated block ({block.line_count} lines)",
                    metrics={"line_count": block.line_count, "start": start, "end": end},
                ))
    for issue in all_issues:
        p = Path(issue.file_path)
        if p.is_absolute():
            try:
                issue.file_path = str(p.relative_to(root))
            except ValueError:
                pass

    results["issues"] = all_issues

    return results


def run(path: str) -> None:
    results = run_selected(path, ALL_ANALYZERS)

    if not results:
        print("No Python files found.")
        return

    _print_report(
        source_count=results["source_count"],
        test_count=results["test_count"],
        complexity=results["complexity"],
        test_coverage=results["test_coverage"],
        duplication=results["duplication"],
        documentation=results["documentation"],
        composite=results["composite"],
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
