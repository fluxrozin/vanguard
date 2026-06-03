"""Phase J3.3 馬単 score 深掘り診断ユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.object_coercion import as_int
from vanguard.analysis.t6_native_ev_exacta_score_deepdive import (
    EXACTA_ALL_SCORES,
    analyze_exacta_score_deepdive,
    analyze_reverse_comparison,
    decompose_by_formation,
    evaluate_hypothesis_judgment,
    prepare_exacta_deepdive_frame,
    select_top_k_per_race,
    summarize_ticket_and_race,
)


def _synthetic_exacta_df() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    formations = [
        (1.0, 5.0, "fav_to_mid"),
        (2.0, 6.0, "fav_to_mid"),
        (5.0, 1.0, "mid_to_fav"),
        (8.0, 2.0, "long_to_fav"),
        (7.0, 8.0, "long_to_long"),
    ]
    for idx in range(50):
        race_id = f"R{idx // 5}"
        head_pop, tail_pop, _ = formations[idx % len(formations)]
        score = float(idx) / 50.0
        payout = 2000 if idx in {47, 49} else 0
        reverse_penalty = 0.02 if head_pop <= 3 else -0.01
        rows.append(
            {
                "bet_type": "exacta",
                "race_id": race_id,
                "bet_amount": 100,
                "payout": payout,
                "profit": payout - 100,
                "is_hit": 1 if payout > 0 else 0,
                "head_horse_number": idx + 1,
                "tail_horse_number": idx + 2,
                "head_popularity": head_pop,
                "tail_popularity": tail_pop,
                "odds_band": "10.0〜20",
                "score_exacta_ordered_ev_gap": 0.01 + score * 0.05,
                "score_exacta_ordered_ev_ratio": 0.9 + score,
                "score_exacta_formation_score": (0.9 + score) * (1.0 if head_pop <= 6 else 0.7),
                "score_exacta_reverse_penalty": reverse_penalty,
                "score_exacta_first_prob": 0.2,
                "score_exacta_second_prob": 0.1,
                "score_exacta_ordered_joint_prob": 0.05 + score * 0.1,
                "score_exacta_market_pair_prob": 0.04,
                "score_exacta_favorite_head_score": 0.15 if head_pop <= 3 else float("nan"),
                "score_exacta_upset_head_score": 0.12 if head_pop >= 7 else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def test_prepare_exacta_deepdive_adds_formation() -> None:
    raw = _synthetic_exacta_df()
    pool = pd.DataFrame({"race_id": raw["race_id"].unique(), "horse_number": list(range(1, 11))})
    exacta = prepare_exacta_deepdive_frame(pool, ticket_frame=raw)
    assert len(exacta) == 50
    assert "formation_pattern" in exacta.columns
    assert exacta.iloc[0]["formation_pattern"] in {"fav_to_mid", "mid_to_fav", "long_to_fav", "long_to_long"}


def test_select_top_k_per_race_limits() -> None:
    df = prepare_exacta_deepdive_frame(
        pd.DataFrame({"race_id": ["R0"], "horse_number": [1]}),
        ticket_frame=_synthetic_exacta_df(),
    )
    top3 = select_top_k_per_race(df, "exacta_ordered_ev_ratio", 3)
    assert len(top3) == df["race_id"].nunique() * 3
    per_race = top3.groupby("race_id").size()
    assert as_int(per_race.max(), default=0) <= 3


def test_decompose_by_formation() -> None:
    df = prepare_exacta_deepdive_frame(
        pd.DataFrame({"race_id": ["R0"], "horse_number": [1]}),
        ticket_frame=_synthetic_exacta_df(),
    )
    block = decompose_by_formation(df)
    patterns = cast(list[object], block["by_formation"])
    assert len(patterns) >= 3


def test_analyze_reverse_comparison() -> None:
    df = prepare_exacta_deepdive_frame(
        pd.DataFrame({"race_id": ["R0"], "horse_number": [1]}),
        ticket_frame=_synthetic_exacta_df(),
    )
    result = analyze_reverse_comparison(df)
    assert result.get("available") is True
    assert result.get("high_minus_low_roi") is not None


def test_analyze_exacta_score_deepdive_structure() -> None:
    df = prepare_exacta_deepdive_frame(
        pd.DataFrame({"race_id": ["R0"], "horse_number": [1]}),
        ticket_frame=_synthetic_exacta_df(),
    )
    block = analyze_exacta_score_deepdive(df, "exacta_ordered_ev_ratio")
    assert block.get("available") is True
    assert cast(dict[str, object], block["formation"]).get("available") is True


def test_evaluate_hypothesis_judgment_runs() -> None:
    df = prepare_exacta_deepdive_frame(
        pd.DataFrame({"race_id": ["R0"], "horse_number": [1]}),
        ticket_frame=_synthetic_exacta_df(),
    )
    by_score: dict[str, object] = {sid: analyze_exacta_score_deepdive(df, sid) for sid in EXACTA_ALL_SCORES}
    judgment = evaluate_hypothesis_judgment(by_score, df)
    assert "E4_reverse_gap_signal" in judgment


def test_summarize_ticket_and_race_metrics() -> None:
    df = _synthetic_exacta_df()
    summary = summarize_ticket_and_race(df)
    race = cast(dict[str, object], summary["race_level"])
    assert "race_mean_profit_rate" in race
    assert "race_mean_recovery_rate" in race
