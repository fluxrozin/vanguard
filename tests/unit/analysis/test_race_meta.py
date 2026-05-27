"""race-meta 層の単体テスト (Plan §5.9 / runbook §9)."""

from __future__ import annotations

import pytest

from vanguard.analysis.race_meta import PACE_SCENARIO_LABELS, predict_race_meta


def test_predict_race_meta_returns_all_keys() -> None:
    result = predict_race_meta(
        {"n_horses": 16, "track_type": 1, "distance": 1600},
        use_cached_models=False,
    )
    assert set(result.keys()) == {
        "pace_scenario_prob",
        "pace_controller_horse_idx",
        "pace_controller_strength",
        "track_bias_pred",
    }


def test_pace_scenario_prob_sums_to_one() -> None:
    result = predict_race_meta({"n_horses": 12, "starter_count": 12}, use_cached_models=False)
    probs = result["pace_scenario_prob"]
    assert set(probs.keys()) == set(PACE_SCENARIO_LABELS)
    assert abs(sum(probs.values()) - 1.0) < 1e-9


def test_predict_race_meta_rejects_empty_features() -> None:
    with pytest.raises(ValueError, match="race_features が空"):
        predict_race_meta({})
