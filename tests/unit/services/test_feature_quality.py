"""feature_quality のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
from pytest_mock import MockerFixture

from vanguard.services.feature_quality import (
    feature_missing_rate_from_frame,
    prepare_race_inference_feature_frame,
)
from vanguard.services.realtime_features import SingleRaceFeaturesBuildResult


def test_feature_missing_rate_counts_te_columns_after_target_encoding(mocker: MockerFixture) -> None:
    """Target Encoding 適用後は te_* 列を欠損として数えないこと."""
    feat_df = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "horse_win_rate": [0.1, 0.2],
            "te_jockey_cd": [0.05, 0.06],
            "te_trainer_cd": [0.07, 0.08],
        }
    )
    feature_columns = ["horse_win_rate", "te_jockey_cd", "te_trainer_cd"]
    rate = feature_missing_rate_from_frame(feat_df, feature_columns)
    assert rate == 0.0


def test_prepare_race_inference_feature_frame_uses_inferred_i2_stage(mocker: MockerFixture) -> None:
    """デプロイ済み列名から I2 stage を推定して特徴量生成すること."""
    columns_path = Path("artifacts/models/stage1_feature_columns.json")
    feature_columns = json.loads(columns_path.read_text(encoding="utf-8"))
    engine = MagicMock()
    engine.feature_columns = feature_columns
    engine.te_maps = {"jockey_cd": pd.Series({"J1": 0.1}), "trainer_cd": pd.Series({"T1": 0.2})}
    engine.te_global_mean = 0.05

    raw_frame = pd.DataFrame(
        {
            "race_id": ["202606060510"],
            "horse_number": [1],
            "jockey_cd": ["J1"],
            "trainer_cd": ["T1"],
            "horse_win_rate": [0.1],
            "field_relative_implied_prob_t6": [0.2],
            "t6_top3_prob_share": [0.5],
            "t6_favorite_gap": [0.8],
            "t6_market_entropy": [1.2],
            "odds_rank_ratio_t6": [0.3],
            "popularity_t6": [1.0],
        }
    )
    mocker.patch("vanguard.services.feature_quality._load_engine", return_value=engine)
    build_mock = mocker.patch(
        "vanguard.services.feature_quality.build_single_race_features",
        return_value=SingleRaceFeaturesBuildResult(frame=raw_frame),
    )

    result = prepare_race_inference_feature_frame("202606060510")

    build_mock.assert_called_once_with("202606060510", layer1_t6_market_stage="i2_2")
    assert result is not None
    assert "te_jockey_cd" in result.columns
    assert "te_trainer_cd" in result.columns
    assert result["te_jockey_cd"].notna().all()
