"""合成特徴量 (synthetic features) の計算検証テスト.

build_features() が weather_ord, running_style_ord, market_consensus,
odds_deviation, weight_per_distance を正しく生成することを検証する。
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.features import build_features, get_feature_columns


@pytest.fixture
def minimal_race_df() -> pd.DataFrame:
    """build_features が動作する最小限の DataFrame."""
    n = 6
    return pd.DataFrame(
        {
            "race_id": ["R1"] * n,
            "horse_number": list(range(1, n + 1)),
            "horse_cd": [f"H{i}" for i in range(1, n + 1)],
            "race_date": pd.Timestamp("2024-06-01"),
            "post_final_position": [1, 2, 3, 4, 5, 6],
            "distance": [1600] * n,
            "starter_count": [n] * n,
            "bracket_number": list(range(1, n + 1)),
            "impost_weight": [57.0, 55.0, 56.0, 54.0, 57.0, 55.0],
            "body_weight": [480, 460, 500, 440, 490, 470],
            "weight_diff": [0, 2, -4, 0, 6, -2],
            "weight_diff_sign": ["+", "+", "-", "+", "+", "-"],
            "horse_age": [3, 4, 3, 5, 3, 4],
            "horse_sex_cd": ["1", "1", "2", "1", "1", "2"],
            "track_cd": ["10", "10", "10", "10", "10", "10"],
            "track_condition_cd": ["1", "1", "1", "1", "1", "1"],
            "course_cd": ["06", "06", "06", "06", "06", "06"],
            "grade_cd": ["", "", "", "", "", ""],
            "odds": [5.0, 10.0, 3.0, 20.0, 8.0, 15.0],
            "odds_t30": [5.0, 10.0, 3.0, 20.0, 8.0, 15.0],
            "popularity": [2, 4, 1, 6, 3, 5],
            "horse_win_rate": [0.2, 0.15, 0.3, 0.05, 0.1, 0.08],
            "horse_show_rate": [0.4, 0.3, 0.5, 0.2, 0.25, 0.22],
            "horse_total_starts": [10, 20, 8, 30, 15, 25],
            "horse_front_runner_prob": [0.1, 0.3, 0.5, 0.2, 0.6, 0.1],
            "horse_course_show_rate": [0.3, 0.2, 0.4, 0.1, 0.2, 0.15],
            "horse_course_starts": [3, 5, 2, 8, 4, 6],
            "horse_race_count": [10, 20, 8, 30, 15, 25],
            "jockey_career_win_rate": [0.1] * n,
            "jockey_career_starts": [500] * n,
            "jockey_year_win_rate": [0.08] * n,
            "jockey_year_starts": [100] * n,
            "jockey_course_win_rate": [0.12] * n,
            "jockey_course_starts": [50] * n,
            "trainer_career_win_rate": [0.1] * n,
            "trainer_career_starts": [300] * n,
            "weather_cd": ["1", "1", "1", "1", "1", "1"],
            "running_style_type": ["1", "2", "3", "4", "1", "2"],
            "jockey_cd": ["J1", "J2", "J3", "J1", "J2", "J3"],
            "trainer_cd": ["T1", "T1", "T2", "T2", "T1", "T2"],
        }
    )


class TestSyntheticFeatureColumns:
    """get_feature_columns(include_synthetic=True) の検証."""

    def test_synthetic_columns_included(self) -> None:
        cols = get_feature_columns(include_synthetic=True)
        for name in ["weather_ord", "running_style_ord", "market_consensus", "weight_per_distance", "odds_deviation"]:
            assert name in cols, f"{name} が include_synthetic=True の結果に含まれていない"

    def test_synthetic_columns_excluded_by_default(self) -> None:
        cols = get_feature_columns(include_synthetic=False)
        for name in ["weather_ord", "running_style_ord", "market_consensus", "weight_per_distance", "odds_deviation"]:
            assert name not in cols, f"{name} が include_synthetic=False の結果に含まれている"


class TestBuildFeaturesMinimalPathNullAlignment:
    """軽量 DataFrame 相当(拡張統計列なし)でも欠損は 0 埋めにならないこと."""

    def test_condition_distance_turn_vs_overall_nan_without_expanded_columns(
        self, minimal_race_df: pd.DataFrame
    ) -> None:
        for col in (
            "horse_condition_show_rate",
            "horse_distance_show_rate",
            "horse_turn_show_rate",
        ):
            assert col not in minimal_race_df.columns
        out = build_features(minimal_race_df)
        assert out["condition_vs_overall"].isna().all()
        assert out["distance_vs_overall"].isna().all()
        assert out["turn_vs_overall"].isna().all()

    def test_horse_stalker_closer_prob_nan_without_running_style_counts(self, minimal_race_df: pd.DataFrame) -> None:
        assert "horse_running_style_stalker" not in minimal_race_df.columns
        assert "horse_running_style_closer" not in minimal_race_df.columns
        out = build_features(minimal_race_df)
        assert out["horse_stalker_prob"].isna().all()
        assert out["horse_closer_prob"].isna().all()

    def test_data_availability_flags_without_prev_or_expanded(self, minimal_race_df: pd.DataFrame) -> None:
        assert "prev_position" not in minimal_race_df.columns
        assert "horse_condition_show_rate" not in minimal_race_df.columns
        out = build_features(minimal_race_df)
        assert (out["has_prev_scalar_features"] == 0.0).all()
        assert (out["has_expanded_condition_stats"] == 0.0).all()

    def test_data_availability_flags_with_prev_and_expanded(self) -> None:
        n = 4
        df = pd.DataFrame(
            {
                "race_id": ["R1"] * n,
                "horse_number": [1, 2, 3, 4],
                "horse_cd": ["H1", "H2", "H3", "H4"],
                "race_date": pd.Timestamp("2024-06-01"),
                "post_final_position": [1, 2, 3, 4],
                "distance": [1600] * n,
                "starter_count": [n] * n,
                "bracket_number": [1, 2, 3, 4],
                "impost_weight": [57.0, 55.0, 56.0, 54.0],
                "body_weight": [480, 460, 500, 440],
                "weight_diff": [0, 2, -4, 0],
                "weight_diff_sign": ["+", "+", "-", "+"],
                "horse_age": [3, 4, 3, 5],
                "horse_sex_cd": ["1", "1", "2", "1"],
                "track_cd": ["10"] * n,
                "track_condition_cd": ["1"] * n,
                "course_cd": ["06"] * n,
                "grade_cd": [""] * n,
                "odds": [5.0, 10.0, 3.0, 20.0],
                "odds_t30": [5.0, 10.0, 3.0, 20.0],
                "popularity": [2, 4, 1, 6],
                "horse_win_rate": [0.2, 0.15, 0.3, 0.05],
                "horse_show_rate": [0.4, 0.3, 0.5, 0.2],
                "horse_total_starts": [10, 20, 8, 30],
                "horse_front_runner_prob": [0.1, 0.3, 0.5, 0.2],
                "horse_course_show_rate": [0.3, 0.2, 0.4, 0.1],
                "horse_course_starts": [3, 5, 2, 8],
                "horse_race_count": [10, 20, 8, 30],
                "jockey_career_win_rate": [0.1] * n,
                "jockey_career_starts": [500] * n,
                "jockey_year_win_rate": [0.08] * n,
                "jockey_year_starts": [100] * n,
                "jockey_course_win_rate": [0.12] * n,
                "jockey_course_starts": [50] * n,
                "trainer_career_win_rate": [0.1] * n,
                "trainer_career_starts": [300] * n,
                "weather_cd": ["1"] * n,
                "running_style_type": ["1", "2", "3", "4"],
                "jockey_cd": ["J1", "J2", "J3", "J1"],
                "trainer_cd": ["T1", "T1", "T2", "T2"],
                "prev_position": [2.0, np.nan, 5.0, 1.0],
                "horse_condition_show_rate": [0.25, 0.1, np.nan, 0.4],
            }
        )
        out = build_features(df)
        assert out.loc[0, "has_prev_scalar_features"] == 1.0
        assert out.loc[1, "has_prev_scalar_features"] == 0.0
        assert out.loc[0, "has_expanded_condition_stats"] == 1.0
        assert out.loc[2, "has_expanded_condition_stats"] == 0.0


class TestBuildFeaturesExplicitInteractions:
    """仮説 3: field_strength / relative_ability / interval_days の明示相互作用."""

    def test_norm_field_and_interval_cross_present(self, minimal_race_df: pd.DataFrame) -> None:
        out = build_features(minimal_race_df)
        assert "relative_ability_norm_field" in out.columns
        assert "interval_x_relative_ability" in out.columns
        assert out["relative_ability_norm_field"].notna().any()
        assert out["interval_x_relative_ability"].isna().all()


class TestBuildFeaturesSynthetic:
    """build_features() が合成特徴量を正しく生成することの検証."""

    def test_weather_ord_present(self, minimal_race_df: pd.DataFrame) -> None:
        result = build_features(minimal_race_df)
        assert "weather_ord" in result.columns
        assert result["weather_ord"].notna().all()

    def test_running_style_ord_mapped(self, minimal_race_df: pd.DataFrame) -> None:
        result = build_features(minimal_race_df)
        assert "running_style_ord" in result.columns
        values = result["running_style_ord"].unique()
        assert len(values) > 1, "running_style_type の異なる値が区別されていない"

    def test_market_consensus_per_race(self, minimal_race_df: pd.DataFrame) -> None:
        result = build_features(minimal_race_df)
        assert "market_consensus" in result.columns
        consensus_values = result["market_consensus"]
        assert consensus_values.notna().all()
        assert (consensus_values == consensus_values.iloc[0]).all(), (
            "同一レース内の market_consensus はレース単位の値であるため全馬同一であるべき"
        )

    def test_odds_deviation_sums_near_zero(self, minimal_race_df: pd.DataFrame) -> None:
        result = build_features(minimal_race_df)
        assert "odds_deviation" in result.columns
        race_sum = result.groupby("race_id")["odds_deviation"].sum()
        np.testing.assert_allclose(race_sum.values, 0.0, atol=1e-10)

    def test_weight_per_distance_positive(self, minimal_race_df: pd.DataFrame) -> None:
        result = build_features(minimal_race_df)
        assert "weight_per_distance" in result.columns
        assert (result["weight_per_distance"] > 0).all()
        expected = 57.0 / 1600 * 1000
        np.testing.assert_allclose(result.iloc[0]["weight_per_distance"], expected, rtol=1e-4)

    def test_course_physics_columns_normalized(self, minimal_race_df: pd.DataFrame) -> None:
        """courses 由来列があるとき Tier 2-4 の正規化・序数化が期待どおりであること。"""
        df = minimal_race_df.copy()
        df["straight_distance"] = 400.0
        df["elevation_diff"] = 3.0
        df["rotation_direction"] = "Right"
        df["full_gate"] = 18
        result = build_features(df)
        np.testing.assert_allclose(result["straight_distance_norm"].iloc[0], 1.0)
        np.testing.assert_allclose(result["elevation_diff_norm"].iloc[0], 1.0)
        assert result["rotation_direction_ord"].iloc[0] == 1.0
        np.testing.assert_allclose(result["full_gate_norm"].iloc[0], 1.0)

    def test_prev_odds_anomaly_pilot_columns(self, minimal_race_df: pd.DataFrame) -> None:
        """prev_odds_anomaly から prev_oa_* パイロット列が付くこと。"""
        df = minimal_race_df.copy()
        sample = {
            "overall_trend": 0.1,
            "day_change": 0.2,
            "popularity_shift": -1,
            "snapshots": {"t6": 6.5},
        }
        df["prev_odds_anomaly"] = [sample] * len(df)
        result = build_features(df)
        np.testing.assert_allclose(result["prev_oa_overall_trend"].iloc[0], 0.1)
        np.testing.assert_allclose(result["prev_oa_day_change"].iloc[0], 0.2)
        assert result["prev_oa_popularity_shift"].iloc[0] == -1.0
        np.testing.assert_allclose(result["prev_oa_snapshots_t6"].iloc[0], 6.5)
