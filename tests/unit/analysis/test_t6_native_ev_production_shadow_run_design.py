"""Phase L production-like shadow run design ユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.t6_native_ev_production_shadow_run_design import (
    ALL_SCENARIOS,
    L02_REQUIRED_METRIC_KEYS,
    PRIMARY_SCENARIOS,
    SENSITIVITY_SCENARIOS,
    _rolling_race_roi,
    _stake_utilization,
    build_l_scenario_frames,
    build_l_shadow_run_design,
    build_l_shadow_run_design_artifact,
    evaluate_l_scenario,
    verify_k_slice_reproduction,
)

REQUIRED_METRIC_KEYS: frozenset[str] = L02_REQUIRED_METRIC_KEYS


def _ticket_row(
    bet_type: str,
    race_id: str,
    *,
    window: str = "2024H1",
    profit: float = -10.0,
    payout: float = 0.0,
    structure: str = "fav+mid",
    head_pop: float = 2.0,
) -> dict[str, object]:
    base: dict[str, object] = {
        "bet_type": bet_type,
        "race_id": race_id,
        "window": window,
        "race_date": "2024-01-01" if window == "2024H1" else "2024-07-01",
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
    elif bet_type == "win":
        base["score_win_ev_ratio"] = 1.0
    return base


def _synthetic_ticket_frame() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for idx in range(40):
        race = f"R{idx // 4:03d}"
        window = "2024H1" if idx < 20 else "2024H2"
        rows.append(
            _ticket_row("wide", race, window=window, structure="fav+mid" if idx % 2 == 0 else "long+long", profit=-5)
        )
        rows.append(_ticket_row("exacta", race, window=window, head_pop=2.0, profit=-8))
        rows.append(_ticket_row("quinella", race, window=window, structure="fav+fav", profit=-3))
    rows.append(_ticket_row("win", "R000", profit=50, payout=150))
    return pd.DataFrame(rows)


def test_build_l_scenario_frames() -> None:
    selected, universe = build_l_scenario_frames(_synthetic_ticket_frame())
    assert set(selected) == set(ALL_SCENARIOS)
    assert len(selected["L1_wide_core_top3_shadow"]) <= len(universe["L1_wide_core_top3_shadow"])
    assert "win" not in selected["L2_combined_conservative_shadow"]["bet_type"].tolist()


def test_evaluate_l_scenario_schema() -> None:
    selected, universe = build_l_scenario_frames(_synthetic_ticket_frame())
    result = evaluate_l_scenario(
        selected["L1_wide_core_top3_shadow"],
        scenario_id="L1_wide_core_top3_shadow",
        universe=universe["L1_wide_core_top3_shadow"],
        baseline_roi=0.5,
    )
    assert result.get("available") is True
    assert set(result.keys()) >= REQUIRED_METRIC_KEYS
    assert result.get("diagnostic_note") == "not_adoption_not_production_activation"
    assert "adoption" not in result
    assert "verdict" not in result


def test_all_scenarios_share_schema() -> None:
    scenarios, comparison = build_l_shadow_run_design(_synthetic_ticket_frame())
    assert len(scenarios) == len(ALL_SCENARIOS)
    assert len(comparison) == len(ALL_SCENARIOS)
    for sid in ALL_SCENARIOS:
        block = cast(dict[str, object], scenarios[sid])
        assert block.get("available") is True
        assert set(block.keys()) >= REQUIRED_METRIC_KEYS


def test_stake_utilization_fixed_budget() -> None:
    selected, _ = build_l_scenario_frames(_synthetic_ticket_frame())
    block = _stake_utilization(selected["L3_wide_core_top1_sensitivity"], scenario_id="L3_wide_core_top1_sensitivity")
    assert block.get("available") is True
    assert block.get("race_budget_units") == 1


def test_rolling_roi_insufficient_sample() -> None:
    race = pd.DataFrame({"race_id": ["R1", "R2"], "profit": [-1.0, 2.0], "bet_units": [1.0, 1.0]})
    block = _rolling_race_roi(race, 50)
    assert block.get("available") is False
    assert block.get("reason") == "insufficient_sample"


def test_l2_excludes_win() -> None:
    selected, _ = build_l_scenario_frames(_synthetic_ticket_frame())
    l2 = selected["L2_combined_conservative_shadow"]
    assert "win" not in l2["bet_type"].tolist()


def test_primary_and_sensitivity_roles() -> None:
    scenarios, _ = build_l_shadow_run_design(_synthetic_ticket_frame())
    assert cast(dict[str, object], scenarios["L1_wide_core_top3_shadow"]).get("scenario_role") == "comparator"
    assert cast(dict[str, object], scenarios["L3_wide_core_top1_sensitivity"]).get("scenario_role") == "sensitivity"
    assert set(PRIMARY_SCENARIOS) | set(SENSITIVITY_SCENARIOS) == set(ALL_SCENARIOS)


def test_verify_k_slice_reproduction() -> None:
    frame = _synthetic_ticket_frame()
    result = verify_k_slice_reproduction(frame)
    assert result.get("all_matched") is True


def test_l02_sanity_check_on_synthetic_artifact() -> None:
    frame = _synthetic_ticket_frame()
    artifact = build_l_shadow_run_design_artifact(ticket_frame=frame, max_races_per_window=0)
    l02 = cast(dict[str, object], artifact.get("l02_full_bt"))
    assert l02.get("available") is True
    assert cast(int, l02.get("total_checks", 0)) >= 10
    checks = cast(list[object], l02.get("checks"))
    check_ids = {cast(dict[str, object], c).get("check_id") for c in checks}
    assert "schema_completeness" in check_ids
    assert "no_adoption_verdict" in check_ids
    assert "k_slice_reproduction" in check_ids
