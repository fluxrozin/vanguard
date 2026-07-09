"""verify_cal_live_1_shadow_dual の単体テスト."""

from __future__ import annotations

from pathlib import Path

import joblib
from pytest_mock import MockerFixture
from scripts.verify_cal_live_1_shadow_dual import run_checks
from sklearn.linear_model import LogisticRegression


def test_run_checks_pass_with_shadow_dual(tmp_path: Path, mocker: MockerFixture) -> None:
    """成果物と env が揃えば shadow_dual 検証が PASS すること."""
    import lightgbm as lgb
    import numpy as np
    import pandas as pd

    models_dir = tmp_path / "models"
    models_dir.mkdir()
    x = pd.DataFrame(np.random.default_rng(1).random((40, 2)), columns=["f1", "f2"])
    y = (np.random.default_rng(1).random(40) > 0.5).astype(int)
    model = lgb.LGBMClassifier(n_estimators=3, verbosity=-1)
    model.fit(x, y)
    joblib.dump(model, models_dir / "stage1_model.joblib")
    joblib.dump({"calibrator": None, "method": "none"}, models_dir / "stage1_calibrator.joblib")
    joblib.dump({"te_maps": {}, "global_mean": 0.1}, models_dir / "stage1_te_maps.joblib")
    (models_dir / "stage1_feature_columns.json").write_text('["f1", "f2"]', encoding="utf-8")

    platt = LogisticRegression(C=1e10, solver="lbfgs", max_iter=200)
    platt.fit(np.array([[0.2], [0.8]]), np.array([0, 1]))
    joblib.dump(
        {
            "schema_version": 1,
            "default_calibrator": platt,
            "month_calibrators": {"2026-07": platt},
            "metadata": {},
        },
        models_dir / "stage1_calibrator_eval_lomo_platt.joblib",
    )

    manifest_dir = tmp_path / "monitoring" / "cal_live_1"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "cal_live_1_shadow_pilot_manifest.json").write_text("{}", encoding="utf-8")

    mocker.patch.dict(
        "os.environ",
        {
            "VANGUARD_STAGE1_CALIBRATION_LAYER": "shadow_dual",
            "VANGUARD_MODELS_DIR": str(models_dir),
        },
    )
    manifest_path = manifest_dir / "cal_live_1_shadow_pilot_manifest.json"
    mocker.patch("scripts.verify_cal_live_1_shadow_dual.DEFAULT_MANIFEST", manifest_path)

    results = run_checks(require_shadow_dual=True)
    assert all(r.passed for r in results)


def test_run_checks_fail_without_eval_artifact(tmp_path: Path, mocker: MockerFixture) -> None:
    """eval_lomo 成果物が無いと FAIL すること."""
    models_dir = tmp_path / "models"
    models_dir.mkdir()
    mocker.patch.dict("os.environ", {"VANGUARD_STAGE1_CALIBRATION_LAYER": "shadow_dual"})
    mocker.patch("scripts.verify_cal_live_1_shadow_dual._models_dir", return_value=models_dir)
    mocker.patch(
        "scripts.verify_cal_live_1_shadow_dual.DEFAULT_MANIFEST",
        tmp_path / "missing_manifest.json",
    )

    results = run_checks(require_shadow_dual=True)
    assert not all(r.passed for r in results)
