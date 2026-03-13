from pathlib import Path

from scanner.source import GitHubRepositorySource, LocalRepositorySource


def test_local_source_ignores_common_test_and_build_paths():
    source = LocalRepositorySource("/repo")
    assert source._is_ignored(Path("/repo/tests/test_api.py"))
    assert source._is_ignored(Path("/repo/testing/integration.py"))
    assert source._is_ignored(Path("/repo/docs/guide.md"))
    assert source._is_ignored(Path("/repo/examples/demo.py"))
    assert source._is_ignored(Path("/repo/.venv/lib/python/site.py"))
    assert source._is_ignored(Path("/repo/build/output.txt"))
    assert source._is_ignored(Path("/repo/__pycache__/module.pyc"))
    assert source._is_ignored(Path("/repo/site/assets/app.min.js"))
    assert source._is_ignored(Path("/repo/web/ab12cd34ef56.js"))


def test_local_source_keeps_normal_source_paths():
    source = LocalRepositorySource("/repo")
    assert not source._is_ignored(Path("/repo/scanner/cli.py"))
    assert not source._is_ignored(Path("/repo/src/service/main.ts"))


def test_local_source_honors_user_defined_excluded_paths():
    source = LocalRepositorySource("/repo", excluded_paths=["docs", "src/generated"])
    assert source._is_ignored(Path("/repo/docs/index.md"))
    assert source._is_ignored(Path("/repo/src/generated/client.py"))
    assert not source._is_ignored(Path("/repo/src/core/service.py"))


def test_github_source_ignores_common_test_and_build_paths():
    source = GitHubRepositorySource("owner/repo")
    assert source._is_ignored("tests/test_api.py")
    assert source._is_ignored("testing/test_api.py")
    assert source._is_ignored("docs/guide.md")
    assert source._is_ignored("tutorials/quickstart.md")
    assert source._is_ignored(".venv/lib/python/site.py")
    assert source._is_ignored("dist/bundle.js")
    assert source._is_ignored("scanner/__pycache__/patterns.pyc")
    assert source._is_ignored("ui/static/app.bundle.js")
    assert source._is_ignored("ui/static/1234abcd5678ef00.js")


def test_github_source_keeps_normal_source_paths():
    source = GitHubRepositorySource("owner/repo")
    assert not source._is_ignored("scanner/cli.py")
    assert not source._is_ignored("src/features/cost.ts")


def test_github_source_honors_user_defined_excluded_paths():
    source = GitHubRepositorySource("owner/repo", excluded_paths=["docs", "src/generated"])
    assert source._is_ignored("docs/index.md")
    assert source._is_ignored("src/generated/client.py")
    assert not source._is_ignored("src/core/service.py")
