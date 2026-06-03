"""Phase J3.4 馬連 score 深掘り診断ユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.object_coercion import as_int
from vanguard.analysis.t6_native_ev_quinella_score_deepdive import (
    QUINELLA_ALL_SCORES,
    analyze_quinella_score_deepdive,
    analyze_wide_overlap,
    decompose_by_pair_structure,
    evaluate_hypothesis_judgment,
    prepare_quinella_deepdive_frame,
    select_top_k_per_race,
    summarize_ticket_and_race,
)


def _synthetic_quinella_df() -> pd.DataFrame:
    structures = ["fav+mid", "mid+mid", "fav+fav", "fav+long", "long+long"]
    rows: list[dict[str, object]] = []
    for idx in range(40):
        structure = structures[idx % len(structures)]
        pop_a, pop_b = (1.0, 5.0) if structure == "fav+mid" else (5.0, 6.0)
        if structure == "fav+fav":
            pop_a, pop_b = 1.0, 2.0
        elif structure == "long+long":
            pop_a, pop_b = 8.0, 9.0
        score = float(idx) / 40.0
        payout = 800 if idx == 39 else 0
        rows.append(
            {
                "bet_type": "quinella",
                "race_id": f"R{idx // 4}",
                "bet_amount": 100,
                "payout": payout,
                "profit": payout - 100,
                "is_hit": 1 if payout > 0 else 0,
                "horse_a_popularity": pop_a,
                "horse_b_popularity": pop_b,
                "pair_structure": structure,
                "odds_band": "5.0〜10",
                "score_quinella_ev_gap": 0.01 + score * 0.05,
                "score_quinella_ev_ratio": 0.9 + score,
                "score_quinella_joint_top2_prob": 0.05 + score * 0.1,
                "score_quinella_market_pair_prob": 0.04 + score * 0.05,
                "score_quinella_popularity_mismatch_score": 0.02 + score,
                "score_quinella_rank_spread_score": 0.03 + score,
            }
        )
    return pd.DataFrame(rows)


def _synthetic_mixed_tickets() -> pd.DataFrame:
    quin = _synthetic_quinella_df()
    wide = quin.copy()
    wide["bet_type"] = "wide"
    wide["wide_structure"] = wide["pair_structure"]
    return pd.concat([quin, wide.head(20)], ignore_index=True)


def test_prepare_quinella_deepdive_adds_columns() -> None:
    raw = _synthetic_quinella_df()
    pool = pd.DataFrame({"race_id": raw["race_id"].unique(), "horse_number": list(range(1, 11))})
    quin = prepare_quinella_deepdive_frame(pool, ticket_frame=raw)
    assert len(quin) == 40
    assert "rank_spread_bucket" in quin.columns
    assert "model_joint_decile" in quin.columns


def test_select_top_k_per_race() -> None:
    df = prepare_quinella_deepdive_frame(
        pd.DataFrame({"race_id": ["R0"], "horse_number": [1]}),
        ticket_frame=_synthetic_quinella_df(),
    )
    top3 = select_top_k_per_race(df, "quinella_ev_ratio", 3)
    assert len(top3) == df["race_id"].nunique() * 3
    per_race = top3.groupby("race_id").size()
    assert as_int(per_race.max(), default=0) <= 3


def test_decompose_by_pair_structure() -> None:
    df = prepare_quinella_deepdive_frame(
        pd.DataFrame({"race_id": ["R0"], "horse_number": [1]}),
        ticket_frame=_synthetic_quinella_df(),
    )
    block = decompose_by_pair_structure(df)
    assert len(cast(list[object], block["by_structure"])) >= 3


def test_analyze_wide_overlap() -> None:
    mixed = _synthetic_mixed_tickets()
    races = mixed["race_id"].unique()
    pool = pd.DataFrame({"race_id": races, "horse_number": list(range(1, len(races) + 1))})
    quin = prepare_quinella_deepdive_frame(pool, ticket_frame=mixed)
    overlap = analyze_wide_overlap(quin, mixed)
    assert overlap.get("available") is True
    assert overlap.get("quinella_core_structure_share") is not None


def test_analyze_quinella_score_deepdive() -> None:
    df = prepare_quinella_deepdive_frame(
        pd.DataFrame({"race_id": ["R0"], "horse_number": [1]}),
        ticket_frame=_synthetic_quinella_df(),
    )
    block = analyze_quinella_score_deepdive(df, "quinella_ev_ratio")
    assert block.get("available") is True


def test_evaluate_hypothesis_judgment() -> None:
    mixed = _synthetic_mixed_tickets()
    races = mixed["race_id"].unique()
    pool = pd.DataFrame({"race_id": races, "horse_number": list(range(1, len(races) + 1))})
    quin = prepare_quinella_deepdive_frame(pool, ticket_frame=mixed)
    by_score: dict[str, object] = {sid: analyze_quinella_score_deepdive(quin, sid) for sid in QUINELLA_ALL_SCORES}
    cross = {
        "quinella": summarize_ticket_and_race(quin).get("ticket_level"),
        "wide": {"roi": 0.81, "hit_rate": 0.2},
        "exacta": {"roi": 0.72, "hit_rate": 0.05},
    }
    overlap = analyze_wide_overlap(quin, mixed)
    judgment = evaluate_hypothesis_judgment(quin, by_score, cross, overlap)
    assert "Q1_mid_risk_mid_return" in judgment


def test_summarize_ticket_and_race_metrics() -> None:
    summary = summarize_ticket_and_race(_synthetic_quinella_df())
    race = cast(dict[str, object], summary["race_level"])
    assert "race_mean_profit_rate" in race
    assert "race_mean_recovery_rate" in race
