"""Phase N2 basket overlay ユニットテスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.layer1_t6_n2_basket_overlay import (
    ANALYSIS_PHASE,
    INPUT_OOF,
    SOURCE_PHASE,
    N2BasketOverlayArtifact,
    _baseline_overlap,
    _build_gate_proxy,
    render_layer1_t6_n2_basket_overlay_markdown,
    resolve_n2_verdict,
)


def test_metadata_constants() -> None:
    assert SOURCE_PHASE == "I5"
    assert ANALYSIS_PHASE == "N2"
    assert INPUT_OOF == "frozen_i5"


def test_baseline_overlap() -> None:
    overlap = _baseline_overlap({"a", "b", "c"}, {"b", "c", "d"})
    assert overlap["overlap_n"] == 2
    assert overlap["overlap_pct_of_baseline"] == 2 / 3


def test_build_gate_proxy_passes() -> None:
    block: dict[str, object] = {
        "ticket_roi": 1.05,
        "by_window": {"available": True, "by_window": [{"ticket_roi": 1.0}, {"ticket_roi": 1.1}]},
        "drawdown": {"max_drawdown": -0.12},
    }
    proxy = _build_gate_proxy(block, purchase_rate=0.37, v3_max_dd_pct=-15.0)
    assert proxy["ticket_roi_passed"] is True
    assert proxy["purchase_rate_passed"] is True


def test_resolve_n2_verdict_improves() -> None:
    scenarios: dict[str, object] = {
        "N2_D6_i5_baseline": {"available": True, "ticket_roi": 0.879, "scenario_key": "N2_D6_i5_baseline"},
        "N2_D6_i5_L2_overlay": {
            "available": True,
            "ticket_roi": 1.02,
            "scenario_key": "N2_D6_i5_L2_overlay",
            "by_window": {"by_window": [{"ticket_roi": 0.95}, {"ticket_roi": 1.05}]},
            "payout_sensitivity": {"outlier_sensitive": False},
            "gate_proxy": {"proxy_all_passed": False},
        },
        "N2_D6_i5_P1_wide_top3_overlay": {
            "available": True,
            "ticket_roi": 0.95,
            "scenario_key": "N2_D6_i5_P1_wide_top3_overlay",
            "by_window": {"by_window": [{"ticket_roi": 0.9}, {"ticket_roi": 1.0}]},
            "payout_sensitivity": {"outlier_sensitive": False},
            "gate_proxy": {"proxy_all_passed": False},
        },
    }
    verdict, _ = resolve_n2_verdict(scenarios, baseline_roi=0.879)
    assert verdict == "overlay_improves_d6_counterfactual"


def test_resolve_n2_verdict_unstable() -> None:
    scenarios: dict[str, object] = {
        "N2_D6_i5_baseline": {"available": True, "ticket_roi": 0.879},
        "N2_D6_i5_L2_overlay": {
            "available": True,
            "ticket_roi": 0.95,
            "scenario_key": "N2_D6_i5_L2_overlay",
            "by_window": {"by_window": [{"ticket_roi": 0.7}, {"ticket_roi": 1.1}], "roi_spread_across_windows": 0.4},
            "payout_sensitivity": {"outlier_sensitive": False},
            "gate_proxy": {"proxy_all_passed": False},
        },
        "N2_D6_i5_P1_wide_top3_overlay": {
            "available": True,
            "ticket_roi": 0.88,
            "scenario_key": "N2_D6_i5_P1_wide_top3_overlay",
            "by_window": {"by_window": [{"ticket_roi": 0.85}, {"ticket_roi": 0.9}]},
            "payout_sensitivity": {"outlier_sensitive": False},
            "gate_proxy": {"proxy_all_passed": False},
        },
    }
    verdict, _ = resolve_n2_verdict(scenarios, baseline_roi=0.879)
    assert verdict == "overlay_unstable_due_to_window_or_outlier"


def test_resolve_n2_verdict_insufficient_when_overlay_worse() -> None:
    scenarios: dict[str, object] = {
        "N2_D6_i5_baseline": {"available": True, "ticket_roi": 0.879},
        "N2_D6_i5_L2_overlay": {
            "available": True,
            "ticket_roi": 0.678,
            "scenario_key": "N2_D6_i5_L2_overlay",
            "by_window": {"by_window": [{"ticket_roi": 0.6}, {"ticket_roi": 0.75}], "roi_spread_across_windows": 0.15},
            "payout_sensitivity": {"outlier_sensitive": False},
            "gate_proxy": {"proxy_all_passed": False},
        },
        "N2_D6_i5_P1_wide_top3_overlay": {
            "available": True,
            "ticket_roi": 0.699,
            "scenario_key": "N2_D6_i5_P1_wide_top3_overlay",
            "by_window": {"by_window": [{"ticket_roi": 0.62}, {"ticket_roi": 0.77}]},
            "payout_sensitivity": {"outlier_sensitive": False},
            "gate_proxy": {"proxy_all_passed": False},
        },
    }
    verdict, _ = resolve_n2_verdict(scenarios, baseline_roi=0.879)
    assert verdict == "overlay_insufficient_for_d6_gate"


def test_render_markdown_diagnostic_only() -> None:
    artifact = {
        "generated_at": "2026-06-03T00:00:00+00:00",
        "source_phase": SOURCE_PHASE,
        "analysis_phase": ANALYSIS_PHASE,
        "input_oof": INPUT_OOF,
        "plan_ref": "docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md",
        "n2_verdict": "overlay_insufficient_for_d6_gate",
        "diagnostic_only": True,
        "overlay_universe": {"after_gate_n": 6032, "purchased_n": 6032, "baseline_ticket_roi": 0.879},
        "d6_gate_reference": {"d6_roi_pct": 87.9, "d6_window_min_roi_pct": 83.1},
        "comparison": [],
        "scenarios": {},
        "verdict_rationale": "test",
        "next_step": "N3",
        "prohibition": ["本番 TOML 変更"],
    }
    md = render_layer1_t6_n2_basket_overlay_markdown(cast(N2BasketOverlayArtifact, artifact))
    assert "diagnostic_only" in md
    assert "No production TOML change" in md
