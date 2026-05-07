# code_scanner/ai_suggestions.py
import anthropic

from code_scanner.issues import Issue

_cache: dict[str, str] = {}


def build_prompt(issue: Issue, source_snippet: str) -> str:
    return (
        f"You are a code refactoring assistant. Analyze this issue and provide a concise "
        f"refactoring suggestion (2-4 sentences, plus an optional short code sketch).\n\n"
        f"File: {issue.file_path}\n"
        f"Function: {issue.function_name or '(module-level)'}\n"
        f"Line: {issue.line_number}\n"
        f"Issue type: {issue.type}\n"
        f"Details: {issue.message}\n\n"
        f"Source code:\n```python\n{source_snippet}\n```\n\n"
        f"Provide a specific, actionable refactoring suggestion."
    )


def _cache_key(issue: Issue) -> str:
    return f"{issue.file_path}:{issue.line_number}:{issue.type}"


def get_suggestion(issue: Issue, source_snippet: str) -> str:
    key = _cache_key(issue)
    if key in _cache:
        return _cache[key]

    prompt = build_prompt(issue, source_snippet)

    try:
        client = anthropic.Anthropic()
        response = client.messages.create(
            model="claude-sonnet-4-6-20250514",
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}],
        )
        suggestion = response.content[0].text
    except Exception:
        suggestion = "AI suggestion unavailable — check ANTHROPIC_API_KEY and network connection."

    _cache[key] = suggestion
    return suggestion
