"""package_external_review のユニットテスト."""

from __future__ import annotations

import pytest
from scripts.package_external_review import _collect_paths, _is_forbidden


def test_collect_paths_slim_excludes_artifacts_but_keeps_cursor_rules() -> None:
    tracked = [
        "src/vanguard/main.py",
        "artifacts/analysis/report.md",
        ".cursor/rules/general.mdc",
        ".cursorrules",
    ]

    paths = _collect_paths("slim", tracked)

    assert "artifacts/analysis/report.md" not in paths
    assert ".cursor/rules/general.mdc" in paths
    assert ".cursorrules" in paths


def test_collect_paths_full_includes_artifacts_and_cursor_rules() -> None:
    tracked = [
        "artifacts/analysis/report.md",
        ".cursor/rules/general.mdc",
        ".cursorrules",
    ]

    paths = _collect_paths("full", tracked)

    assert "artifacts/analysis/report.md" in paths
    assert ".cursor/rules/general.mdc" in paths
    assert ".cursorrules" in paths


def test_collect_paths_raises_when_cursor_rules_missing() -> None:
    tracked = ["src/vanguard/main.py"]

    with pytest.raises(RuntimeError, match="必須パスが Git 追跡に存在しない"):
        _collect_paths("slim", tracked)


def test_is_forbidden_detects_env_and_predictions() -> None:
    assert _is_forbidden(".env") is True
    assert _is_forbidden("var/predictions/foo.json") is True
    assert _is_forbidden("src/vanguard/main.py") is False
