"""PATB-S2-D3 objective スコアのユニットテスト."""

from __future__ import annotations

from vanguard.analysis.stage1_patb_s2_d3_shadow_execution import _patb_s2_d3_objective_score


def test_patb_s2_d3_objective_prefers_band_and_roi() -> None:
    good = _patb_s2_d3_objective_score({"roi_pct": 110.0, "purchase_rate": 0.12, "n_bets": 500})
    bad_roi = _patb_s2_d3_objective_score({"roi_pct": 90.0, "purchase_rate": 0.12, "n_bets": 500})
    sparse = _patb_s2_d3_objective_score({"roi_pct": 200.0, "purchase_rate": 0.02, "n_bets": 50})
    assert good > bad_roi
    assert good > sparse
