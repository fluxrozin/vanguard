"""stage1_calibration_layer の単体テスト."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from pytest_mock import MockerFixture
from sklearn.linear_model import LogisticRegression

from vanguard.services.stage1_calibration_layer import (
    EvalLomoPlattBundle,
    WfCalibratorBundle,
    apply_eval_lomo_platt_calibration,
    apply_stage1_calibration_layers,
    apply_wf_calibration,
    load_eval_lomo_platt_bundle,
    parse_race_month,
    resolve_active_layer_id,
)


def _fit_dummy_platt() -> LogisticRegression:
    rng = np.random.default_rng(0)
    x = rng.random(200)
    y = (x > 0.5).astype(int)
    model = LogisticRegression(C=1e10, solver="lbfgs", max_iter=200)
    model.fit(x.reshape(-1, 1), y)
    return model


class TestParseRaceMonth:
    """parse_race_month のテスト."""

    def test_parses_standard_race_id(self) -> None:
        assert parse_race_month("202607040201") == "2026-07"

    def test_returns_none_for_short_id(self) -> None:
        assert parse_race_month("202607") is None


class TestResolveActiveLayerId:
    """resolve_active_layer_id のテスト."""

    def test_defaults_to_wf_default(self, mocker: MockerFixture) -> None:
        mocker.patch("vanguard.services.stage1_calibration_layer._ensure_project_dotenv_loaded")
        mocker.patch.dict("os.environ", {}, clear=True)
        assert resolve_active_layer_id() == "wf_default"

    def test_reads_env_value(self, mocker: MockerFixture) -> None:
        mocker.patch.dict("os.environ", {"VANGUARD_STAGE1_CALIBRATION_LAYER": "shadow_dual"})
        assert resolve_active_layer_id() == "shadow_dual"

    def test_unknown_env_falls_back(self, mocker: MockerFixture) -> None:
        mocker.patch.dict("os.environ", {"VANGUARD_STAGE1_CALIBRATION_LAYER": "unknown_layer"})
        assert resolve_active_layer_id() == "wf_default"


class TestApplyWfCalibration:
    """apply_wf_calibration のテスト."""

    def test_none_method_returns_raw(self) -> None:
        raw = np.array([0.2, 0.8])
        out = apply_wf_calibration(raw, WfCalibratorBundle(calibrator=None, method="none"))
        np.testing.assert_array_equal(out, raw)

    def test_platt_changes_values(self) -> None:
        raw = np.array([0.2, 0.8])
        model = _fit_dummy_platt()
        out = apply_wf_calibration(raw, WfCalibratorBundle(calibrator=model, method="platt"))
        assert not np.allclose(out, raw)


class TestApplyStage1CalibrationLayers:
    """apply_stage1_calibration_layers のテスト."""

    def test_wf_default_uses_wf_bundle(self) -> None:
        raw = np.array([0.3, 0.7])
        model = _fit_dummy_platt()
        wf = WfCalibratorBundle(calibrator=model, method="platt")
        result = apply_stage1_calibration_layers(
            raw,
            layer_id="wf_default",
            wf_bundle=wf,
            eval_lomo_bundle=None,
            race_id="202607040201",
        )
        assert result.active_layer_id == "wf_default"
        assert result.alternate_calibrated is None

    def test_eval_lomo_without_artifact_falls_back(self) -> None:
        raw = np.array([0.3, 0.7])
        wf = WfCalibratorBundle(calibrator=None, method="none")
        result = apply_stage1_calibration_layers(
            raw,
            layer_id="eval_lomo_platt",
            wf_bundle=wf,
            eval_lomo_bundle=None,
            race_id="202607040201",
        )
        assert result.active_layer_id == "wf_default"

    def test_shadow_dual_returns_both_layers(self) -> None:
        raw = np.array([0.3, 0.7])
        wf_model = _fit_dummy_platt()
        eval_model = _fit_dummy_platt()
        wf = WfCalibratorBundle(calibrator=wf_model, method="platt")
        eval_bundle = EvalLomoPlattBundle(
            default_calibrator=eval_model,
            month_calibrators={"2026-07": eval_model},
            metadata={},
        )
        result = apply_stage1_calibration_layers(
            raw,
            layer_id="shadow_dual",
            wf_bundle=wf,
            eval_lomo_bundle=eval_bundle,
            race_id="202607040201",
        )
        assert result.active_layer_id == "shadow_dual"
        assert result.alternate_calibrated is not None
        assert result.alternate_method == "eval_lomo_platt:2026-07"


class TestLoadEvalLomoArtifact:
    """load_eval_lomo_platt_bundle のテスト."""

    def test_loads_roundtrip(self, tmp_path: Path) -> None:
        import joblib

        model = _fit_dummy_platt()
        payload = {
            "schema_version": 1,
            "layer_id": "eval_lomo_platt",
            "method": "platt_by_month",
            "default_calibrator": model,
            "month_calibrators": {"2026-07": model},
            "metadata": {"n_month_models": 1},
        }
        path = tmp_path / "stage1_calibrator_eval_lomo_platt.joblib"
        joblib.dump(payload, path)

        bundle = load_eval_lomo_platt_bundle(tmp_path)
        assert bundle is not None
        assert "2026-07" in bundle.month_calibrators

    def test_missing_file_returns_none(self, tmp_path: Path) -> None:
        assert load_eval_lomo_platt_bundle(tmp_path) is None


class TestApplyEvalLomoPlattCalibration:
    """apply_eval_lomo_platt_calibration のテスト."""

    def test_uses_month_model_when_available(self) -> None:
        raw = np.array([0.25, 0.75])
        model = _fit_dummy_platt()
        bundle = EvalLomoPlattBundle(
            default_calibrator=None,
            month_calibrators={"2026-07": model},
            metadata={},
        )
        out, label = apply_eval_lomo_platt_calibration(raw, bundle, race_month="2026-07")
        assert label == "eval_lomo_platt:2026-07"
        assert len(out) == 2

    def test_falls_back_to_default(self) -> None:
        raw = np.array([0.25, 0.75])
        model = _fit_dummy_platt()
        bundle = EvalLomoPlattBundle(
            default_calibrator=model,
            month_calibrators={},
            metadata={},
        )
        out, label = apply_eval_lomo_platt_calibration(raw, bundle, race_month="2026-08")
        assert label == "eval_lomo_platt:default"
        assert len(out) == 2
