"""リアルタイム ML 推論エンジン.

保存済み Stage 1 LightGBM モデルをロードし、1 レース分の推論を実行する。
prediction_service から呼ばれ、(horse_number, pred_proba) のリストを返す。
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.bet_type_calibrator import BetTypeCalibrators, load_calibrators
from vanguard.analysis.features import get_target_encoding_keys
from vanguard.analysis.model import _softmax_by_race
from vanguard.services.realtime_features import build_single_race_features

logger = structlog.get_logger()

_MODELS_DIR_ENV_KEY = "VANGUARD_MODELS_DIR"


@dataclass(frozen=True, slots=True)
class RealtimeMlEngineResult:
    """リアルタイム ML 1 レース推論の結果. 失敗時も理由を保持する."""

    predictions: list[tuple[int, float]] | None
    failure_code: str | None = None
    failure_message: str | None = None
    failure_detail_code: str | None = None
    failure_detail_message: str | None = None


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
        ranking_ranker: Any | None = None,
        ranking_aux_weight: float = 0.0,
        ranking_aux_mode: str = "none",
    ) -> None:
        self.lgbm_model = lgbm_model
        self.calibrator = calibrator
        self.calibration_method = calibration_method
        self.te_maps = te_maps
        self.te_global_mean = te_global_mean
        self.feature_columns = feature_columns
        self.ranking_ranker = ranking_ranker
        self.ranking_aux_weight = ranking_aux_weight
        self.ranking_aux_mode = ranking_aux_mode


def _to_float(value: object, *, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default
    return default


def _to_te_maps(value: object) -> dict[str, pd.Series]:
    if not isinstance(value, dict):
        return {}
    te_maps: dict[str, pd.Series] = {}
    for key, map_value in value.items():
        if isinstance(key, str) and isinstance(map_value, pd.Series):
            te_maps[key] = map_value
    return te_maps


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

        te_data_raw: object = {"te_maps": {}, "global_mean": 0.0}
        te_path = models_dir / "stage1_te_maps.joblib"
        if te_path.exists():
            te_data_raw = joblib.load(te_path)
        te_data = te_data_raw if isinstance(te_data_raw, dict) else {}

        feature_columns: list[str] = []
        columns_path = models_dir / "stage1_feature_columns.json"
        if columns_path.exists():
            feature_columns = json.loads(columns_path.read_text(encoding="utf-8"))

        ranking_ranker: Any | None = None
        ranking_aux_weight = 0.0
        ranking_aux_mode = "none"
        aux_json_path = models_dir / "stage1_ranking_aux.json"
        ranker_path = models_dir / "stage1_ranker.joblib"
        if aux_json_path.exists() and ranker_path.exists():
            try:
                aux_payload = json.loads(aux_json_path.read_text(encoding="utf-8"))
                ranking_aux_mode = str(aux_payload.get("ranking_aux_mode", "none"))
                ranking_aux_weight = float(aux_payload.get("ranking_aux_weight", 0.0))
                ranking_ranker = joblib.load(ranker_path)
            except Exception:
                logger.warning("補助 ranker の読込に失敗したため分類器のみ使用", exc_info=True)
                ranking_ranker = None
                ranking_aux_weight = 0.0
                ranking_aux_mode = "none"
        elif aux_json_path.exists() ^ ranker_path.exists():
            logger.warning(
                "stage1_ranking_aux.json と stage1_ranker.joblib の片方のみ存在するため補助ブレンドを無効化",
                has_json=aux_json_path.exists(),
                has_ranker=ranker_path.exists(),
            )

        _cached_engine = _InferenceEngineState(
            lgbm_model=lgbm_model,
            calibrator=calibrator_data.get("calibrator"),
            calibration_method=str(calibrator_data.get("method", "none")),
            te_maps=_to_te_maps(te_data.get("te_maps", {})),
            te_global_mean=_to_float(te_data.get("global_mean", 0.0)),
            feature_columns=feature_columns,
            ranking_ranker=ranking_ranker,
            ranking_aux_weight=ranking_aux_weight,
            ranking_aux_mode=ranking_aux_mode,
        )
        rank_blend_on = ranking_ranker is not None and ranking_aux_mode == "blend" and ranking_aux_weight > 0.01
        logger.info(
            "推論エンジンをロード",
            model_path=str(model_path),
            n_features=len(feature_columns),
            calibration=_cached_engine.calibration_method,
            ranking_aux_enabled=rank_blend_on,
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


def predict_race(race_id: str) -> RealtimeMlEngineResult:
    """1 レースに対してリアルタイム ML 推論を実行する.

    Returns:
        成功時は predictions に (horse_number, pred_proba) のリスト。
        失敗時は predictions が None で failure_code / failure_message が埋まる。
    """
    engine = _load_engine()
    if engine is None:
        model_path = _resolve_models_dir() / "stage1_model.joblib"
        return RealtimeMlEngineResult(
            predictions=None,
            failure_code="engine_unavailable",
            failure_message=(
                f"推論モデルが未配置または読み込めない。期待パス: {model_path} (VANGUARD_MODELS_DIR を確認すること)"
            ),
        )

    try:
        built = build_single_race_features(race_id)
    except Exception:
        logger.warning("特徴量生成に失敗", race_id=race_id, exc_info=True)
        return RealtimeMlEngineResult(
            predictions=None,
            failure_code="feature_build_failed",
            failure_message="特徴量生成中にエラーが発生した (DB 接続・レースデータ・出走表を確認すること)",
        )

    feat_df = built.frame
    if feat_df is None or feat_df.empty:
        logger.warning(
            "特徴量 DataFrame が空",
            race_id=race_id,
            empty_detail_code=built.empty_detail_code,
        )
        return RealtimeMlEngineResult(
            predictions=None,
            failure_code="empty_features",
            failure_message="特徴量が空のため推論できない (対象レースのデータ欠損の可能性がある)",
            failure_detail_code=built.empty_detail_code,
            failure_detail_message=built.empty_detail_message,
        )

    feat_df = _apply_target_encoding(feat_df, engine)

    available_cols = [c for c in engine.feature_columns if c in feat_df.columns]
    missing_cols = [c for c in engine.feature_columns if c not in feat_df.columns]
    if missing_cols:
        for col in missing_cols:
            feat_df[col] = np.nan
        available_cols = engine.feature_columns

    x = feat_df[available_cols]

    try:
        raw_lgbm = engine.lgbm_model.predict_proba(x)[:, 1]
    except Exception:
        logger.warning("モデル推論に失敗", race_id=race_id, exc_info=True)
        return RealtimeMlEngineResult(
            predictions=None,
            failure_code="inference_failed",
            failure_message=("モデル推論 (predict_proba) に失敗した (特徴量列と学習時の不一致などを確認すること)"),
        )

    raw_proba = raw_lgbm
    if engine.ranking_ranker is not None and engine.ranking_aux_mode == "blend" and engine.ranking_aux_weight > 0.01:
        try:
            rank_scores = engine.ranking_ranker.predict(x)
            race_ids = feat_df["race_id"].astype(str).to_numpy()
            rank_probs = _softmax_by_race(race_ids, np.asarray(rank_scores, dtype=np.float64))
            w = float(engine.ranking_aux_weight)
            raw_proba = (1.0 - w) * raw_lgbm + w * rank_probs
        except Exception:
            logger.warning("補助 rank ブレンドに失敗したため分類器のみ使用", race_id=race_id, exc_info=True)
            raw_proba = raw_lgbm

    calibrated = _apply_calibration(raw_proba, engine)

    horse_numbers = feat_df["horse_number"].astype(int).tolist()
    results = list(zip(horse_numbers, calibrated.tolist(), strict=True))
    logger.info("リアルタイム推論完了", race_id=race_id, n_entries=len(results))
    return RealtimeMlEngineResult(predictions=results, failure_code=None, failure_message=None)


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
