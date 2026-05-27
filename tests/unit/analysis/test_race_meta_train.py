"""race-meta 学習パイプラインの単体テスト (DB 非依存)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.race_meta_train import aggregate_race_meta_frame, train_race_meta_models


def _synthetic_horse_df(n_races: int = 24) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for i in range(n_races):
        race_id = f"2024010{i % 7 + 1:02d}{i % 12 + 1:02d}"
        race_date = pd.Timestamp("2024-01-01") + pd.Timedelta(days=i * 7)
        for horse in range(1, 9):
            rows.append(
                {
                    "race_id": race_id,
                    "race_date": race_date,
                    "distance": 1600,
                    "track_type": 0,
                    "track_condition_ord": 0,
                    "grade_ord": 3,
                    "weather_ord": 0,
                    "starter_count": 8,
                    "bracket_number": horse,
                    "horse_number": horse,
                    "horse_front_runner_prob": 0.2 if horse <= 2 else 0.05,
                    "horse_stalker_prob": 0.15,
                    "horse_closer_prob": 0.1,
                    "pace_pressure": 0.4,
                    "field_strength": 0.12,
                    "straight_distance_norm": 0.8,
                    "elevation_diff": 2.0,
                    "post_final_position": horse,
                    "post_time_sec": 96.0 + horse * 0.3,
                    "post_last_3f_time": 34.0 + horse * 0.1,
                    "post_position_3c": horse,
                }
            )
    return pd.DataFrame(rows)


def test_aggregate_race_meta_frame_produces_labels() -> None:
    """レース集約で pace_scenario / track_bias ラベルが付くこと."""
    race_df = aggregate_race_meta_frame(_synthetic_horse_df())
    assert not race_df.empty
    assert "pace_scenario" in race_df.columns
    assert "track_bias_inner_outer" in race_df.columns


def test_train_race_meta_models_oof_metrics() -> None:
    """合成データで OOF メトリクスが返ること."""
    race_df = aggregate_race_meta_frame(_synthetic_horse_df(n_races=30))
    result = train_race_meta_models(race_df, n_splits=3)
    assert result["status"] == "trained"
    assert "pace_scenario_brier" in result["oof_metrics"]
    assert np.isfinite(result["oof_metrics"]["pace_scenario_brier"])
