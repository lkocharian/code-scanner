# code_scanner/analyzers/duplication.py
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
import re


@dataclass
class DuplicateBlock:
    line_count: int
    locations: list[tuple[str, int, int]]  # (file_path, start_line, end_line)


@dataclass
class DuplicationResult:
    score: int
    duplication_ratio: float
    duplicated_lines: int
    total_lines: int
    blocks: list[DuplicateBlock]


def _score_duplication(ratio_percent: float) -> float:
    bands = [(0, 100), (5, 80), (10, 60), (20, 40), (30, 20), (40, 0)]
    if ratio_percent <= bands[0][0]:
        return 100.0
    for i in range(len(bands) - 1):
        low_val, low_score = bands[i]
        high_val, high_score = bands[i + 1]
        if ratio_percent <= high_val:
            ratio = (ratio_percent - low_val) / (high_val - low_val)
            return low_score - ratio * (low_score - high_score)
    return 0.0


def _parse_pylint_output(output: str) -> list[DuplicateBlock]:
    blocks: list[DuplicateBlock] = []
    current_locations: list[tuple[str, int, int]] = []
    current_line_count = 0

    for line in output.splitlines():
        # Match location lines like ==a:[1:21] or ==a.py:[1:21]
        match = re.match(r"^==(\S+):\[(\d+):(\d+)\]$", line.strip())
        if match:
            filepath = match.group(1)
            start_line = int(match.group(2))
            end_line = int(match.group(3))
            line_count = end_line - start_line + 1
            if current_line_count == 0:
                current_line_count = line_count
            current_locations.append((filepath, start_line, end_line))
        else:
            # Check for header like "Similar lines in 2 files"
            header = re.match(r"^Similar lines in \d+ files$", line.strip())
            if header:
                if current_locations and current_line_count > 0:
                    blocks.append(DuplicateBlock(
                        line_count=current_line_count,
                        locations=current_locations,
                    ))
                current_locations = []
                current_line_count = 0

    if current_locations and current_line_count > 0:
        blocks.append(DuplicateBlock(
            line_count=current_line_count,
            locations=current_locations,
        ))

    return blocks


def _count_total_lines(files: list[Path]) -> int:
    total = 0
    for path in files:
        try:
            total += len(path.read_text().splitlines())
        except OSError:
            continue
    return total


def analyze_duplication(files: list[Path], min_lines: int = 4) -> DuplicationResult:
    if not files:
        return DuplicationResult(
            score=100, duplication_ratio=0.0, duplicated_lines=0, total_lines=0, blocks=[]
        )

    total_lines = _count_total_lines(files)
    if total_lines == 0:
        return DuplicationResult(
            score=100, duplication_ratio=0.0, duplicated_lines=0, total_lines=0, blocks=[]
        )

    file_args = [str(f) for f in files]
    result = subprocess.run(
        [
            sys.executable, "-m", "pylint",
            "--disable=all",
            "--enable=duplicate-code",
            f"--min-similarity-lines={min_lines}",
            *file_args,
        ],
        capture_output=True,
        text=True,
    )

    blocks = _parse_pylint_output(result.stdout + result.stderr)

    duplicated_lines = 0
    for block in blocks:
        duplicated_lines += block.line_count * (len(block.locations) - 1)

    ratio = (duplicated_lines / total_lines) * 100
    score = round(_score_duplication(ratio))

    return DuplicationResult(
        score=score,
        duplication_ratio=round(ratio, 1),
        duplicated_lines=duplicated_lines,
        total_lines=total_lines,
        blocks=blocks,
    )
