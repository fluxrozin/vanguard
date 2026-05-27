"""Decision v0.2 列組み立ての単体テスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.decision_contract import (
    IMPLIED_PROB_NORMALIZED_COLUMN,
    KL_ZONE_MULTIPLIER_COLUMN,
    RANK_RATIO_COLUMN,
    SIGNED_KL_COLUMN,
    ZONE_LABEL_COLUMN,
    decision_dataset_v0_2_column_order,
    decision_dataset_v0_2_race_meta_column_order,
)
from vanguard.analysis.decision_dataset import (
    build_decision_dataset_from_predictions,
)
from vanguard.analysis.decision_read_shadow import evaluate_decision_read_shadow_from_predictions


def _sample_predictions() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2", "R2"],
            "horse_number": [1, 2, 1, 2],
            "pred_proba": [0.35, 0.15, 0.40, 0.10],
            "odds": [2.5, 8.0, 3.0, 12.0],
            "popularity": [1, 2, 1, 2],
            "target_win": [1, 0, 0, 0],
            "win_payout": [240, 0, 0, 0],
            "distance": [1600, 1600, 2000, 2000],
            "starter_count": [2, 2, 2, 2],
            "horse_front_runner_prob": [0.8, 0.1, 0.2, 0.1],
            "horse_stalker_prob": [0.1, 0.7, 0.5, 0.2],
            "horse_closer_prob": [0.1, 0.2, 0.3, 0.7],
        }
    )


def test_build_decision_dataset_v0_2_columns() -> None:
    """include_v0_2_extras で doctrine 列が非欠損で出力されること."""
    pred = _sample_predictions()
    out = build_decision_dataset_from_predictions(pred, include_v0_2_extras=True)
    assert list(out.columns) == decision_dataset_v0_2_column_order()
    assert out[RANK_RATIO_COLUMN].notna().all()
    assert out[ZONE_LABEL_COLUMN].isin(["A", "B", "C"]).all()
    assert out[IMPLIED_PROB_NORMALIZED_COLUMN].notna().all()
    assert out[SIGNED_KL_COLUMN].notna().all()
    assert out[KL_ZONE_MULTIPLIER_COLUMN].notna().all()


def test_build_decision_dataset_v0_2_with_race_meta() -> None:
    """v0.2 + race-meta の列順が契約どおりであること."""
    pred = _sample_predictions()
    out = build_decision_dataset_from_predictions(
        pred,
        include_v0_2_extras=True,
        include_race_meta=True,
    )
    assert list(out.columns) == decision_dataset_v0_2_race_meta_column_order()


def test_compute_v0_2_doctrine_favorite_is_zone_a() -> None:
    """1 番人気 (4 頭立て) は rank_ratio <= 0.25 で Zone A になること."""
    pred = pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R1", "R1"],
            "horse_number": [1, 2, 3, 4],
            "pred_proba": [0.35, 0.25, 0.20, 0.20],
            "odds": [2.5, 5.0, 8.0, 10.0],
            "popularity": [1, 2, 3, 4],
            "target_win": [0, 0, 0, 0],
            "win_payout": [0, 0, 0, 0],
        }
    )
    out = build_decision_dataset_from_predictions(pred, include_v0_2_extras=True)
    fav = out.loc[out["horse_number"] == 1].iloc[0]
    assert fav[ZONE_LABEL_COLUMN] == "A"
    assert fav[RANK_RATIO_COLUMN] == pytest.approx(0.25)


def test_evaluate_decision_read_shadow_from_predictions() -> None:
    """READ 01/02 Shadow 集計が実行できること."""
    pred = _sample_predictions()
    result = evaluate_decision_read_shadow_from_predictions(pred)
    shadow = result["decision_read_shadow"]
    assert shadow["n_rows"] == 4
    assert isinstance(shadow["read_01_fired"], int)
    assert isinstance(shadow["read_02_fired"], int)
