"""Phase K prototype shadow 診断ユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.t6_native_ev_prototype_shadow_diagnostic import (
    PRIMARY_SCENARIOS,
    SENSITIVITY_SCENARIOS,
    build_k_scenario_frames,
    build_k_shadow_diagnostic,
    evaluate_shadow_scenario,
)


def _ticket_row(
    bet_type: str,
    race_id: str,
    *,
    window: str = "2024H1",
    profit: float = -10.0,
    payout: float = 0.0,
    structure: str = "fav+mid",
    head_pop: float = 2.0,
    tail_pop: float = 5.0,
) -> dict[str, object]:
    base: dict[str, object] = {
        "bet_type": bet_type,
        "race_id": race_id,
        "window": window,
        "bet_amount": 100,
        "payout": payout,
        "profit": profit,
        "is_hit": 1 if payout > 0 else 0,
        "odds_band": "5.0〜10",
    }
    if bet_type == "wide":
        base["wide_structure"] = structure
        base["score_wide_structure_adjusted_ev"] = 1.1
        base["score_wide_ev_ratio"] = 1.05
    elif bet_type == "exacta":
        base["head_popularity"] = head_pop
        base["tail_popularity"] = tail_pop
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
    elif bet_type == "win":
        base["score_win_ev_ratio"] = 1.0
    return base


def _synthetic_ticket_frame() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for idx in range(24):
        race = f"R{idx // 4}"
        window = "2024H1" if idx < 12 else "2024H2"
        rows.append(
            _ticket_row("wide", race, window=window, structure="fav+mid" if idx % 2 == 0 else "long+long", profit=-5)
        )
        rows.append(_ticket_row("exacta", race, window=window, head_pop=2.0, profit=-8))
        rows.append(_ticket_row("quinella", race, window=window, structure="fav+fav", profit=-3))
    rows.append(_ticket_row("win", "R0", profit=50, payout=150))
    return pd.DataFrame(rows)


def test_build_k_scenario_frames() -> None:
    frames = build_k_scenario_frames(_synthetic_ticket_frame())
    assert set(frames) >= set(PRIMARY_SCENARIOS) | set(SENSITIVITY_SCENARIOS)
    assert len(frames["K1_wide_core_top3"]) <= len(frames["K3_wide_core_top5"])
    assert "win" not in frames["K2_combined_conservative"]["bet_type"].tolist()


def test_evaluate_shadow_scenario_includes_window_breakdown() -> None:
    frames = build_k_scenario_frames(_synthetic_ticket_frame())
    result = evaluate_shadow_scenario(
        frames["K1_wide_core_top3"],
        scenario_id="K1_wide_core_top3",
        baseline_roi=0.5,
        bet_types=["wide"],
    )
    assert result.get("available") is True
    assert "by_window" in result
    assert "shadow_verdict" in result
    assert result.get("shadow_verdict") in ("candidate_for_shadow_run", "monitor_only", "reject")


def test_build_k_shadow_diagnostic_structure() -> None:
    scenarios, sensitivity, comparison = build_k_shadow_diagnostic(_synthetic_ticket_frame())
    assert "K1_wide_core_top3" in scenarios
    assert "K2_combined_conservative" in scenarios
    assert len(sensitivity) == len(SENSITIVITY_SCENARIOS)
    assert len(comparison) == len(PRIMARY_SCENARIOS) + len(SENSITIVITY_SCENARIOS)
    k2 = cast(dict[str, object], scenarios["K2_combined_conservative"])
    contrib = cast(dict[str, object], k2.get("bet_type_contribution"))
    assert contrib.get("available") is True


def test_k0_baseline_includes_win() -> None:
    frames = build_k_scenario_frames(_synthetic_ticket_frame())
    assert "win" in frames["K0_baseline"]["bet_type"].tolist()
    assert "win" not in frames["K0_non_win_baseline"]["bet_type"].tolist()
