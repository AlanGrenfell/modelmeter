from __future__ import annotations

import re
from pathlib import Path

from scanner.models import DetectedCall

INVOCATION_RE = re.compile(r"\b(?:[A-Za-z_]\w*\.)*(?:messages|completions)\.create\s*\(", re.IGNORECASE)

MODEL_RE = re.compile(r"model\s*[:=]\s*[\"']([^\"']+)[\"']", re.IGNORECASE)
MAX_TOKENS_RE = re.compile(r"max_tokens\s*[:=]\s*(\d+)", re.IGNORECASE)

SUPPORTED_EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".jsx"}


def _is_non_runtime_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True

    non_runtime_prefixes = ("#", "//", "/*", "*/", "*")
    if stripped.startswith(non_runtime_prefixes):
        return True

    # Skip likely docstring/documentation examples.
    if stripped.startswith(('"""', "'''")):
        return True
    if stripped.startswith(("\"", "'")) and stripped.endswith(("\"", "'")):
        return True

    return False


def detect_anthropic_calls(file_path: str, text: str) -> list[DetectedCall]:
    calls: list[DetectedCall] = []
    path = Path(file_path)
    extension = path.suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        return calls

    language = "python" if extension == ".py" else "javascript"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if _is_non_runtime_line(line):
            continue
        if not INVOCATION_RE.search(line):
            continue

        model_match = MODEL_RE.search(line)
        max_tokens_match = MAX_TOKENS_RE.search(line)

        calls.append(
            DetectedCall(
                file_path=file_path,
                language=language,
                model=model_match.group(1) if model_match else None,
                max_tokens=int(max_tokens_match.group(1)) if max_tokens_match else None,
                input_chars=len(line),
                raw_line=line,
            )
        )

    return calls
