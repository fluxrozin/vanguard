"""Phase T T6-B limited backtest の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.phase_t_t5_v2c_calibration import DETECTION_SCORE_COL
from vanguard.analysis.phase_t_t6b_limited_backtest import (
    CANDIDATE_ID,
    POLICY_ID,
    build_top2_win_tickets,
    evaluate_release_b_decision,
    evaluate_t_x2_gate,
    evaluate_t_x3_gate,
)


def _synthetic_oof(*, n_races: int = 20) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for r in range(n_races):
        race_id = f"r{r:04d}"
        for horse in range(1, 6):
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": "2023-08-01",
                    "odds": 2.0 + horse,
                    "popularity": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "win_payout": 350.0 if horse == 1 else 0.0,
                    "place_payout": 120.0 if horse == 1 else 0.0,
                    "implied_prob_norm": 0.2,
                    DETECTION_SCORE_COL: 0.9 if horse == 1 else 0.1,
                    "calibrated_score": 0.5 if horse == 1 else 0.1,
                }
            )
    return pd.DataFrame(rows)


def test_build_top2_win_tickets_selects_two_per_race() -> None:
    """各レース 2 頭の単勝チケットが生成されること."""
    tickets = build_top2_win_tickets(_synthetic_oof(n_races=10))
    assert len(tickets) == 20
    assert tickets["bet_type"].eq("win").all()
    assert tickets.groupby("race_id").size().to_numpy().mean() == 2.0


def test_evaluate_t_x3_gate_passes_static_checks() -> None:
    """T-X3 静的チェックが PASS であること."""
    result = evaluate_t_x3_gate()
    assert result["verdict"] == "PASS"
    assert result["t_x3_pass"] is True


def test_evaluate_t_x2_gate_structure() -> None:
    """T-X2 判定ブロックが返ること."""
    evaluation = {
        "combined": {
            "roi": 1.1,
            "avg_candidates_per_race": 2.0,
            "purchase_rate": 1.0,
            "max_drawdown": -0.1,
        },
        "capital_constraint": {"bankrupt": False, "max_drawdown_ratio": -0.1},
        "selection_bias": {"deflated_sharpe_ratio": 0.6},
        "baseline_comparison": {
            "promoted_roi": 1.1,
            "min_baseline_roi": 1.0,
            "roi_delta_vs_min_baseline": 0.1,
        },
        "monthly_collapse_months": [],
    }
    result = evaluate_t_x2_gate(cast(dict[str, object], evaluation), preflight_ok=True)
    assert "gates" in result
    assert result["verdict"] in {"PASS", "NG"}


def test_evaluate_release_b_decision_requires_both_gates() -> None:
    """T-X2/T-X3 両方 PASS で Release B eligible になること."""
    t_x2 = {"t_x2_pass": True, "verdict": "PASS"}
    t_x3 = {"t_x3_pass": True, "verdict": "PASS"}
    result = evaluate_release_b_decision(
        t_x2=cast(dict[str, object], t_x2),
        t_x3=cast(dict[str, object], t_x3),
    )
    assert result["release_b_experimental_eligible"] is True
    assert result["verdict"] == "release_b_experimental_eligible"


def test_candidate_constants() -> None:
    """候補 ID と policy が固定されていること."""
    assert CANDIDATE_ID.endswith("top2_calibrated_v2c")
    assert POLICY_ID == "top2_per_race"
