"""race-meta 推論 (Phase 2 モデル接続) の単体テスト."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.race_meta import PACE_SCENARIO_LABELS, predict_race_meta
from vanguard.analysis.race_meta_inference import (
    compute_pace_controller,
    invalidate_race_meta_model_cache,
    load_race_meta_model_bundle,
    predict_race_meta_with_models,
    race_features_to_matrix,
)
from vanguard.analysis.race_meta_train import RACE_META_FEATURE_COLUMNS, train_race_meta_models


def _synthetic_race_df(n_races: int = 20) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for i in range(n_races):
        rows.append(
            {
                "race_id": f"2024010{i % 7 + 1:02d}{i % 12 + 1:02d}",
                "race_date": pd.Timestamp("2024-01-01") + pd.Timedelta(days=i * 7),
                "distance": 1600,
                "starter_count": 8,
                "track_type": 0,
                "track_condition_ord": 0,
                "grade_ord": 3,
                "weather_ord": 0,
                "pace_pressure": 0.4,
                "field_strength": 0.12,
                "n_front_runners": 1.6,
                "sum_stalker_prob": 1.2,
                "sum_closer_prob": 0.8,
                "straight_distance_norm": 0.8,
                "elevation_diff_norm": 0.1,
                "pace_scenario": "MIDDLE" if i % 3 else "HIGH",
                "track_bias_inner_outer": 0.05,
                "track_bias_front_back": -0.03,
            }
        )
    return pd.DataFrame(rows)


def test_load_race_meta_model_bundle_missing_returns_none(tmp_path: Path) -> None:
    """pickle 未配置時は None を返すこと."""
    assert load_race_meta_model_bundle(tmp_path) is None


def test_predict_race_meta_with_trained_models(tmp_path: Path) -> None:
    """学習済み pickle 接続で非一様 pace 分布が得られること."""
    race_df = _synthetic_race_df()
    model_dir = tmp_path / "models"
    train_race_meta_models(race_df, n_splits=2, model_output_dir=model_dir)
    bundle = load_race_meta_model_bundle(model_dir)
    assert bundle is not None

    features: dict[str, object] = {col: race_df.iloc[0][col] for col in RACE_META_FEATURE_COLUMNS}
    features["n_horses"] = int(race_df.iloc[0]["starter_count"])
    pred = predict_race_meta_with_models(features, bundle)
    probs = pred["pace_scenario_prob"]
    assert set(probs.keys()) == set(PACE_SCENARIO_LABELS)
    assert abs(sum(probs.values()) - 1.0) < 1e-6
    assert not np.allclose(list(probs.values()), 1.0 / len(PACE_SCENARIO_LABELS))


def test_predict_race_meta_uses_bundle_override(tmp_path: Path) -> None:
    """``model_bundle`` 指定でキャッシュなし推論できること."""
    race_df = _synthetic_race_df()
    model_dir = tmp_path / "models"
    train_race_meta_models(race_df, n_splits=2, model_output_dir=model_dir)
    bundle = load_race_meta_model_bundle(model_dir)
    assert bundle is not None
    invalidate_race_meta_model_cache()

    features: dict[str, object] = {col: 0.0 for col in RACE_META_FEATURE_COLUMNS}
    features.update({"starter_count": 10, "n_horses": 10, "n_front_runners": 3.0})
    pred = predict_race_meta(features, model_bundle=bundle, use_cached_models=False)
    assert pred["pace_controller_strength"] == pytest.approx(0.3)


def test_compute_pace_controller_from_front_runners() -> None:
    """n_front_runners / starter_count で controller strength を算出すること."""
    idx, strength = compute_pace_controller({"starter_count": 10, "n_front_runners": 8.0})
    assert idx == 0
    assert strength == pytest.approx(0.8)


def test_race_features_to_matrix_column_order() -> None:
    """特徴量行列が学習列順と一致すること."""
    features: dict[str, object] = {col: float(i) for i, col in enumerate(RACE_META_FEATURE_COLUMNS)}
    matrix = race_features_to_matrix(features)
    assert list(matrix.columns) == list(RACE_META_FEATURE_COLUMNS)
