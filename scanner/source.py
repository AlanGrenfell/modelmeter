from __future__ import annotations

import base64
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import requests


@dataclass
class SourceFile:
    path: str
    content: str


IGNORED_PATH_PARTS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    ".venv",
    "venv",
    "env",
    "dist",
    "build",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".nox",
    ".eggs",
    "htmlcov",
    "coverage",
    "doc",
    "docs",
    "example",
    "examples",
    "cookbook",
    "tutorial",
    "tutorials",
    "sample",
    "samples",
    "benchmark",
    "benchmarks",
    "site",
    ".next",
    "test",
    "tests",
    "testing",
    "__tests__",
}

IGNORED_FILE_NAMES = {
    ".coverage",
    ".DS_Store",
}

IGNORED_FILE_PATTERNS = (
    re.compile(r".+\.min\.js$", re.IGNORECASE),
    re.compile(r".+\.bundle\.js$", re.IGNORECASE),
    re.compile(r".+\.chunk\.js$", re.IGNORECASE),
    re.compile(r"^[a-f0-9]{12,}\.js$", re.IGNORECASE),
)


def _should_ignore_file_name(file_name: str) -> bool:
    if file_name in IGNORED_FILE_NAMES:
        return True
    return any(pattern.match(file_name) for pattern in IGNORED_FILE_PATTERNS)


def _should_ignore_parts(parts: tuple[str, ...]) -> bool:
    if any(part in IGNORED_PATH_PARTS for part in parts):
        return True
    return bool(parts and _should_ignore_file_name(parts[-1]))


def _normalize_path_parts(path: str) -> tuple[str, ...]:
    cleaned = path.replace("\\", "/")
    return tuple(part for part in cleaned.split("/") if part)


def _matches_excluded_sequence(parts: tuple[str, ...], excluded_parts: tuple[str, ...]) -> bool:
    if not excluded_parts:
        return False
    if len(excluded_parts) > len(parts):
        return False
    lowered_parts = tuple(part.lower() for part in parts)
    lowered_excluded = tuple(part.lower() for part in excluded_parts)
    width = len(lowered_excluded)
    return any(lowered_parts[idx : idx + width] == lowered_excluded for idx in range(len(lowered_parts) - width + 1))


class LocalRepositorySource:
    def __init__(self, root_path: str, excluded_paths: Optional[list[str]] = None) -> None:
        self.root_path = Path(root_path).expanduser().resolve()
        self._excluded_parts = [
            _normalize_path_parts(value)
            for value in (excluded_paths or [])
            if value and value.strip()
        ]

    def iter_files(self) -> list[SourceFile]:
        files: list[SourceFile] = []
        for path in self.root_path.rglob("*"):
            if not path.is_file():
                continue
            if self._is_ignored(path):
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            files.append(SourceFile(path=str(path.relative_to(self.root_path)), content=text))
        return files

    def _is_ignored(self, path: Path) -> bool:
        if _should_ignore_parts(path.parts):
            return True
        rel_parts = tuple(path.relative_to(self.root_path).parts)
        return any(_matches_excluded_sequence(rel_parts, excluded) for excluded in self._excluded_parts)


class GitHubRepositorySource:
    def __init__(self, repo_slug: str, github_token: Optional[str] = None, excluded_paths: Optional[list[str]] = None) -> None:
        if "/" not in repo_slug:
            raise ValueError("repo_slug must be in owner/repo format")
        self.repo_slug = repo_slug
        self.github_token = github_token or os.getenv("GITHUB_TOKEN")
        self._excluded_parts = [
            _normalize_path_parts(value)
            for value in (excluded_paths or [])
            if value and value.strip()
        ]
        self.session = requests.Session()
        if self.github_token:
            self.session.headers.update({"Authorization": f"Bearer {self.github_token}"})
        self.session.headers.update({"Accept": "application/vnd.github+json"})

    def iter_files(self) -> list[SourceFile]:
        return self._walk_path("")

    def _walk_path(self, current_path: str) -> list[SourceFile]:
        url = f"https://api.github.com/repos/{self.repo_slug}/contents/{current_path}"
        response = self.session.get(url, timeout=20)
        response.raise_for_status()
        data = response.json()

        files: list[SourceFile] = []
        if isinstance(data, dict) and data.get("type") == "file":
            text = self._decode_content(data)
            if text is not None:
                files.append(SourceFile(path=data["path"], content=text))
            return files

        for item in data:
            item_type = item.get("type")
            item_path = item.get("path", "")
            if self._is_ignored(item_path):
                continue
            if item_type == "dir":
                files.extend(self._walk_path(item_path))
            elif item_type == "file":
                text = self._fetch_file_content(item_path)
                if text is not None:
                    files.append(SourceFile(path=item_path, content=text))

        return files

    def _fetch_file_content(self, path: str) -> Optional[str]:
        url = f"https://api.github.com/repos/{self.repo_slug}/contents/{path}"
        response = self.session.get(url, timeout=20)
        response.raise_for_status()
        data = response.json()
        return self._decode_content(data)

    @staticmethod
    def _decode_content(data: dict) -> Optional[str]:
        encoded = data.get("content")
        if not encoded:
            return None
        try:
            decoded = base64.b64decode(encoded)
            return decoded.decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            return None

    def _is_ignored(self, path: str) -> bool:
        parts = _normalize_path_parts(path)
        if _should_ignore_parts(parts):
            return True
        return any(_matches_excluded_sequence(parts, excluded) for excluded in self._excluded_parts)
