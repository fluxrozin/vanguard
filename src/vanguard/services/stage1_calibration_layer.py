"""Stage1 ライブ校正レイヤ — CAL-LIVE-1 WP-4.

本番既定は ``wf_default`` (``stage1_calibrator.joblib``) のまま。
``VANGUARD_STAGE1_CALIBRATION_LAYER`` で候補レイヤを切替える (合議・shadow 前提)。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

import numpy as np
import structlog
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

logger = structlog.get_logger()

_dotenv_loaded = False


def _ensure_project_dotenv_loaded() -> None:
    """ローカル実行時にリポジトリルートの ``.env`` を 1 回だけ読み込む."""
    global _dotenv_loaded
    if _dotenv_loaded:
        return
    from dotenv import load_dotenv

    load_dotenv()
    _dotenv_loaded = True


Stage1CalibrationLayerId = Literal["wf_default", "eval_lomo_platt", "shadow_dual"]

ENV_CALIBRATION_LAYER = "VANGUARD_STAGE1_CALIBRATION_LAYER"
DEFAULT_LAYER_ID: Stage1CalibrationLayerId = "wf_default"

WF_ARTIFACT_NAME = "stage1_calibrator.joblib"
EVAL_LOMO_ARTIFACT_NAME = "stage1_calibrator_eval_lomo_platt.joblib"

SUPPORTED_LAYER_IDS: tuple[Stage1CalibrationLayerId, ...] = (
    "wf_default",
    "eval_lomo_platt",
    "shadow_dual",
)


@dataclass(frozen=True, slots=True)
class WfCalibratorBundle:
    """WF 学習時キャリブレータ (既存 ``stage1_calibrator.joblib`` 形式)."""

    calibrator: Any | None
    method: str


@dataclass(frozen=True, slots=True)
class EvalLomoPlattBundle:
    """eval LOMO Platt の live 用バンドル."""

    default_calibrator: Any | None
    month_calibrators: dict[str, Any]
    metadata: dict[str, object]


@dataclass(frozen=True, slots=True)
class Stage1CalibrationApplyResult:
    """1 レース分の校正適用結果."""

    calibrated: np.ndarray
    effective_method: str
    active_layer_id: Stage1CalibrationLayerId
    alternate_calibrated: np.ndarray | None = None
    alternate_method: str | None = None


def resolve_active_layer_id() -> Stage1CalibrationLayerId:
    """環境変数から有効レイヤ ID を解決する。未設定・空文字は ``wf_default``."""
    _ensure_project_dotenv_loaded()
    raw = os.getenv(ENV_CALIBRATION_LAYER, "").strip().lower()
    if not raw or raw == "wf_default":
        return DEFAULT_LAYER_ID
    if raw == "eval_lomo_platt":
        return "eval_lomo_platt"
    if raw == "shadow_dual":
        return "shadow_dual"
    logger.warning(
        "未知の校正レイヤ ID のため wf_default にフォールバック",
        requested=raw,
        env_key=ENV_CALIBRATION_LAYER,
    )
    return DEFAULT_LAYER_ID


def artifact_path_for_layer(models_dir: Path, layer_id: Stage1CalibrationLayerId) -> Path:
    """レイヤ ID に対応する成果物パスを返す."""
    if layer_id == "eval_lomo_platt":
        return models_dir / EVAL_LOMO_ARTIFACT_NAME
    return models_dir / WF_ARTIFACT_NAME


def parse_race_month(race_id: str) -> str | None:
    """レース ID 先頭 8 桁から ``YYYY-MM`` を返す."""
    digits = "".join(ch for ch in race_id if ch.isdigit())
    if len(digits) < 8:
        return None
    try:
        dt = datetime.strptime(digits[:8], "%Y%m%d")
    except ValueError:
        return None
    return dt.strftime("%Y-%m")


def load_wf_calibrator_bundle(models_dir: Path) -> WfCalibratorBundle:
    """``stage1_calibrator.joblib`` を読み込む."""
    import joblib

    path = models_dir / WF_ARTIFACT_NAME
    if not path.is_file():
        return WfCalibratorBundle(calibrator=None, method="none")
    payload = joblib.load(path)
    if not isinstance(payload, dict):
        return WfCalibratorBundle(calibrator=None, method="none")
    return WfCalibratorBundle(
        calibrator=payload.get("calibrator"),
        method=str(payload.get("method", "none")),
    )


def load_eval_lomo_platt_bundle(models_dir: Path) -> EvalLomoPlattBundle | None:
    """``stage1_calibrator_eval_lomo_platt.joblib`` を読み込む."""
    import joblib

    path = models_dir / EVAL_LOMO_ARTIFACT_NAME
    if not path.is_file():
        return None
    payload = joblib.load(path)
    if not isinstance(payload, dict):
        return None
    month_raw = payload.get("month_calibrators", {})
    month_calibrators: dict[str, Any] = {}
    if isinstance(month_raw, dict):
        month_calibrators = {str(k): v for k, v in month_raw.items()}
    default_cal = payload.get("default_calibrator")
    if default_cal is None:
        default_cal = payload.get("calibrator")
    metadata = payload.get("metadata", {})
    if not isinstance(metadata, dict):
        metadata = {}
    return EvalLomoPlattBundle(
        default_calibrator=default_cal,
        month_calibrators=month_calibrators,
        metadata=metadata,
    )


def _apply_platt_model(model: LogisticRegression, raw_proba: np.ndarray) -> np.ndarray:
    return model.predict_proba(raw_proba.reshape(-1, 1))[:, 1]


def _apply_isotonic_model(model: IsotonicRegression, raw_proba: np.ndarray) -> np.ndarray:
    return model.predict(raw_proba)


def apply_wf_calibration(raw_proba: np.ndarray, bundle: WfCalibratorBundle) -> np.ndarray:
    """WF 既定キャリブレーションを適用する."""
    if bundle.calibrator is None or bundle.method == "none":
        return raw_proba
    try:
        if bundle.method == "isotonic":
            return _apply_isotonic_model(bundle.calibrator, raw_proba)
        if bundle.method == "platt":
            return _apply_platt_model(bundle.calibrator, raw_proba)
    except Exception:
        logger.warning("WF キャリブレーション適用に失敗、生予測を使用", exc_info=True)
    return raw_proba


def resolve_eval_lomo_calibrator(
    bundle: EvalLomoPlattBundle,
    *,
    race_month: str | None,
) -> tuple[Any | None, str]:
    """レース月に応じて eval LOMO 用 Platt モデルを選ぶ."""
    if race_month and race_month in bundle.month_calibrators:
        return bundle.month_calibrators[race_month], f"eval_lomo_platt:{race_month}"
    return bundle.default_calibrator, "eval_lomo_platt:default"


def apply_eval_lomo_platt_calibration(
    raw_proba: np.ndarray,
    bundle: EvalLomoPlattBundle,
    *,
    race_month: str | None,
) -> tuple[np.ndarray, str]:
    """eval LOMO Platt バンドルを適用する."""
    model, label = resolve_eval_lomo_calibrator(bundle, race_month=race_month)
    if model is None:
        return raw_proba, "eval_lomo_platt:none"
    try:
        return _apply_platt_model(model, raw_proba), label
    except Exception:
        logger.warning("eval_lomo_platt 適用に失敗、生予測を使用", race_month=race_month, exc_info=True)
        return raw_proba, "eval_lomo_platt:fallback_raw"


def apply_stage1_calibration_layers(
    raw_proba: np.ndarray,
    *,
    layer_id: Stage1CalibrationLayerId,
    wf_bundle: WfCalibratorBundle,
    eval_lomo_bundle: EvalLomoPlattBundle | None,
    race_id: str,
) -> Stage1CalibrationApplyResult:
    """有効レイヤに応じて校正を適用する."""
    race_month = parse_race_month(race_id)
    wf_calibrated = apply_wf_calibration(raw_proba, wf_bundle)

    if layer_id == "wf_default":
        return Stage1CalibrationApplyResult(
            calibrated=wf_calibrated,
            effective_method=wf_bundle.method,
            active_layer_id="wf_default",
        )

    if eval_lomo_bundle is None:
        logger.warning(
            "eval_lomo_platt 成果物が無いため wf_default にフォールバック",
            race_id=race_id,
            requested_layer=layer_id,
        )
        return Stage1CalibrationApplyResult(
            calibrated=wf_calibrated,
            effective_method=wf_bundle.method,
            active_layer_id="wf_default",
        )

    eval_calibrated, eval_label = apply_eval_lomo_platt_calibration(
        raw_proba,
        eval_lomo_bundle,
        race_month=race_month,
    )

    if layer_id == "eval_lomo_platt":
        return Stage1CalibrationApplyResult(
            calibrated=eval_calibrated,
            effective_method=eval_label,
            active_layer_id="eval_lomo_platt",
        )

    return Stage1CalibrationApplyResult(
        calibrated=wf_calibrated,
        effective_method=wf_bundle.method,
        active_layer_id="shadow_dual",
        alternate_calibrated=eval_calibrated,
        alternate_method=eval_label,
    )
