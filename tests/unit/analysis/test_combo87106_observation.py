"""COMBO-87106 観察判定の単体テスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.combo87106_observation import (
    AGGRESSIVE_PRESET_KEY,
    BASELINE_TOLERANCE_PP,
    HISTORICAL_U1_ROI_PCT,
    REFERENCE_MODE,
    Combo87106ObservationArtifact,
    render_combo87106_observation_markdown,
)


def test_render_markdown_structural_zero_shows_na_for_standard_roi() -> None:
    """標準 0 件時は ROI / 歴史差分を n/a 表示すること."""
    artifact = {
        "generated_at": "2026-06-21T00:00:00+00:00",
        "observation_round": 7,
        "previous_observation_json": "artifacts/monitoring/combo87106_observation_20260620_round6.json",
        "combo87106_standard_roi_pct": 0.0,
        "combo87106_aggressive_roi_pct": 118.0,
        "firm_bounded_baseline_aggressive_roi_pct": 120.0,
        "default_baseline_standard_roi_pct": 229.5,
        "firm_bounded_baseline_standard_roi_pct": 0.0,
        "reference_mode": REFERENCE_MODE,
        "histor_u1_historical_roi_pct": HISTORICAL_U1_ROI_PCT,
        "delta_vs_historical_u1_pp": 0.0,
        "delta_vs_firm_bounded_aggressive_pp": -2.0,
        "within_firm_bounded_aggressive_tolerance": True,
        "structural_standard_zero": True,
        "n_bets_standard": 0,
        "n_bets_aggressive": 2000,
        "verdict": {"overall": "CONTINUE_OBSERVATION", "aggressive_reproduction": "PASS", "n_bets": "OK"},
    }
    md = render_combo87106_observation_markdown(cast(Combo87106ObservationArtifact, artifact))
    assert "n/a" in md
    assert "参考 n/a" in md


def test_render_markdown_uses_firm_bounded_dual_track() -> None:
    """Markdown が firm_bounded_dual_track 参照モードを示すこと."""
    artifact = {
        "generated_at": "2026-06-21T00:00:00+00:00",
        "observation_round": 7,
        "previous_observation_json": "artifacts/monitoring/combo87106_observation_20260620_round6.json",
        "combo87106_standard_roi_pct": 0.0,
        "combo87106_aggressive_roi_pct": 120.5,
        "firm_bounded_baseline_aggressive_roi_pct": 122.2,
        "default_baseline_standard_roi_pct": 229.5,
        "firm_bounded_baseline_standard_roi_pct": 0.0,
        "reference_mode": REFERENCE_MODE,
        "histor_u1_historical_roi_pct": HISTORICAL_U1_ROI_PCT,
        "delta_vs_historical_u1_pp": -222.6,
        "delta_vs_firm_bounded_aggressive_pp": -1.7,
        "within_firm_bounded_aggressive_tolerance": True,
        "structural_standard_zero": True,
        "n_bets_standard": 0,
        "n_bets_aggressive": 2077,
        "verdict": {
            "aggressive_reproduction": "PASS",
            "structural_standard_zero": True,
            "n_bets": "OK",
            "overall": "CONTINUE_OBSERVATION",
        },
    }
    md = render_combo87106_observation_markdown(cast(Combo87106ObservationArtifact, artifact))
    assert REFERENCE_MODE in md
    assert AGGRESSIVE_PRESET_KEY not in md or "積極" in md
    assert "構造的非適合" in md
    assert f"±{BASELINE_TOLERANCE_PP:.0f}pp" in md or "±5pp" in md
