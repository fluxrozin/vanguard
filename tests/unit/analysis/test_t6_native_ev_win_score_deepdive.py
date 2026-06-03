"""Phase J3.1 単勝 score 深掘り診断ユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.t6_native_ev_win_score_deepdive import (
    WIN_ALL_SCORES,
    analyze_payout_contribution,
    analyze_win_score_deepdive,
    decompose_by_popularity_rank,
    decompose_model_market_grid,
    evaluate_hypothesis_judgment,
    prepare_win_deepdive_frame,
)


def _synthetic_win_df() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for idx in range(40):
        score = float(idx) / 40.0
        pop = 1.0 if idx < 5 else (8.0 if idx >= 35 else 5.0)
        model = 0.05 + score * 0.2
        market = 0.04 + score * 0.1
        payout = 500 if idx in {2, 3} else 0
        rows.append(
            {
                "bet_type": "win",
                "race_id": f"R{idx // 8}",
                "horse_number": idx + 1,
                "bet_amount": 100,
                "payout": payout,
                "profit": payout - 100,
                "is_hit": 1 if payout > 0 else 0,
                "model_prob_raw": model,
                "market_prob": market,
                "popularity": pop,
                "pre_race_odds_t6": 5.0 + idx * 0.5,
                "horse_odds_band": "5.0〜10",
                "field_size": 14,
                "window": "eval_2025H2",
                "score_win_ev_gap": model - market,
                "score_win_ev_ratio": model / market,
                "score_win_logit_gap": score,
                "score_win_rank_gap": score,
                "score_win_favorite_overbet_penalty_score": model - market,
                "score_win_longshot_distortion_score": (model - market) if pop >= 7 else float("nan"),
            }
        )
    df = pd.DataFrame(rows)
    df["model_prob_decile"] = pd.qcut(df["model_prob_raw"].rank(method="first"), 10, labels=False) + 1
    df["market_prob_decile"] = pd.qcut(df["market_prob"].rank(method="first"), 10, labels=False) + 1
    df["popularity_rank"] = df["popularity"]
    return df


def test_prepare_win_deepdive_filters_win_only() -> None:
    mixed = pd.DataFrame(
        [
            {
                "bet_type": "win",
                "race_id": "R1",
                "horse_number": 1,
                "model_prob_raw": 0.2,
                "market_prob": 0.1,
                "popularity": 5.0,
            },
            {"bet_type": "wide", "race_id": "R1", "horse_number": 1},
        ]
    )
    pool = pd.DataFrame({"race_id": ["R1", "R1"], "horse_number": [1, 2]})
    win = prepare_win_deepdive_frame(pool, ticket_frame=mixed)
    assert len(win) == 1
    assert win.iloc[0]["bet_type"] == "win"


def test_payout_contribution_trims_outliers() -> None:
    df = _synthetic_win_df()
    d1 = df[df["score_win_ev_gap"] <= df["score_win_ev_gap"].quantile(0.2)]
    result = analyze_payout_contribution(d1)
    base = cast(dict[str, object], result["baseline_d1"])
    trimmed = cast(list[object], result["roi_excluding_top_hits"])
    ex1 = cast(dict[str, object], trimmed[0])
    assert base["available"] is True
    assert ex1.get("exclude_top_n_hits") == 1
    assert as_float_safe(ex1.get("roi")) is not None


def as_float_safe(value: object) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    return None


def test_analyze_win_score_deepdive_structure() -> None:
    df = _synthetic_win_df()
    block = analyze_win_score_deepdive(df, "win_ev_gap")
    assert block.get("available") is True
    dec = cast(dict[str, object], block["decile_summary"])
    assert "bottom_decile_anomaly_detected" in dec
    assert cast(dict[str, object], block["odds_band"]).get("available") is True


def test_decompose_model_market_grid() -> None:
    df = _synthetic_win_df()
    d1 = df.nsmallest(8, "score_win_ev_gap")
    grid = decompose_model_market_grid(d1)
    assert grid.get("available") is True
    assert len(cast(list[object], grid["cells"])) >= 1


def test_evaluate_hypothesis_judgment_runs() -> None:
    df = _synthetic_win_df()
    by_score: dict[str, object] = {sid: analyze_win_score_deepdive(df, sid) for sid in WIN_ALL_SCORES}
    judgment = evaluate_hypothesis_judgment(by_score, {"available": True, "full_sample_correlation": 0.1})
    assert "H1_market_undervalued_in_d1" in judgment


def test_popularity_decomposition() -> None:
    df = _synthetic_win_df().head(20)
    result = decompose_by_popularity_rank(df)
    buckets = cast(list[object], result["d1_by_popularity_bucket"])
    assert len(buckets) == 3
