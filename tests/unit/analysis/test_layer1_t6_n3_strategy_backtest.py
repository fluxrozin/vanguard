"""Phase N3 strategy backtest ユニットテスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.layer1_t6_n3_strategy_backtest import (
    ANALYSIS_PHASE,
    INPUT_OOF,
    N2_FIXED_CONCLUSION,
    SOURCE_PHASE,
    N3StrategyBacktestArtifact,
    _portfolio_summary,
    render_layer1_t6_n3_strategy_backtest_markdown,
    resolve_n3_verdict,
)


def _preset_snapshot(preset_key: str, roi: float, *, window_min: float, pr: float) -> dict[str, object]:
    return {
        "preset_key": preset_key,
        "available": True,
        "roi_pct": roi,
        "window_min_roi_pct": window_min,
        "purchase_rate_pct": pr,
        "total_bet": 1000.0,
        "total_return": roi * 10.0,
        "total_profit": roi * 10.0 - 1000.0,
    }


def test_metadata_constants() -> None:
    assert SOURCE_PHASE == "I5"
    assert ANALYSIS_PHASE == "N3"
    assert INPUT_OOF == "frozen_i5"
    assert N2_FIXED_CONCLUSION["l2_overlay_rejected_for_d6_remediation"] is True


def test_portfolio_summary() -> None:
    snaps = [
        _preset_snapshot("standard", 58.0, window_min=55.0, pr=40.0),
        _preset_snapshot("v31_d6", 87.9, window_min=83.0, pr=37.0),
    ]
    summary = _portfolio_summary(snaps)
    assert summary["n_presets"] == 2
    assert summary["portfolio_roi_pct"] is not None


def test_resolve_n3_verdict_win_focus_gate_unmet() -> None:
    scenarios: dict[str, object] = {
        "N3_i5_win_focus_sensitivity": {
            "ticket_roi_pct": 100.3,
            "window_min_roi_pct": 89.7,
            "gate_proxy": {"proxy_all_passed": False},
        },
        "N3_i5_win_plus_wide_sensitivity": {"gate_proxy_all_passed": False},
        "N3_i5_preset_rebalanced_counterfactual": {"gate_proxy_all_passed": False},
    }
    verdict, _ = resolve_n3_verdict(scenarios, n2_fixed=N2_FIXED_CONCLUSION)
    assert verdict == "win_focus_signal_found_but_gate_unmet"


def test_resolve_n3_verdict_insufficient() -> None:
    scenarios: dict[str, object] = {
        "N3_i5_win_focus_sensitivity": {
            "ticket_roi_pct": 86.0,
            "gate_proxy": {"proxy_all_passed": False},
        },
        "N3_i5_win_plus_wide_sensitivity": {"gate_proxy_all_passed": False},
        "N3_i5_preset_rebalanced_counterfactual": {"gate_proxy_all_passed": False},
    }
    verdict, _ = resolve_n3_verdict(scenarios, n2_fixed=N2_FIXED_CONCLUSION)
    assert verdict == "strategy_counterfactual_insufficient"


def test_resolve_n3_verdict_pass_candidate() -> None:
    scenarios: dict[str, object] = {
        "N3_i5_win_focus_sensitivity": {"gate_proxy": {"proxy_all_passed": False}},
        "N3_i5_win_plus_wide_sensitivity": {"gate_proxy_all_passed": True},
        "N3_i5_preset_rebalanced_counterfactual": {"gate_proxy_all_passed": False},
    }
    verdict, _ = resolve_n3_verdict(scenarios, n2_fixed=N2_FIXED_CONCLUSION)
    assert verdict == "strategy_counterfactual_pass_candidate_found"


def test_render_markdown_diagnostic_only() -> None:
    artifact = {
        "generated_at": "2026-06-03T00:00:00+00:00",
        "source_phase": SOURCE_PHASE,
        "analysis_phase": ANALYSIS_PHASE,
        "input_oof": INPUT_OOF,
        "plan_ref": "docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md",
        "n3_verdict": "win_focus_signal_found_but_gate_unmet",
        "diagnostic_only": True,
        "n2_fixed_conclusion": N2_FIXED_CONCLUSION,
        "preset_snapshots": [],
        "scenarios": {
            "N3_i5_current_4preset": {"portfolio": {}},
            "N3_i5_preset_rebalanced_counterfactual": {"portfolio_after": {}},
            "N3_i5_no_l2_overlay": {},
        },
        "d6_gate_reference": {"d6_roi_pct": 87.9, "d6_window_min_roi_pct": 83.1},
        "comparison": [],
        "verdict_rationale": "test",
        "next_step": "N4",
        "prohibition": ["本番 TOML 変更"],
    }
    md = render_layer1_t6_n3_strategy_backtest_markdown(cast(N3StrategyBacktestArtifact, artifact))
    assert "N2 fixed conclusion" in md
    assert "No production TOML change" in md
