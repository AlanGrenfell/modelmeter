from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, Optional

import yaml

from scanner.cost import Pricing, estimate_total_cost_usd
from scanner.models import ScanReport
from scanner.patterns import detect_anthropic_calls
from scanner.report import render_report
from scanner.source import GitHubRepositorySource, LocalRepositorySource
from scanner.suggestions import build_suggestions


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="modelmeter",
        description="Detect Anthropic/Claude usage and estimate cost.",
        epilog=(
            "Examples:\n"
            "  Local scan:\n"
            "    modelmeter scan local /path/to/repo\n"
            "\n"
            "  Local scan (JSON output):\n"
            "    modelmeter scan local /path/to/repo --format json\n"
            "\n"
            "  Remote scan (GitHub):\n"
            "    modelmeter scan github owner/repo --github-token $GITHUB_TOKEN\n"
            "\n"
            "  Use pricing overrides:\n"
            "    modelmeter --config configs/default_rates.yml scan local /path/to/repo"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        help="Path to YAML pricing overrides",
        default=None,
    )

    subparsers = parser.add_subparsers(dest="command", required=True, title="Commands")
    scan_parser = subparsers.add_parser(
        "scan",
        help="Scan a local or GitHub repository",
        description="Scan repositories for Anthropic usage and estimated cost.",
        epilog=(
            "Examples:\n"
            "  modelmeter scan local /path/to/repo\n"
            "  modelmeter scan local /path/to/repo --exclude docs --exclude examples/generated\n"
            "  modelmeter scan github owner/repo --github-token $GITHUB_TOKEN"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    scan_subparsers = scan_parser.add_subparsers(dest="scan_target", required=True, title="Scan targets")

    local_parser = scan_subparsers.add_parser("local", help="Scan a local path")
    local_parser.add_argument("path", help="Repository path")
    local_parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="PATH",
        help="Additional path to exclude (repeatable)",
    )
    local_parser.add_argument("--format", choices=["text", "json"], default="text")

    github_parser = scan_subparsers.add_parser("github", help="Scan a GitHub repo")
    github_parser.add_argument("repo", help="GitHub repository (owner/repo)")
    github_parser.add_argument("--github-token", default=None, help="GitHub token")
    github_parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="PATH",
        help="Additional path to exclude (repeatable)",
    )
    github_parser.add_argument("--format", choices=["text", "json"], default="text")

    return parser.parse_args()


def load_pricing(config_path: Optional[str]) -> Optional[Dict[str, Pricing]]:
    if not config_path:
        default_cfg = Path(__file__).resolve().parent.parent / "configs" / "default_rates.yml"
        if not default_cfg.exists():
            return None
        config_path = str(default_cfg)

    raw = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    pricing_block = raw.get("pricing", {}) if isinstance(raw, dict) else {}

    pricing: dict[str, Pricing] = {}
    for model, model_pricing in pricing_block.items():
        pricing[model.lower()] = Pricing(
            input_per_million=float(model_pricing["input_per_million"]),
            output_per_million=float(model_pricing["output_per_million"]),
        )

    if "default" not in pricing:
        pricing["default"] = Pricing(input_per_million=3.0, output_per_million=15.0)
    return pricing


def run_scan_local(
    path: str,
    output_format: str,
    pricing: Optional[Dict[str, Pricing]],
    excluded_paths: Optional[list[str]] = None,
) -> str:
    source = LocalRepositorySource(path, excluded_paths=excluded_paths)
    files = source.iter_files()

    calls = []
    for source_file in files:
        calls.extend(detect_anthropic_calls(source_file.path, source_file.content))

    report = ScanReport(
        scanned_repo=str(Path(path).resolve()),
        files_scanned=len(files),
        detected_calls=calls,
        estimated_total_cost_usd=estimate_total_cost_usd(calls, pricing=pricing),
        suggestions=build_suggestions(calls),
    )
    return render_report(report, output_format=output_format)


def run_scan_github(
    repo: str,
    github_token: Optional[str],
    output_format: str,
    pricing: Optional[Dict[str, Pricing]],
    excluded_paths: Optional[list[str]] = None,
) -> str:
    source = GitHubRepositorySource(repo, github_token=github_token, excluded_paths=excluded_paths)
    files = source.iter_files()

    calls = []
    for source_file in files:
        calls.extend(detect_anthropic_calls(source_file.path, source_file.content))

    report = ScanReport(
        scanned_repo=repo,
        files_scanned=len(files),
        detected_calls=calls,
        estimated_total_cost_usd=estimate_total_cost_usd(calls, pricing=pricing),
        suggestions=build_suggestions(calls),
    )
    return render_report(report, output_format=output_format)


def main() -> None:
    args = parse_args()
    pricing = load_pricing(args.config)

    if args.command == "scan" and args.scan_target == "local":
        output = run_scan_local(args.path, args.format, pricing, excluded_paths=args.exclude)
    elif args.command == "scan" and args.scan_target == "github":
        output = run_scan_github(
            args.repo,
            args.github_token,
            args.format,
            pricing,
            excluded_paths=args.exclude,
        )
    else:
        raise ValueError("Unsupported command")

    print(output)


if __name__ == "__main__":
    main()
