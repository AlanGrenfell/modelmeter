# AI Cost Scanner

A CLI tool that scans repositories for Anthropic/Claude API usage, estimates likely costs using heuristics, and suggests optimizations.

## Features

- Scan local directories recursively.
- Scan GitHub repositories through the GitHub Contents API.
- Detect common Anthropic Python/JS usage patterns.
- Estimate costs using configurable token pricing.
- Suggest practical optimizations across code, config, and architecture.

## Quick start

```bash
cd /Users/alangrenfell/projects/ai-cost-scanner
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Scan a local repo:

```bash
modelmeter scan local /path/to/repo
```

Scan a GitHub repo:

```bash
modelmeter scan github owner/repo --github-token "$GITHUB_TOKEN"
```

Use JSON output:

```bash
modelmeter scan local /path/to/repo --format json
```

## Notes

- Cost estimation is heuristic and based on static analysis.
- Default rates are in `configs/default_rates.yml`.
- Override rates or defaults via `--config`.
