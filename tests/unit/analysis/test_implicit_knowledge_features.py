"""暗黙知特徴量 (P8) の単体テスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.implicit_knowledge_features import (
    BODY_WEIGHT_Z_3RUNS_COLUMN,
    DISTANCE_CHANGE_SIGNED_COLUMN,
    FORM_PEAK_INDEX_COLUMN,
    JOCKEY_CHANGE_DIRECTION_COLUMN,
    PREV_TIME_DELTA_COLUMN,
    REST_PATTERN_COLUMN,
    STYLE_CONSISTENCY_COLUMN,
    build_body_weight_z_3runs_stats,
    build_form_peak_index_stats,
    build_jockey_win_rate_lookup,
    build_style_consistency_stats,
    categorize_rest_pattern,
    merge_body_weight_z_3runs,
    merge_distance_change_signed,
    merge_form_peak_index,
    merge_jockey_change_direction,
    merge_prev_time_delta,
    merge_rest_pattern,
    merge_style_consistency,
)


def test_build_body_weight_z_3runs_stats_and_merge() -> None:
    all_prev = pd.DataFrame(
        {
            "horse_cd": ["H1", "H1", "H1", "H2"],
            "target_race_date": ["2024-01-10"] * 3 + ["2024-01-10"],
            "prev_rank": [1, 2, 3, 1],
            "prev_body_weight": [480.0, 470.0, 460.0, 500.0],
        }
    )
    stats = build_body_weight_z_3runs_stats(all_prev)
    assert len(stats) == 2

    main = pd.DataFrame(
        {
            "horse_cd": ["H1", "H2"],
            "race_date": ["2024-01-10", "2024-01-10"],
            "body_weight": [490.0, 510.0],
        }
    )
    out = merge_body_weight_z_3runs(main, stats)
    assert BODY_WEIGHT_Z_3RUNS_COLUMN in out.columns
    z_h1 = float(out.loc[out["horse_cd"] == "H1", BODY_WEIGHT_Z_3RUNS_COLUMN].iloc[0])
    assert z_h1 > 0.0


def test_merge_body_weight_z_3runs_invalid_current() -> None:
    stats = pd.DataFrame(
        {
            "horse_cd": ["H1"],
            "target_race_date": ["2024-01-10"],
            "body_weight_mean_3runs": [480.0],
            "body_weight_std_3runs": [5.0],
        }
    )
    main = pd.DataFrame({"horse_cd": ["H1"], "race_date": ["2024-01-10"], "body_weight": [999.0]})
    out = merge_body_weight_z_3runs(main, stats)
    assert pd.isna(out[BODY_WEIGHT_Z_3RUNS_COLUMN].iloc[0])


def test_jockey_change_direction_same_jockey_is_zero() -> None:
    main = pd.DataFrame(
        {
            "horse_cd": ["H1"],
            "race_date": ["2024-01-10"],
            "jockey_cd": ["J1"],
            "jockey_year_win_rate": [0.15],
            "prev_jockey_cd": ["J1"],
        }
    )
    lookup = build_jockey_win_rate_lookup(main)
    out = merge_jockey_change_direction(main, lookup)
    assert float(out[JOCKEY_CHANGE_DIRECTION_COLUMN].iloc[0]) == 0.0


def test_jockey_change_direction_upgrade_is_positive() -> None:
    main = pd.DataFrame(
        {
            "horse_cd": ["H1", "H2"],
            "race_date": ["2024-01-10", "2024-01-10"],
            "jockey_cd": ["J_HIGH", "J_LOW"],
            "jockey_year_win_rate": [0.20, 0.10],
            "prev_jockey_cd": ["J_LOW", "J_LOW"],
        }
    )
    lookup = build_jockey_win_rate_lookup(main)
    out = merge_jockey_change_direction(main, lookup)
    direction = float(out.loc[out["horse_cd"] == "H1", JOCKEY_CHANGE_DIRECTION_COLUMN].iloc[0])
    assert direction == pytest.approx(0.10)


def test_merge_distance_change_signed_positive_extension() -> None:
    prev_dist = pd.DataFrame(
        {
            "horse_cd": ["H1"],
            "target_race_date": ["2024-01-10"],
            "prev_race_distance": [1600.0],
        }
    )
    main = pd.DataFrame(
        {
            "horse_cd": ["H1"],
            "race_date": ["2024-01-10"],
            "distance": [2000.0],
        }
    )
    out = merge_distance_change_signed(main, prev_dist)
    assert float(out[DISTANCE_CHANGE_SIGNED_COLUMN].iloc[0]) == pytest.approx(400.0)


def test_style_consistency_high_when_same_style() -> None:
    all_prev = pd.DataFrame(
        {
            "horse_cd": ["H1", "H1", "H1"],
            "target_race_date": ["2024-01-10"] * 3,
            "prev_rank": [1, 2, 3],
            "prev_running_style_type": ["3", "3", "3"],
        }
    )
    stats = build_style_consistency_stats(all_prev)
    main = pd.DataFrame({"horse_cd": ["H1"], "race_date": ["2024-01-10"]})
    out = merge_style_consistency(main, stats)
    assert float(out[STYLE_CONSISTENCY_COLUMN].iloc[0]) == pytest.approx(1.0)


def test_categorize_rest_pattern_buckets() -> None:
    days = pd.Series([14, 35, 90, 200])
    out = categorize_rest_pattern(days)
    assert out.tolist() == [0.0, 1.0, 2.0, 3.0]


def test_merge_rest_pattern_from_interval_days() -> None:
    main = pd.DataFrame({"horse_cd": ["H1"], "race_date": ["2024-01-10"], "interval_days": [35]})
    out = merge_rest_pattern(main)
    assert float(out[REST_PATTERN_COLUMN].iloc[0]) == 1.0


def test_merge_prev_time_delta_from_prev_column() -> None:
    main = pd.DataFrame(
        {
            "horse_cd": ["H1"],
            "race_date": ["2024-01-10"],
            "prev_time_behind_winner_sec": [1.5],
        }
    )
    out = merge_prev_time_delta(main)
    assert float(out[PREV_TIME_DELTA_COLUMN].iloc[0]) == pytest.approx(1.5)


def test_build_form_peak_index_at_peak() -> None:
    all_prev = pd.DataFrame(
        {
            "horse_cd": ["H1", "H1", "H1"],
            "target_race_date": ["2024-01-10"] * 3,
            "prev_rank": [1, 2, 3],
            "prev_speed_nishida": [110.0, 100.0, 95.0],
        }
    )
    stats = build_form_peak_index_stats(all_prev)
    main = pd.DataFrame({"horse_cd": ["H1"], "race_date": ["2024-01-10"]})
    out = merge_form_peak_index(main, stats)
    assert float(out[FORM_PEAK_INDEX_COLUMN].iloc[0]) == pytest.approx(1.0)


def test_build_form_peak_index_below_peak() -> None:
    all_prev = pd.DataFrame(
        {
            "horse_cd": ["H1", "H1"],
            "target_race_date": ["2024-01-10"] * 2,
            "prev_rank": [1, 2],
            "prev_speed_nishida": [90.0, 100.0],
        }
    )
    stats = build_form_peak_index_stats(all_prev)
    main = pd.DataFrame({"horse_cd": ["H1"], "race_date": ["2024-01-10"]})
    out = merge_form_peak_index(main, stats)
    assert float(out[FORM_PEAK_INDEX_COLUMN].iloc[0]) == pytest.approx(0.9)
