# code_scanner/ai_suggestions.py
import os

from code_scanner.issues import Issue

_SUGGESTIONS = {
    "complexity": (
        "Consider breaking this function into smaller, single-purpose helpers. "
        "Extract nested logic into well-named functions to reduce cyclomatic "
        "complexity and improve readability."
    ),
    "documentation": (
        "Add a concise docstring explaining what this does, its parameters, "
        "and return value. Even one sentence helps future readers."
    ),
    "test_coverage": (
        "Create a test file with cases covering the happy path and key edge "
        "cases. Focus on inputs that exercise branching logic."
    ),
    "duplication": (
        "Extract the duplicated logic into a shared helper function and call "
        "it from both locations. This reduces maintenance burden and risk of "
        "the copies drifting apart."
    ),
}

_DEFAULT_SUGGESTION = (
    "Review this section for opportunities to simplify, extract helpers, "
    "or add clarifying names."
)


def get_suggestion(issue: Issue, source_snippet: str) -> str:
    func = issue.function_name or "this code"
    base = _SUGGESTIONS.get(issue.type, _DEFAULT_SUGGESTION)

    if issue.function_name:
        return f"`{issue.function_name}`: {base}"
    return base
