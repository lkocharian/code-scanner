from dataclasses import dataclass, field


@dataclass
class Issue:
    type: str  # "complexity", "documentation", "duplication", "test_coverage"
    file_path: str
    function_name: str | None
    line_number: int
    severity: str  # "high", "medium", "low"
    message: str
    metrics: dict = field(default_factory=dict)
