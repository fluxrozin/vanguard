"""profitability_runner の WF モデル保存 (canonical 反映) の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from vanguard.analysis.model import ModelArtifacts, WalkForwardResult
from vanguard.analysis.profitability_runner import (
    _profitability_export_wf_csv_bundle,
    _save_wf_model_artifacts,
)


def _minimal_model_artifacts() -> ModelArtifacts:
    rng = np.random.default_rng(0)
    x = pd.DataFrame(rng.random((40, 3)), columns=["f1", "f2", "f3"])
    y = (rng.random(40) > 0.5).astype(int)
    model = lgb.LGBMClassifier(n_estimators=5, verbosity=-1)
    model.fit(x, y)
    return ModelArtifacts(
        lgbm_model=model,
        calibrator=None,
        calibration_method="none",
        te_maps={"jockey_cd": pd.Series([0.1], index=["J1"])},
        te_global_mean=0.1,
        feature_columns=["f1", "f2", "f3"],
    )


def _minimal_wf(*, artifacts: ModelArtifacts) -> WalkForwardResult:
    return WalkForwardResult(
        predictions=pd.DataFrame({"race_id": ["R1"]}),
        fold_results=[],
        mean_logloss=0.5,
        mean_logloss_calibrated=0.5,
        feature_importances={"f1": 1.0},
        model_artifacts=artifacts,
    )


def test_save_wf_model_artifacts_skips_canonical_by_default(tmp_path: Path) -> None:
    """既定では canonical models を上書きしないこと."""
    canonical = tmp_path / "canonical"
    canonical.mkdir()
    (canonical / "stage1_feature_columns.json").write_text(json.dumps(["keep"]), encoding="utf-8")
    run_dir = tmp_path / "run"
    run_dir.mkdir()

    _save_wf_model_artifacts(
        _minimal_model_artifacts(),
        run_dir,
        promote_models_to_canonical=False,
        canonical_models_dir=canonical,
    )

    assert (run_dir / "models" / "stage1_model.joblib").is_file()
    assert json.loads((canonical / "stage1_feature_columns.json").read_text()) == ["keep"]


def test_save_wf_model_artifacts_promotes_when_requested(tmp_path: Path) -> None:
    """promote=true のとき canonical へ反映すること."""
    canonical = tmp_path / "canonical"
    run_dir = tmp_path / "run"
    run_dir.mkdir()

    _save_wf_model_artifacts(
        _minimal_model_artifacts(),
        run_dir,
        promote_models_to_canonical=True,
        canonical_models_dir=canonical,
    )

    assert (run_dir / "models" / "stage1_model.joblib").is_file()
    assert (canonical / "stage1_model.joblib").is_file()
    columns = json.loads((canonical / "stage1_feature_columns.json").read_text(encoding="utf-8"))
    assert columns == ["f1", "f2", "f3"]


def test_profitability_export_wf_csv_bundle_respects_promote_flag(tmp_path: Path) -> None:
    """export バンドルが promote フラグを WF 保存へ渡すこと."""
    canonical = tmp_path / "canonical"
    canonical.mkdir()
    (canonical / "stage1_feature_columns.json").write_text(json.dumps(["keep"]), encoding="utf-8")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    wf = _minimal_wf(artifacts=_minimal_model_artifacts())

    _profitability_export_wf_csv_bundle(
        wf,
        run_dir,
        best_bets=pd.DataFrame(),
        best_daily=pd.DataFrame(),
        predictions=wf.predictions,
        promote_models_to_canonical=False,
        canonical_models_dir=canonical,
    )

    assert (run_dir / "models" / "stage1_model.joblib").is_file()
    assert json.loads((canonical / "stage1_feature_columns.json").read_text()) == ["keep"]
