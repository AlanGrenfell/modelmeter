from __future__ import annotations

import json
from dataclasses import asdict

from scanner.models import ScanReport


def render_report(report: ScanReport, output_format: str = "text") -> str:
    if output_format == "json":
        return json.dumps(asdict(report), indent=2)

    lines: list[str] = []
    lines.append(f"Repository: {report.scanned_repo}")
    lines.append(f"Files scanned: {report.files_scanned}")
    lines.append(f"Detected calls: {len(report.detected_calls)}")
    lines.append(f"Estimated monthly cost: ${report.estimated_total_cost_usd:.4f}")

    if report.detected_calls:
        lines.append("\nDetected calls:")
        for call in report.detected_calls:
            model = call.model or "unknown"
            max_tokens = call.max_tokens if call.max_tokens is not None else "default"
            lines.append(
                f"- {call.file_path} | model={model} | max_tokens={max_tokens} | line='{call.raw_line[:110]}'"
            )

    if report.suggestions:
        lines.append("\nSuggestions:")
        for suggestion in report.suggestions:
            lines.append(f"- [{suggestion.category}] {suggestion.file_path}: {suggestion.message}")

    return "\n".join(lines)
