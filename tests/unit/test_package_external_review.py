"""package_external_review のユニットテスト."""

from __future__ import annotations

from pathlib import Path

import pytest
from scripts.package_external_review import (
    PROMPT_FILE,
    ProfileConfig,
    _collect_paths,
    _is_forbidden,
    _load_profiles,
    _should_include,
    _working_tree_overlay_paths,
)

PROFILES_PATH = Path(__file__).resolve().parents[2] / "configs" / "review_package_profiles.toml"

CURSOR_TRACKED = [
    ".cursorrules",
    ".cursor/rules/general.mdc",
]


@pytest.fixture
def profiles() -> dict[str, ProfileConfig]:
    return _load_profiles(PROFILES_PATH)


def _profile(profiles: dict[str, ProfileConfig], name: str) -> ProfileConfig:
    return profiles[name]


def test_load_profiles_contains_public_profiles(profiles: dict[str, ProfileConfig]) -> None:
    for name in ("full", "code", "docs", "phase", "perf", "ux"):
        assert name in profiles


def test_full_excludes_artifacts_but_keeps_openapi(profiles: dict[str, ProfileConfig]) -> None:
    tracked = [
        *CURSOR_TRACKED,
        "src/vanguard/main.py",
        "artifacts/analysis/report.md",
        "artifacts/openapi/openapi.json",
        "scripts/output/predictions.csv",
    ]
    paths = _collect_paths(_profile(profiles, "full"), tracked, "HEAD")

    assert "src/vanguard/main.py" in paths
    assert "artifacts/analysis/report.md" not in paths
    assert "artifacts/openapi/openapi.json" in paths
    assert "scripts/output/predictions.csv" not in paths
    assert ".cursor/rules/general.mdc" in paths


def test_standard_deprecated_alias_matches_full(profiles: dict[str, ProfileConfig]) -> None:
    tracked = [
        *CURSOR_TRACKED,
        "src/vanguard/main.py",
        "scripts/mvp_weekly_summary.py",
        "artifacts/openapi/openapi.json",
    ]
    full_paths = _collect_paths(_profile(profiles, "full"), tracked, "HEAD")
    standard_paths = _collect_paths(_profile(profiles, "standard"), tracked, "HEAD")
    assert full_paths == standard_paths


def test_code_excludes_scripts_and_work(profiles: dict[str, ProfileConfig]) -> None:
    tracked = [
        *CURSOR_TRACKED,
        "src/vanguard/main.py",
        "scripts/mvp_weekly_summary.py",
        "docs/plan/active/foo.md",
        "docs/spec/system-design.md",
        "docs/guide/operations-guide.md",
        "docs/guide/docs-sync.md",
    ]
    paths = _collect_paths(_profile(profiles, "code"), tracked, "HEAD")

    assert "src/vanguard/main.py" in paths
    assert "scripts/mvp_weekly_summary.py" not in paths
    assert "docs/plan/active/foo.md" not in paths
    assert "docs/spec/system-design.md" in paths
    assert "docs/guide/operations-guide.md" not in paths
    assert "docs/guide/docs-sync.md" in paths


def test_docs_excludes_source_code(profiles: dict[str, ProfileConfig]) -> None:
    tracked = [
        *CURSOR_TRACKED,
        "src/vanguard/main.py",
        "docs/spec/system-design.md",
        "docs/analysis/evidence/archive/old.md",
        "docs/history/archived-logs.md",
    ]
    paths = _collect_paths(_profile(profiles, "docs"), tracked, "HEAD")

    assert "src/vanguard/main.py" not in paths
    assert "docs/spec/system-design.md" in paths
    assert "docs/analysis/evidence/archive/old.md" not in paths
    assert "docs/history/archived-logs.md" not in paths


DOCTRINE_HTML = "docs/doctrine/vanguard_doctrine_vol3_means.html"


def test_full_includes_doctrine(profiles: dict[str, ProfileConfig]) -> None:
    tracked = [
        *CURSOR_TRACKED,
        DOCTRINE_HTML,
        "src/vanguard/main.py",
    ]
    paths = _collect_paths(_profile(profiles, "full"), tracked, "HEAD")

    assert DOCTRINE_HTML in paths
    assert "src/vanguard/main.py" in paths


def test_code_includes_doctrine(profiles: dict[str, ProfileConfig]) -> None:
    tracked = [
        *CURSOR_TRACKED,
        DOCTRINE_HTML,
        "src/vanguard/main.py",
        "docs/plan/active/foo.md",
    ]
    paths = _collect_paths(_profile(profiles, "code"), tracked, "HEAD")

    assert DOCTRINE_HTML in paths
    assert "src/vanguard/main.py" in paths
    assert "docs/plan/active/foo.md" not in paths


def test_docs_includes_doctrine_but_excludes_other_html(profiles: dict[str, ProfileConfig]) -> None:
    tracked = [
        *CURSOR_TRACKED,
        DOCTRINE_HTML,
        "docs/spec/system-design.md",
        "docs/guide/vol1_backtest_guide.html",
        "docs/overview/vanguard_overview.html",
    ]
    paths = _collect_paths(_profile(profiles, "docs"), tracked, "HEAD")

    assert DOCTRINE_HTML in paths
    assert "docs/spec/system-design.md" in paths
    assert "docs/guide/vol1_backtest_guide.html" not in paths
    assert "docs/overview/vanguard_overview.html" not in paths


def test_phase_includes_materials(profiles: dict[str, ProfileConfig]) -> None:
    tracked = [
        *CURSOR_TRACKED,
        DOCTRINE_HTML,
        "src/vanguard/main.py",
        "docs/guide/backtest_reporting_guide.md",
        "docs/guide/execution-backlog.md",
    ]
    paths = _collect_paths(_profile(profiles, "phase"), tracked, "HEAD")

    assert DOCTRINE_HTML in paths
    assert "src/vanguard/main.py" not in paths
    assert "docs/guide/backtest_reporting_guide.md" not in paths
    assert "docs/guide/execution-backlog.md" in paths


def test_perf_includes_gate_sources_and_excludes_frontend(profiles: dict[str, ProfileConfig]) -> None:
    tracked = [
        *CURSOR_TRACKED,
        "src/vanguard/analysis/live_portfolio_gates.py",
        "src/vanguard/services/prediction_service.py",
        "frontend/src/app/page.tsx",
        "artifacts/monitoring/mvp_weekly/status.json",
        "artifacts/monitoring/mvp_weekly/huge.csv",
    ]
    paths = _collect_paths(_profile(profiles, "perf"), tracked, "HEAD")

    assert "src/vanguard/analysis/live_portfolio_gates.py" in paths
    assert "src/vanguard/services/prediction_service.py" not in paths
    assert "frontend/src/app/page.tsx" not in paths
    assert "artifacts/monitoring/mvp_weekly/status.json" in paths
    assert "artifacts/monitoring/mvp_weekly/huge.csv" not in paths


def test_ux_includes_frontend_only(profiles: dict[str, ProfileConfig]) -> None:
    tracked = [
        *CURSOR_TRACKED,
        "frontend/src/app/page.tsx",
        "src/vanguard/main.py",
        "docs/spec/webui-guide.md",
        "docs/spec/system-design.md",
    ]
    paths = _collect_paths(_profile(profiles, "ux"), tracked, "HEAD")

    assert "frontend/src/app/page.tsx" in paths
    assert "src/vanguard/main.py" not in paths
    assert "docs/spec/webui-guide.md" in paths
    assert "docs/spec/system-design.md" not in paths


def test_raw_git_includes_tracked_artifacts(profiles: dict[str, ProfileConfig]) -> None:
    tracked = [
        "artifacts/analysis/report.md",
        ".cursor/rules/general.mdc",
        ".cursorrules",
        "scripts/output/predictions.csv",
    ]
    paths = _collect_paths(_profile(profiles, "raw-git"), tracked, "HEAD")

    assert "artifacts/analysis/report.md" in paths
    assert "scripts/output/predictions.csv" not in paths


def test_collect_paths_raises_when_cursor_rules_missing(profiles: dict[str, ProfileConfig]) -> None:
    tracked = ["src/vanguard/main.py"]

    with pytest.raises(RuntimeError, match="必須パスがプロファイル"):
        _collect_paths(_profile(profiles, "full"), tracked, "HEAD")


def test_is_forbidden_detects_env_and_predictions() -> None:
    assert _is_forbidden(".env") is True
    assert _is_forbidden("var/predictions/foo.json") is True
    assert _is_forbidden("src/vanguard/main.py") is False


def test_exclude_glob_blocks_csv(profiles: dict[str, ProfileConfig]) -> None:
    profile = _profile(profiles, "code")
    assert _should_include("scripts/foo.csv", profile, "HEAD", {}) is False
    assert _should_include("src/vanguard/main.py", profile, "HEAD", {}) is True


def test_working_tree_overlay_includes_untracked_prompt(profiles: dict[str, ProfileConfig]) -> None:
    profile = _profile(profiles, "code")
    tracked = [
        "src/vanguard/main.py",
        ".cursorrules",
        ".cursor/rules/general.mdc",
    ]
    selected = _collect_paths(profile, tracked, "HEAD")
    overlay = _working_tree_overlay_paths(profile, tracked, selected)
    assert PROMPT_FILE in overlay
    assert PROMPT_FILE not in selected
