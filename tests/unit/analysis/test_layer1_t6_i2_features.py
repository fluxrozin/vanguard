"""Phase I2-1 feature stage 比較のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.layer1_t6_market_features import (
    append_layer1_t6_market_features_by_stage,
    extra_columns_for_stage,
)


def test_extra_columns_for_stage_i2_1() -> None:
    """I2-1 は race-relative 4 列のみ追加すること."""
    cols = extra_columns_for_stage("i2_1")
    assert cols == (
        "field_relative_implied_prob_t6",
        "t6_top3_prob_share",
        "t6_favorite_gap",
        "t6_market_entropy",
    )


def test_extra_columns_for_stage_i2_2() -> None:
    """I2-2 は I2-1 + rank/popularity 2 列を追加すること."""
    cols = extra_columns_for_stage("i2_2")
    assert cols == (
        "field_relative_implied_prob_t6",
        "t6_top3_prob_share",
        "t6_favorite_gap",
        "t6_market_entropy",
        "odds_rank_ratio_t6",
        "popularity_t6",
    )


def test_infer_layer1_t6_market_stage_from_deployed_columns() -> None:
    """デプロイ済み Stage1 列名から I2-2 を推定すること."""
    from vanguard.analysis.layer1_t6_market_features import infer_layer1_t6_market_stage_from_feature_columns

    columns = [
        "horse_win_rate",
        "field_relative_implied_prob_t6",
        "t6_top3_prob_share",
        "t6_favorite_gap",
        "t6_market_entropy",
        "odds_rank_ratio_t6",
        "popularity_t6",
        "te_jockey_cd",
    ]
    assert infer_layer1_t6_market_stage_from_feature_columns(columns) == "i2_2"


def test_append_i2_2_adds_rank_columns() -> None:
    """I2-2 は odds_rank_ratio_t6 / popularity_t6 を生成すること."""
    df = pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2", "R2"],
            "implied_prob": [0.4, 0.2, 0.5, 0.1],
            "odds": [2.5, 5.0, 2.0, 10.0],
            "pre_race_popularity_t6": [1, 2, 1, 3],
        }
    )
    out = append_layer1_t6_market_features_by_stage(df, stage="i2_2")
    assert "odds_rank_ratio_t6" in out.columns
    assert "popularity_t6" in out.columns
    assert out.loc[0, "popularity_t6"] == 1.0


def test_append_i2_0_is_noop() -> None:
    """I2-0 は列を追加しないこと."""
    df = pd.DataFrame({"race_id": ["R1"], "implied_prob": [0.5]})
    out = append_layer1_t6_market_features_by_stage(df, stage="i2_0")
    assert list(out.columns) == list(df.columns)
