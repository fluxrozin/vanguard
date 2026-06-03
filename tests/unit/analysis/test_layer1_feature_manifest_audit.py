"""layer1_feature_manifest_audit / odds source manifest のテスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.layer1_feature_manifest_audit import (
    DEFAULT_BASELINE_CONFIG_BY_WINDOW,
    build_layer1_feature_manifest_audit_artifact,
    build_layer1_window_manifest,
)
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN, build_t6_odds_source_manifest
from vanguard.analysis.phase_e_t6 import build_t6_oof_compliance_artifact


def test_layer1_manifest_shows_odds_features_for_v55_baseline() -> None:
    path = DEFAULT_BASELINE_CONFIG_BY_WINDOW["2023_2024"]
    row = build_layer1_window_manifest(window="2023_2024", config_path=path)
    assert row["include_odds"] is True
    assert row["uses_odds_features"] is True
    assert row["uses_popularity_features"] is True
    assert "log_odds" in row["odds_feature_columns"]
    assert "popularity" in row["popularity_feature_columns"]
    assert row["legacy_odds_derived_features_present"] is True


def test_layer1_audit_requires_e1b_full() -> None:
    artifact = build_layer1_feature_manifest_audit_artifact()
    assert artifact["e1b_full_required"] is True
    assert "conditional_pass" in artifact["e1_short_future_info_rationale"]


def test_t6_odds_source_manifest_declares_pre_race_columns() -> None:
    manifest = build_t6_odds_source_manifest()
    assert manifest["purchase_odds_source"] == PRE_RACE_ODDS_T6_COLUMN
    assert manifest["filter_odds_source"] == PRE_RACE_ODDS_T6_COLUMN
    assert manifest["ev_band_filter_source"] == PRE_RACE_ODDS_T6_COLUMN
    assert manifest["eri_source"] == PRE_RACE_ODDS_T6_COLUMN
    assert manifest["legacy_odds_fallback_used"] is False


def test_compliance_artifact_includes_odds_source_manifest(tmp_path) -> None:
    from tests.unit.analysis.test_phase_e_t6 import _write_t6_oof

    path = tmp_path / "oof.csv"
    _write_t6_oof(path)
    artifact = build_t6_oof_compliance_artifact(
        window_to_path={"2023_2024": path},
        layer1_feature_manifest_json=Path("artifacts/monitoring/layer1_feature_manifest_audit_20260602.json"),
    )
    assert artifact["odds_source_manifest"]["purchase_odds_source"] == PRE_RACE_ODDS_T6_COLUMN
    assert artifact["layer1_feature_manifest_json"].endswith("layer1_feature_manifest_audit_20260602.json")
    source_checks = [row for row in artifact["checks"] if row["check_id"].startswith("odds_source_")]
    assert source_checks
    assert all(row["passed"] for row in source_checks)
