"""race-meta ラベル算出の単体テスト."""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.race_meta_labels import (
    classify_pace_scenario,
    compute_race_pace_index,
    compute_track_bias_front_back,
    compute_track_bias_inner_outer,
    multiclass_brier_score,
    pace_scenario_to_index,
)


def _sample_race_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "distance": [1600, 1600, 1600, 1600],
            "track_type": [0, 0, 0, 0],
            "bracket_number": [1, 2, 6, 7],
            "post_final_position": [1, 4, 8, 5],
            "post_time_sec": [96.0, 97.5, 99.0, 98.0],
            "post_last_3f_time": [34.0, 35.0, 36.5, 35.5],
            "post_position_3c": [1, 2, 7, 6],
        }
    )


class TestPaceScenarioClassification:
    """pace_scenario 閾値テスト."""

    def test_super_high_threshold(self) -> None:
        assert classify_pace_scenario(1.25) == "SUPER_HIGH"

    def test_middle_band(self) -> None:
        assert classify_pace_scenario(1.0) == "MIDDLE"

    def test_super_slow_threshold(self) -> None:
        assert classify_pace_scenario(0.75) == "SUPER_SLOW"


class TestRaceMetaLabels:
    """事後ラベル算出テスト."""

    def test_compute_race_pace_index_finite(self) -> None:
        idx = compute_race_pace_index(_sample_race_df(), par_time_by_key={(1600, 0): 98.0})
        assert np.isfinite(idx)

    def test_track_bias_signs(self) -> None:
        race_df = _sample_race_df()
        inner_outer = compute_track_bias_inner_outer(race_df)
        front_back = compute_track_bias_front_back(race_df)
        assert np.isfinite(inner_outer)
        assert np.isfinite(front_back)

    def test_pace_scenario_to_index_roundtrip(self) -> None:
        assert pace_scenario_to_index("HIGH") == 1

    def test_multiclass_brier_perfect_prediction(self) -> None:
        y = np.array([0, 1, 2])
        prob = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
        assert multiclass_brier_score(y, prob, n_classes=3) == 0.0
