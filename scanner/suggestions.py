from __future__ import annotations

from scanner.models import DetectedCall, Suggestion


def build_suggestions(calls: list[DetectedCall]) -> list[Suggestion]:
    suggestions: list[Suggestion] = []

    for call in calls:
        if call.max_tokens and call.max_tokens > 2048:
            suggestions.append(
                Suggestion(
                    file_path=call.file_path,
                    category="code-pattern",
                    message="High max_tokens detected; cap output size or use task-specific limits.",
                )
            )

        model = (call.model or "").lower()
        if "opus" in model:
            suggestions.append(
                Suggestion(
                    file_path=call.file_path,
                    category="library-config",
                    message="Opus model usage can be expensive; evaluate Sonnet/Haiku for non-critical paths.",
                )
            )

        if "messages.create" in call.raw_line or "completions.create" in call.raw_line:
            suggestions.append(
                Suggestion(
                    file_path=call.file_path,
                    category="architecture",
                    message="Consider request batching or response caching for repeated prompts.",
                )
            )

    return _dedupe(suggestions)


def _dedupe(suggestions: list[Suggestion]) -> list[Suggestion]:
    seen: set[tuple[str, str, str]] = set()
    deduped: list[Suggestion] = []
    for suggestion in suggestions:
        key = (suggestion.file_path, suggestion.category, suggestion.message)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(suggestion)
    return deduped
