"""Phase J3.5 prototype basket 横断診断ユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.t6_native_ev_prototype_basket_diagnostic import (
    _flatten_comparison_table,
    _payout_sensitivity,
    build_prototype_slices,
    evaluate_prototype_slice,
)


def _ticket_row(
    bet_type: str,
    race_id: str,
    *,
    profit: float = -10.0,
    payout: float = 0.0,
    structure: str = "fav+mid",
    head_pop: float = 2.0,
    tail_pop: float = 5.0,
    score_suffix: str = "wide",
) -> dict[str, object]:
    base: dict[str, object] = {
        "bet_type": bet_type,
        "race_id": race_id,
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
    if score_suffix:
        _ = score_suffix
    return base


def _synthetic_ticket_frame() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for idx in range(24):
        race = f"R{idx // 4}"
        rows.append(_ticket_row("wide", race, structure="fav+mid" if idx % 2 == 0 else "long+long", profit=-5))
        rows.append(_ticket_row("exacta", race, head_pop=2.0, profit=-8))
        rows.append(_ticket_row("quinella", race, structure="fav+fav", profit=-3))
    rows.append(_ticket_row("win", "R0", profit=50, payout=150))
    return pd.DataFrame(rows)


def test_evaluate_prototype_slice_metrics() -> None:
    df = _synthetic_ticket_frame()
    wide = df[df["bet_type"] == "wide"]
    result = evaluate_prototype_slice(
        wide,
        prototype_id="P0_baseline_by_bet_type",
        variant_id="wide_baseline",
        bet_types=["wide"],
    )
    assert result.get("available") is True
    assert result.get("n_tickets") == len(wide)
    assert "race_mean_recovery_rate" in result


def test_payout_sensitivity() -> None:
    df = _synthetic_ticket_frame()
    result = _payout_sensitivity(df)
    assert result.get("available") is True


def test_build_prototype_slices_structure() -> None:
    prototypes = build_prototype_slices(_synthetic_ticket_frame())
    assert "P0_baseline_by_bet_type" in prototypes
    assert "P4_combined_conservative" in prototypes
    p0 = cast(dict[str, object], prototypes["P0_baseline_by_bet_type"])
    assert len(cast(list[object], p0["variants"])) == 4


def test_flatten_comparison_table() -> None:
    prototypes = build_prototype_slices(_synthetic_ticket_frame())
    table = _flatten_comparison_table(prototypes)
    assert len(table) >= 5
    assert all("verdict" in cast(dict[str, object], row) for row in table)


def test_p4_combined_excludes_win() -> None:
    prototypes = build_prototype_slices(_synthetic_ticket_frame())
    p4 = cast(dict[str, object], prototypes["P4_combined_conservative"])
    variant = cast(dict[str, object], cast(list[object], p4["variants"])[0])
    bet_types = cast(list[str], variant.get("bet_types"))
    assert "win" not in bet_types
