"""推論欠損列 fail-loud (M-24) のテスト."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from pytest_mock import MockerFixture


def _setup_models_dir(tmp_path: Path, feature_cols: list[str]) -> Path:
    import joblib
    import lightgbm as lgb

    rng = np.random.default_rng(0)
    model = lgb.LGBMClassifier(n_estimators=5, verbosity=-1)
    x_train = pd.DataFrame(rng.random((40, len(feature_cols))), columns=feature_cols)
    y_train = (rng.random(40) > 0.5).astype(int)
    model.fit(x_train, y_train)

    models_dir = tmp_path / "models"
    models_dir.mkdir()
    joblib.dump(model, models_dir / "stage1_model.joblib")
    joblib.dump({"calibrator": None, "method": "none"}, models_dir / "stage1_calibrator.joblib")
    joblib.dump({"te_maps": {}, "global_mean": 0.1}, models_dir / "stage1_te_maps.joblib")
    (models_dir / "stage1_feature_columns.json").write_text(json.dumps(feature_cols), encoding="utf-8")
    return models_dir


def test_predict_race_warns_when_missing_ratio_below_threshold(tmp_path: Path, mocker: MockerFixture) -> None:
    from vanguard.services.inference_engine import invalidate_cache, predict_race
    from vanguard.services.realtime_features import SingleRaceFeaturesBuildResult

    invalidate_cache()
    cols = [f"f{i}" for i in range(20)]
    models_dir = _setup_models_dir(tmp_path, cols)
    present = cols[:-1]
    mock_feat_df = pd.DataFrame(
        {
            "race_id": ["R1"],
            "horse_number": [1],
            "horse_cd": ["H1"],
            **{c: [0.1] for c in present},
        }
    )

    mocker.patch("vanguard.services.inference_engine._resolve_models_dir", return_value=models_dir)
    mocker.patch(
        "vanguard.services.inference_engine.build_single_race_features",
        return_value=SingleRaceFeaturesBuildResult(mock_feat_df),
    )
    warn = mocker.patch("vanguard.services.inference_engine.logger.warning")

    result = predict_race("R1")
    assert result.predictions is not None
    warn.assert_any_call(
        "推論に欠損特徴列がある",
        race_id="R1",
        missing_count=1,
        missing_ratio=0.05,
        missing_sample=[cols[-1]],
    )


def test_predict_race_fails_when_missing_ratio_exceeds_threshold(tmp_path: Path, mocker: MockerFixture) -> None:
    from vanguard.services.inference_engine import invalidate_cache, predict_race
    from vanguard.services.realtime_features import SingleRaceFeaturesBuildResult

    invalidate_cache()
    cols = ["f1", "f2", "f3"]
    models_dir = _setup_models_dir(tmp_path, cols)
    mock_feat_df = pd.DataFrame(
        {
            "race_id": ["R1"],
            "horse_number": [1],
            "horse_cd": ["H1"],
            "f1": [0.1],
            "f2": [0.2],
        }
    )

    mocker.patch("vanguard.services.inference_engine._resolve_models_dir", return_value=models_dir)
    mocker.patch(
        "vanguard.services.inference_engine.build_single_race_features",
        return_value=SingleRaceFeaturesBuildResult(mock_feat_df),
    )

    result = predict_race("R1")
    assert result.predictions is None
    assert result.failure_code == "missing_features"
