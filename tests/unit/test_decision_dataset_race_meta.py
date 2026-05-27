"""Decision dataset への race-meta JOIN."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.decision_contract import (
    LABEL_REALIZED_PROFIT_UNITS,
    PACE_CONTROLLER_STRENGTH_COLUMN,
    pace_scenario_prob_column,
)
from vanguard.analysis.decision_dataset import (
    aggregate_race_features_from_predictions,
    build_decision_dataset_from_predictions,
    join_race_meta_columns_to_decision_dataset,
)
from vanguard.analysis.decision_race_meta_wiring import decision_race_meta_column_names
from vanguard.analysis.race_meta import PACE_SCENARIO_LABELS


def _sample_predictions() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2", "R2"],
            "horse_number": [1, 2, 1, 2],
            "pred_proba": [0.6, 0.4, 0.5, 0.3],
            "odds": [2.0, 5.0, 3.0, 6.0],
            "target_win": [1, 0, 0, 0],
            "win_payout": [190, 0, 0, 0],
            "distance": [1600, 1600, 2000, 2000],
            "starter_count": [2, 2, 2, 2],
            "horse_front_runner_prob": [0.7, 0.1, 0.2, 0.2],
        }
    )


def test_aggregate_race_features_from_predictions() -> None:
    """race_id 単位集約で n_front_runners が合算されること."""
    pred = _sample_predictions()
    by_race = aggregate_race_features_from_predictions(pred)
    assert set(by_race.keys()) == {"R1", "R2"}
    assert by_race["R1"]["n_front_runners"] == pytest.approx(0.8)
    assert by_race["R1"]["starter_count"] == 2


def test_build_decision_dataset_include_race_meta() -> None:
    """include_race_meta で race-meta 列が broadcast されること."""
    pred = _sample_predictions()
    out = build_decision_dataset_from_predictions(pred, include_race_meta=True)
    for col in decision_race_meta_column_names():
        assert col in out.columns
    r1_rows = out.loc[out["race_id"] == "R1", pace_scenario_prob_column("MIDDLE")]
    assert r1_rows.nunique() == 1
    assert out.loc[out["race_id"] == "R1", PACE_CONTROLLER_STRENGTH_COLUMN].iloc[0] == pytest.approx(0.4)
    label_idx = list(out.columns).index(LABEL_REALIZED_PROFIT_UNITS)
    race_meta_idx = list(out.columns).index(pace_scenario_prob_column("HIGH"))
    assert race_meta_idx < label_idx


def test_join_race_meta_columns_preserves_row_count() -> None:
    """JOIN 後も行数が変わらないこと."""
    pred = _sample_predictions()
    base = build_decision_dataset_from_predictions(pred)
    joined = join_race_meta_columns_to_decision_dataset(base, pred)
    assert len(joined) == len(base)
    for label in PACE_SCENARIO_LABELS:
        col = pace_scenario_prob_column(label)
        assert joined[col].notna().all()
