"""リアルタイム ML 推論エンジン.

保存済み Stage 1 LightGBM モデルをロードし、1 レース分の推論を実行する。
prediction_service から呼ばれ、(horse_number, pred_proba) のリストを返す。
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from threading import Lock
from typing import Any

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.bet_type_calibrator import BetTypeCalibrators, load_calibrators
from vanguard.analysis.features import get_target_encoding_keys
from vanguard.services.realtime_features import build_single_race_features

logger = structlog.get_logger()

_MODELS_DIR_ENV_KEY = "VANGUARD_MODELS_DIR"
_MODELS_DIR_DEFAULT = "artifacts/models"

_engine_lock = Lock()
_cached_engine: _InferenceEngineState | None = None
_cached_calibrators: BetTypeCalibrators | None = None


class _InferenceEngineState:
    """ロード済みモデルアーティファクトのキャッシュ."""

    def __init__(
        self,
        *,
        lgbm_model: Any,
        calibrator: Any,
        calibration_method: str,
        te_maps: dict[str, pd.Series],
        te_global_mean: float,
        feature_columns: list[str],
    ) -> None:
        self.lgbm_model = lgbm_model
        self.calibrator = calibrator
        self.calibration_method = calibration_method
        self.te_maps = te_maps
        self.te_global_mean = te_global_mean
        self.feature_columns = feature_columns


def _resolve_models_dir() -> Path:
    return Path(os.getenv(_MODELS_DIR_ENV_KEY, _MODELS_DIR_DEFAULT))


def _load_engine() -> _InferenceEngineState | None:
    """モデルアーティファクトをロードしてキャッシュする."""
    global _cached_engine
    with _engine_lock:
        if _cached_engine is not None:
            return _cached_engine
        models_dir = _resolve_models_dir()
        model_path = models_dir / "stage1_model.joblib"
        if not model_path.exists():
            logger.info("推論モデルが未保存のためスキップ", path=str(model_path))
            return None

        import joblib

        lgbm_model = joblib.load(model_path)

        calibrator_data: dict[str, object] = {"calibrator": None, "method": "none"}
        calibrator_path = models_dir / "stage1_calibrator.joblib"
        if calibrator_path.exists():
            calibrator_data = joblib.load(calibrator_path)

        te_data: dict[str, object] = {"te_maps": {}, "global_mean": 0.0}
        te_path = models_dir / "stage1_te_maps.joblib"
        if te_path.exists():
            te_data = joblib.load(te_path)

        feature_columns: list[str] = []
        columns_path = models_dir / "stage1_feature_columns.json"
        if columns_path.exists():
            feature_columns = json.loads(columns_path.read_text(encoding="utf-8"))

        _cached_engine = _InferenceEngineState(
            lgbm_model=lgbm_model,
            calibrator=calibrator_data.get("calibrator"),
            calibration_method=str(calibrator_data.get("method", "none")),
            te_maps=te_data.get("te_maps", {}),  # type: ignore[arg-type]
            te_global_mean=float(te_data.get("global_mean", 0.0)),  # type: ignore[arg-type]
            feature_columns=feature_columns,
        )
        logger.info(
            "推論エンジンをロード",
            model_path=str(model_path),
            n_features=len(feature_columns),
            calibration=_cached_engine.calibration_method,
        )
        return _cached_engine


def invalidate_cache() -> None:
    """キャッシュを無効化する (モデル更新時に呼ぶ)."""
    global _cached_engine, _cached_calibrators
    with _engine_lock:
        _cached_engine = None
        _cached_calibrators = None


def get_bet_type_calibrators() -> BetTypeCalibrators | None:
    """券種別校正モデルをロードしてキャッシュから返す."""
    global _cached_calibrators
    with _engine_lock:
        if _cached_calibrators is not None:
            return _cached_calibrators
        models_dir = _resolve_models_dir()
        _cached_calibrators = load_calibrators(models_dir)
        return _cached_calibrators


def predict_race(race_id: str) -> list[tuple[int, float]] | None:
    """1 レースに対してリアルタイム ML 推論を実行する.

    Returns:
        (horse_number, pred_proba) のリスト。モデル未保存やエラー時は None。
    """
    engine = _load_engine()
    if engine is None:
        return None

    try:
        feat_df = build_single_race_features(race_id)
    except Exception:
        logger.warning("特徴量生成に失敗", race_id=race_id, exc_info=True)
        return None

    if feat_df is None or feat_df.empty:
        logger.warning("特徴量 DataFrame が空", race_id=race_id)
        return None

    feat_df = _apply_target_encoding(feat_df, engine)

    available_cols = [c for c in engine.feature_columns if c in feat_df.columns]
    missing_cols = [c for c in engine.feature_columns if c not in feat_df.columns]
    if missing_cols:
        for col in missing_cols:
            feat_df[col] = np.nan
        available_cols = engine.feature_columns

    x = feat_df[available_cols]

    try:
        raw_proba = engine.lgbm_model.predict_proba(x)[:, 1]
    except Exception:
        logger.warning("モデル推論に失敗", race_id=race_id, exc_info=True)
        return None

    calibrated = _apply_calibration(raw_proba, engine)

    horse_numbers = feat_df["horse_number"].astype(int).tolist()
    results = list(zip(horse_numbers, calibrated.tolist(), strict=True))
    logger.info("リアルタイム推論完了", race_id=race_id, n_entries=len(results))
    return results


def _apply_target_encoding(df: pd.DataFrame, engine: _InferenceEngineState) -> pd.DataFrame:
    """保存済み TE マッピングを適用する."""
    out = df.copy()
    keys = get_target_encoding_keys(expanded=False)
    for key in keys:
        col_name = f"te_{key}"
        if key in engine.te_maps and key in out.columns:
            out[col_name] = out[key].map(engine.te_maps[key]).fillna(engine.te_global_mean)
        else:
            out[col_name] = engine.te_global_mean
    return out


def _apply_calibration(raw_proba: np.ndarray, engine: _InferenceEngineState) -> np.ndarray:
    """保存済みキャリブレーターで予測確率を補正する."""
    if engine.calibrator is None or engine.calibration_method == "none":
        return raw_proba

    try:
        if engine.calibration_method == "isotonic":
            return engine.calibrator.predict(raw_proba)
        if engine.calibration_method == "platt":
            return engine.calibrator.predict_proba(raw_proba.reshape(-1, 1))[:, 1]
    except Exception:
        logger.warning("キャリブレーション適用に失敗、生予測を使用", exc_info=True)

    return raw_proba
