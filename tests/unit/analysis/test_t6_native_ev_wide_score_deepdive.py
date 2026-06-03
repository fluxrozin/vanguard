"""Phase J3.2 ワイド score 深掘り診断ユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.object_coercion import as_int
from vanguard.analysis.t6_native_ev_wide_score_deepdive import (
    WIDE_ALL_SCORES,
    analyze_top_k_per_race,
    decompose_by_structure,
    evaluate_hypothesis_judgment,
    evaluate_tier_verdicts,
    prepare_wide_deepdive_frame,
    select_top_k_per_race,
    summarize_ticket_and_race,
)


def _synthetic_wide_df() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    structures = ["fav+mid", "mid+mid", "fav+fav", "fav+long", "long+long"]
    for idx in range(50):
        race_id = f"R{idx // 5}"
        structure = structures[idx % len(structures)]
        score = float(idx) / 50.0
        payout = 400 if idx in {45, 48} else 0
        rows.append(
            {
                "bet_type": "wide",
                "race_id": race_id,
                "bet_amount": 100,
                "payout": payout,
                "profit": payout - 100,
                "is_hit": 1 if payout > 0 else 0,
                "wide_structure": structure,
                "odds_band": "5.0〜10",
                "window": "eval_2025H2",
                "score_wide_ev_ratio": 0.8 + score,
                "score_wide_structure_adjusted_ev": (0.8 + score) * (0.0 if structure == "long+long" else 1.0),
                "score_wide_ev_gap": 0.05 + score * 0.1,
                "score_wide_joint_place_prob": 0.1,
                "score_wide_market_implied_pair_prob": 0.08,
                "score_wide_fav_mid_only_score": 0.9 if structure == "fav+mid" else float("nan"),
                "score_wide_no_long_long_score": float("nan") if structure == "long+long" else 0.9,
                "score_wide_odds_band_score": 0.7 + score,
            }
        )
    return pd.DataFrame(rows)


def test_prepare_wide_deepdive_adds_tier_and_candidate_count() -> None:
    df = _synthetic_wide_df()
    pool = pd.DataFrame({"race_id": df["race_id"].unique(), "horse_number": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]})
    wide = prepare_wide_deepdive_frame(pool, ticket_frame=df)
    assert len(wide) == 50
    assert "structure_tier" in wide.columns
    assert "race_candidate_count" in wide.columns
    assert wide.iloc[0]["structure_tier"] in {"core", "insurance", "experimental", "disabled"}


def test_select_top_k_per_race_limits_tickets() -> None:
    df = _synthetic_wide_df()
    top3 = select_top_k_per_race(df, "wide_ev_ratio", 3)
    assert len(top3) == df["race_id"].nunique() * 3
    per_race = top3.groupby("race_id").size()
    assert as_int(per_race.max(), default=0) <= 3


def test_summarize_ticket_and_race_includes_both_levels() -> None:
    df = _synthetic_wide_df()
    summary = summarize_ticket_and_race(df)
    ticket = cast(dict[str, object], summary["ticket_level"])
    race = cast(dict[str, object], summary["race_level"])
    assert ticket.get("available") is True
    assert race.get("available") is True
    assert ticket.get("n_bets") == 50


def test_analyze_top_k_per_race_structure() -> None:
    df = _synthetic_wide_df()
    result = analyze_top_k_per_race(df, "wide_ev_ratio")
    assert result.get("available") is True
    rows = cast(list[object], result["by_top_k"])
    assert len(rows) == 4
    top1 = cast(dict[str, object], rows[0])
    assert top1.get("top_k") == 1


def test_decompose_by_structure() -> None:
    df = _synthetic_wide_df()
    block = decompose_by_structure(df)
    structures = cast(list[object], block["by_structure"])
    assert len(structures) >= 3


def test_evaluate_tier_verdicts_runs() -> None:
    raw = _synthetic_wide_df()
    pool = pd.DataFrame({"race_id": raw["race_id"].unique(), "horse_number": list(range(1, 11))})
    df = prepare_wide_deepdive_frame(pool, ticket_frame=raw)
    structure_block = decompose_by_structure(df)
    top_k = analyze_top_k_per_race(df, "wide_structure_adjusted_ev")
    verdicts = evaluate_tier_verdicts(df, structure_block, top_k)
    assert "core" in verdicts
    assert "disabled" in verdicts


def test_evaluate_hypothesis_judgment_runs() -> None:
    df = prepare_wide_deepdive_frame(
        pd.DataFrame({"race_id": ["R0"], "horse_number": [1]}),
        ticket_frame=_synthetic_wide_df(),
    )
    structure_block = decompose_by_structure(df)
    by_score: dict[str, object] = {sid: {"top_k_per_race": analyze_top_k_per_race(df, sid)} for sid in WIDE_ALL_SCORES}
    judgment = evaluate_hypothesis_judgment(df, structure_block, by_score)
    assert "W1_candidate_dilution" in judgment
