"""EXP-AI-PR-01 Phase 2: features.py / get_feature_columns 統合テスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.features import build_features, get_feature_columns
from vanguard.analysis.horse_pagerank import HORSE_PAGERANK_FEATURE_COLUMNS


@pytest.fixture
def minimal_race_df() -> pd.DataFrame:
    """build_features(include_horse_pagerank=True) が動作する最小 DataFrame."""
    n = 4
    return pd.DataFrame(
        {
            "race_id": ["R1"] * n,
            "horse_number": list(range(1, n + 1)),
            "horse_cd": [f"H{i}" for i in range(1, n + 1)],
            "race_date": pd.Timestamp("2024-06-01"),
            "post_final_position": [1, 2, 3, 4],
            "distance": [1600] * n,
            "starter_count": [n] * n,
            "bracket_number": list(range(1, n + 1)),
            "impost_weight": [57.0, 55.0, 56.0, 54.0],
            "body_weight": [480, 460, 500, 440],
            "weight_diff": [0, 2, -4, 0],
            "weight_diff_sign": ["+", "+", "-", "+"],
            "horse_age": [3, 4, 3, 5],
            "horse_sex_cd": ["1", "1", "2", "1"],
            "track_cd": ["10", "10", "10", "10"],
            "track_condition_cd": ["1", "1", "1", "1"],
            "course_cd": ["06", "06", "06", "06"],
            "grade_cd": ["", "", "", ""],
            "odds": [5.0, 10.0, 3.0, 20.0],
            "odds_t30": [5.0, 10.0, 3.0, 20.0],
            "popularity": [2, 4, 1, 3],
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
            "weather_cd": ["1", "1", "1", "1"],
            "running_style_type": ["1", "2", "3", "4"],
            "jockey_cd": ["J1", "J2", "J3", "J1"],
            "trainer_cd": ["T1", "T1", "T2", "T2"],
        }
    )


def test_get_feature_columns_horse_pagerank_off_by_default() -> None:
    """既定では PageRank 列はホワイトリストに含まれないこと."""
    cols = get_feature_columns(layer1_pure=True)
    for name in HORSE_PAGERANK_FEATURE_COLUMNS:
        assert name not in cols


def test_get_feature_columns_horse_pagerank_when_enabled() -> None:
    """include_horse_pagerank=True で 2 列がホワイトリストに入ること."""
    cols = get_feature_columns(layer1_pure=True, include_horse_pagerank=True)
    for name in HORSE_PAGERANK_FEATURE_COLUMNS:
        assert name in cols


def test_build_features_attaches_pagerank_when_enabled(minimal_race_df: pd.DataFrame) -> None:
    """include_horse_pagerank=True で build_features が 2 列を付与すること."""
    out = build_features(minimal_race_df, include_horse_pagerank=True)
    for name in HORSE_PAGERANK_FEATURE_COLUMNS:
        assert name in out.columns


def test_build_features_skips_pagerank_by_default(minimal_race_df: pd.DataFrame) -> None:
    """既定では PageRank 列を付与しないこと."""
    out = build_features(minimal_race_df)
    for name in HORSE_PAGERANK_FEATURE_COLUMNS:
        assert name not in out.columns
