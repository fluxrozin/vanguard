"""race-meta ablation の単体テスト (DB 非依存)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.race_meta_ablation import run_all_pace_ablations, run_pace_scenario_ablation
from vanguard.analysis.race_meta_train import aggregate_race_meta_frame


def _synthetic_horse_df(n_races: int = 30) -> pd.DataFrame:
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


def test_run_pace_scenario_ablation_returns_brier() -> None:
    """単一 ablation で有限 Brier が返ること."""
    race_df = aggregate_race_meta_frame(_synthetic_horse_df())
    result = run_pace_scenario_ablation(race_df, "baseline_5class", n_splits=3)
    assert np.isfinite(result["pace_scenario_brier"])


def test_run_all_pace_ablations_covers_variants() -> None:
    """全 ablation 種別が実行されること."""
    race_df = aggregate_race_meta_frame(_synthetic_horse_df(n_races=8))
    results = run_all_pace_ablations(race_df, n_splits=2)
    kinds = {r["kind"] for r in results}
    assert "baseline_5class" in kinds
    assert "merge_3class_fast_middle_slow" in kinds
    assert len(results) == 6
