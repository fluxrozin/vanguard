"""Phase L0.3 shadow run 安定性レビューユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.t6_native_ev_shadow_run_stability_review import (
    L03_SCENARIO_ASSIGNMENT,
    _bet_type_share_breakdown,
    _build_l1_l2_comparison,
    _exacta_outlier_dependency,
    build_l03_stability_review_artifact,
)


def _ticket_row(
    bet_type: str,
    race_id: str,
    *,
    profit: float = -10.0,
    payout: float = 0.0,
    structure: str = "fav+mid",
    head_pop: float = 2.0,
) -> dict[str, object]:
    base: dict[str, object] = {
        "bet_type": bet_type,
        "race_id": race_id,
        "window": "2024H1",
        "race_date": "2024-01-01",
        "bet_amount": 100,
        "payout": payout,
        "profit": profit,
        "is_hit": 1 if payout > 0 else 0,
    }
    if bet_type == "wide":
        base["wide_structure"] = structure
        base["score_wide_structure_adjusted_ev"] = 1.1
        base["score_wide_ev_ratio"] = 1.05
    elif bet_type == "exacta":
        base["head_popularity"] = head_pop
        base["tail_popularity"] = 5.0
        base["formation_pattern"] = "fav_to_mid"
        base["score_exacta_formation_score"] = 0.15
        base["score_exacta_reverse_penalty"] = 0.02
    elif bet_type == "quinella":
        base["horse_a_popularity"] = 1.0
        base["horse_b_popularity"] = 2.0
        base["pair_structure"] = structure
        base["score_quinella_ev_ratio"] = 1.0
        base["score_quinella_joint_top2_prob"] = 0.05
        base["score_quinella_market_pair_prob"] = 0.04
    return base


def _synthetic_l2_frame() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for idx in range(12):
        race = f"R{idx}"
        rows.append(_ticket_row("wide", race, profit=-5))
        rows.append(_ticket_row("exacta", race, profit=-8))
        rows.append(_ticket_row("quinella", race, structure="fav+fav", profit=-3))
    rows.append(_ticket_row("exacta", "R0", profit=200, payout=300))
    return pd.DataFrame(rows)


def test_bet_type_share_breakdown_includes_four_shares() -> None:
    result = _bet_type_share_breakdown(_synthetic_l2_frame())
    assert result.get("available") is True
    assert result.get("wide_ticket_share") is not None
    assert result.get("wide_stake_share") is not None
    assert result.get("wide_profit_share") is not None
    assert result.get("wide_payout_share") is not None


def test_exacta_outlier_dependency() -> None:
    result = _exacta_outlier_dependency(_synthetic_l2_frame())
    assert result.get("available") is True
    assert "top1_hit_profit_share" in result


def test_l1_l2_comparison_axes() -> None:
    l0 = {
        "scenario_id": "L0",
        "roi_delta_vs_baseline": None,
        "drawdown": {"max_drawdown": -0.2, "worst_rolling_roi": 0.5},
    }
    l1 = {
        "scenario_id": "L1",
        "roi_delta_vs_baseline": 0.009,
        "drawdown": {"max_drawdown": -0.178, "worst_rolling_roi": 0.18},
        "stake_utilization": {"mean_stake_utilization": 0.917},
        "skipped_opportunity": {"selected_minus_skipped": 0.01},
        "tickets_per_race": 2.75,
    }
    l2 = {
        "scenario_id": "L2",
        "roi_delta_vs_baseline": 0.01,
        "drawdown": {"max_drawdown": -0.178, "worst_rolling_roi": 0.21},
        "stake_utilization": {"mean_stake_utilization": 0.67},
        "skipped_opportunity": {"selected_minus_skipped": 0.046},
        "tickets_per_race": 3.35,
    }
    result = _build_l1_l2_comparison(
        cast(dict[str, object], l1),
        cast(dict[str, object], l2),
        cast(dict[str, object], l0),
    )
    assert result.get("available") is True
    assert len(cast(list[object], result.get("comparison_axes"))) == 6


def test_scenario_assignment_roles() -> None:
    assert L03_SCENARIO_ASSIGNMENT["L2_combined_conservative_shadow"]["role"] == "primary"
    assert L03_SCENARIO_ASSIGNMENT["L1_wide_core_top3_shadow"]["role"] == "comparator"


def test_build_l03_artifact_structure() -> None:
    rows = _synthetic_l2_frame().to_dict(orient="records")
    for bet in ("wide", "exacta", "quinella"):
        rows.append(_ticket_row(bet, "R99", profit=-1))
    artifact = build_l03_stability_review_artifact(ticket_frame=pd.DataFrame(rows), max_races_per_window=0)
    assert artifact.get("phase") == "L03_shadow_run_stability_review"
    assert "l1_l2_comparison" in artifact
    assert "l03_readiness" in artifact
    prelim = cast(dict[str, object], artifact.get("phase_l_preliminary_conclusion"))
    assert prelim.get("adoption") == "not_approved"
