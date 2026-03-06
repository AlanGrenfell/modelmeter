from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

from scanner.models import DetectedCall


@dataclass
class Pricing:
    input_per_million: float
    output_per_million: float


DEFAULT_PRICING: dict[str, Pricing] = {
    "claude-3-5-sonnet": Pricing(input_per_million=3.0, output_per_million=15.0),
    "claude-3-7-sonnet": Pricing(input_per_million=3.0, output_per_million=15.0),
    "claude-3-opus": Pricing(input_per_million=15.0, output_per_million=75.0),
    "default": Pricing(input_per_million=3.0, output_per_million=15.0),
}


def estimate_tokens_from_chars(char_count: int) -> int:
    # Fast heuristic: about 4 characters per token for English-like text.
    return max(1, char_count // 4)


def estimate_call_cost_usd(call: DetectedCall, pricing: Optional[Dict[str, Pricing]] = None) -> float:
    price_table = pricing or DEFAULT_PRICING
    model_key = (call.model or "default").lower()

    matched_pricing = None
    for known_model, known_pricing in price_table.items():
        if known_model in model_key:
            matched_pricing = known_pricing
            break
    if matched_pricing is None:
        matched_pricing = price_table["default"]

    input_tokens = estimate_tokens_from_chars(call.input_chars)
    output_tokens = call.max_tokens or 512

    input_cost = (input_tokens / 1_000_000) * matched_pricing.input_per_million
    output_cost = (output_tokens / 1_000_000) * matched_pricing.output_per_million
    return input_cost + output_cost


def estimate_total_cost_usd(calls: list[DetectedCall], pricing: Optional[Dict[str, Pricing]] = None) -> float:
    return sum(estimate_call_cost_usd(call, pricing=pricing) for call in calls)
