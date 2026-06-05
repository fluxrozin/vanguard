"""Phase R5 Q 資産再接続の単体テスト."""

from __future__ import annotations

from vanguard.analysis.phase_r5_q_asset_reconnect import (
    R4_REJECTED_METHODS,
    R5_L1_METHOD,
    build_r4_to_r5_handoff_section,
    build_r5_policy_section,
    evaluate_g_r5,
)


def test_r4_handoff_rejects_new_candidates_and_preserves_c8() -> None:
    handoff = build_r4_to_r5_handoff_section()
    assert handoff["r4_overall_verdict"] == "NG"
    assert handoff["r4_best_method"] is None
    assert handoff["r5_uses_r4_new_calibration"] is False
    assert handoff["r4_baseline_adopted"] == R5_L1_METHOD
    assert set(handoff["r4_rejected_methods"]) == set(R4_REJECTED_METHODS)


def test_r5_policy_excludes_q1_and_r4_new_methods() -> None:
    policy = build_r5_policy_section(run_mode="precheck")
    assert policy["r4_new_candidates_used"] is False
    assert policy["diagnostic_q1_used_for_adoption"] is False
    assert policy["production_flag_toml_changed"] is False
    assert policy["run_mode"] == "precheck"


def test_evaluate_g_r5_precheck_never_formal_proceed() -> None:
    holdout = {
        "longterm": {
            "presets": [{"key": "standard", "roi": 1.05}],
        }
    }
    monthly = [{"preset_key": "standard", "month": "2026-04", "roi": 0.95, "roi_pct": 95.0}]
    capital = [{"key": "standard", "available": True, "constrained": {"bankrupt": False}, "bankrupt": False}]
    bias = {"deflated_sharpe_ratio": 0.85, "pbo_cscv": 0.40}
    result = evaluate_g_r5(
        holdout_artifact=holdout,
        monthly_roi=monthly,
        holdout_capital=capital,
        selection_bias=bias,
        run_mode="precheck",
        june_oof_pending=True,
    )
    assert result["proceed"] is False
    assert result["formal_proceed"] is False
    assert result["proceed_provisional"] is True
    assert result["verdict"] == "PASS"


def test_evaluate_g_r5_final_proceed_when_all_checks_pass() -> None:
    holdout = {
        "longterm": {
            "presets": [{"key": "standard", "roi": 1.05}],
        }
    }
    monthly = [{"preset_key": "standard", "month": "2026-04", "roi": 0.95, "roi_pct": 95.0}]
    capital = [{"key": "standard", "available": True, "constrained": {"bankrupt": False}, "bankrupt": False}]
    bias = {"deflated_sharpe_ratio": 0.85, "pbo_cscv": 0.40}
    result = evaluate_g_r5(
        holdout_artifact=holdout,
        monthly_roi=monthly,
        holdout_capital=capital,
        selection_bias=bias,
        run_mode="final",
        june_oof_pending=False,
    )
    assert result["formal_proceed"] is True
    assert result["proceed"] is True
