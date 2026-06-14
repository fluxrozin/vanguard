"""リアルタイム前走・トレンド結合のユニットテスト."""

from __future__ import annotations

from datetime import date

import pandas as pd

from vanguard.services.realtime_features import _merge_previous_race_features


def test_merge_previous_race_features_adds_scalar_and_trend_columns() -> None:
    """前走スカラーと複数走トレンド列が結合されること."""
    race_date = date(2026, 6, 13)
    df = pd.DataFrame(
        {
            "race_id": ["202606130211"],
            "horse_cd": ["H001"],
            "horse_number": [1],
            "race_date": [race_date],
            "grade_cd": ["A"],
        }
    )
    prev_rows: list[dict[str, object]] = [
        {
            "horse_cd": "H001",
            "target_race_date": race_date,
            "prev_position": 3,
            "prev_last_3f": 35.2,
            "prev_speed_nishida": 52.0,
            "prev_grade_cd": "B",
            "prev_rank": 1,
        },
        {
            "horse_cd": "H001",
            "target_race_date": race_date,
            "prev_position": 5,
            "prev_last_3f": 36.1,
            "prev_speed_nishida": 50.0,
            "prev_grade_cd": "C",
            "prev_rank": 2,
        },
    ]

    merged = _merge_previous_race_features(df, prev_rows, race_id="202606130211")

    assert merged.loc[0, "prev_position"] == 3
    assert merged.loc[0, "prev_grade_cd"] == "B"
    assert pd.notna(merged.loc[0, "speed_trend_3r"])
    assert pd.notna(merged.loc[0, "avg_speed_3r"])
    assert "target_race_date" not in merged.columns


def test_merge_previous_race_features_empty_prev_keeps_frame() -> None:
    """前走 0 件でも出走行は維持されること."""
    race_date = date(2026, 6, 13)
    df = pd.DataFrame(
        {
            "race_id": ["202606130505"],
            "horse_cd": ["H002"],
            "horse_number": [2],
            "race_date": [race_date],
        }
    )

    merged = _merge_previous_race_features(df, [], race_id="202606130505")

    assert len(merged) == 1
    assert pd.isna(merged.loc[0, "prev_position"])
    assert pd.isna(merged.loc[0, "prev_last_3f"])
    assert pd.isna(merged.loc[0, "prev_speed_nishida"])
