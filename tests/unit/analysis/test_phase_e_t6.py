"""Phase E t6 契約・差分・監査パスのテスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.oof_odds_contract import (
    LEGACY_ODDS_COLUMN,
    PRE_RACE_ODDS_T6_COLUMN,
    SETTLEMENT_ODDS_COLUMN,
    apply_t6_snapshot_to_predictions,
    select_t6_oof_output_columns,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import _load_oof_predictions
from vanguard.analysis.phase_e_t6 import build_t6_oof_compliance_artifact, verify_t6_oof_file
from vanguard.analysis.standard_v31_design_audit import build_standard_v31_design_audit_artifact


def _sample_predictions() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2"],
            "horse_number": [1, 2, 1],
            "race_date": ["2024-01-01", "2024-01-01", "2024-01-02"],
            "pred_proba": [0.4, 0.3, 0.5],
            "target_win": [1, 0, 0],
            "target_show": [1, 1, 0],
            "odds": [2.0, 8.0, 5.0],
            "popularity": [1, 2, 1],
            "post_final_position": [1, 2, 3],
            "win_payout": [200, 0, 0],
            "place_payout": [120, 110, 0],
        }
    )


def _snapshot_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2"],
            "horse_number": [1, 2, 1],
            "odds_snapshot": [2.5, 9.0, 4.8],
        }
    )


def _write_t6_oof(path) -> None:
    t6_df, _ = apply_t6_snapshot_to_predictions(
        _sample_predictions(),
        snapshot_df=_snapshot_df(),
        strict=False,
    )
    select_t6_oof_output_columns(t6_df).to_csv(path, index=False)


def test_t6_oof_rejects_legacy_odds_column(tmp_path) -> None:
    path = tmp_path / "bad.csv"
    df = _sample_predictions()
    df[PRE_RACE_ODDS_T6_COLUMN] = [2.5, 9.0, 4.8]
    df[SETTLEMENT_ODDS_COLUMN] = df["odds"]
    df.to_csv(path, index=False)
    checks = verify_t6_oof_file(path)
    assert checks[0]["check_id"] == "t6_contract_schema"
    assert checks[0]["passed"] is False
    assert "legacy" in checks[0]["summary"].lower() or LEGACY_ODDS_COLUMN in checks[0]["summary"]


def test_purchase_odds_matches_pre_race_odds_t6(tmp_path) -> None:
    path = tmp_path / "good.csv"
    _write_t6_oof(path)
    loaded = _load_oof_predictions(path, odds_contract="t6")
    assert (loaded["_purchase_odds"] - loaded[PRE_RACE_ODDS_T6_COLUMN]).abs().max() <= 1e-9


def test_settlement_odds_not_used_for_purchase(tmp_path) -> None:
    path = tmp_path / "good.csv"
    _write_t6_oof(path)
    checks = verify_t6_oof_file(path)
    by_id = {row["check_id"]: row for row in checks}
    assert by_id["settlement_odds_not_used_for_purchase"]["passed"] is True


def test_legacy_oof_still_loads_with_odds_column(tmp_path) -> None:
    path = tmp_path / "legacy.csv"
    _sample_predictions().to_csv(path, index=False)
    loaded = _load_oof_predictions(path, odds_contract="legacy")
    assert "_purchase_odds" in loaded.columns
    assert (loaded["_purchase_odds"] - loaded["odds"]).abs().max() <= 1e-9


def test_missing_t6_row_dropped_not_fallback(tmp_path) -> None:
    snap = _snapshot_df().iloc[:2]
    out, summary = apply_t6_snapshot_to_predictions(
        _sample_predictions(),
        snapshot_df=snap,
        strict=False,
    )
    assert summary["dropped_missing_t6_rows"] == 1
    assert len(out) == 2


def test_compliance_artifact_passes_for_valid_t6_oof(tmp_path) -> None:
    path = tmp_path / "oof.csv"
    _write_t6_oof(path)
    artifact = build_t6_oof_compliance_artifact(
        window_to_path={"2023_2024": path},
        remediation_path="e1_short",
    )
    assert artifact["compliance_passed"] is True
    assert artifact["odds_source_manifest"]["legacy_odds_fallback_used"] is False
    assert artifact["odds_source_manifest"]["eri_source"] == PRE_RACE_ODDS_T6_COLUMN


def test_e1_short_audit_is_conditional_not_full_pass() -> None:
    artifact = build_standard_v31_design_audit_artifact(
        odds_contract="t6",
        remediation_path="e1_short",
    )
    assert artifact["remediation_path"] == "e1_short"
    assert artifact["overall_status"] == "conditional_pass"
    future = next(row for row in artifact["checks"] if row["check_id"] == "future_information")
    assert future["status"] == "conditional_pass"
    odds = next(row for row in artifact["checks"] if row["check_id"] == "odds_timing")
    assert odds["status"] == "pass"


def test_load_t6_with_legacy_odds_contract_raises(tmp_path) -> None:
    path = tmp_path / "t6.csv"
    _write_t6_oof(path)
    with pytest.raises(ValueError, match=r"t6 契約では|必須列"):
        _load_oof_predictions(path, odds_contract="legacy")
