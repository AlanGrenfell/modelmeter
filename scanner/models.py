from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class DetectedCall:
    file_path: str
    language: str
    model: Optional[str]
    max_tokens: Optional[int]
    input_chars: int
    raw_line: str


@dataclass
class Suggestion:
    file_path: str
    message: str
    category: str


@dataclass
class ScanReport:
    scanned_repo: str
    files_scanned: int
    detected_calls: list[DetectedCall] = field(default_factory=list)
    estimated_total_cost_usd: float = 0.0
    suggestions: list[Suggestion] = field(default_factory=list)
