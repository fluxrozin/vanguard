"""リアルタイム Meta 推論エンジン.

``VANGUARD_MODELS_DIR`` の ``meta_*`` 成果物をロードし、Stage1 出力を Meta 層で調整する。
"""

from __future__ import annotations

import json
import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.meta_selection_weights import (
    MetaSelectionWeightMode,
    load_meta_softmax_temperature,
    meta_selection_weights_from_pred_return,
)
from vanguard.models.odds_observation import OddsObservation
from vanguard.models.race import RaceDetail
from vanguard.services.meta_live_features import build_single_race_meta_frame

logger = structlog.get_logger()

_MODELS_DIR_ENV_KEY = "VANGUARD_MODELS_DIR"
_META_MODEL_FILE = "meta_model.joblib"
_META_FEATURE_COLUMNS_FILE = "meta_feature_columns.json"
_META_FEATURE_FILL_FILE = "meta_feature_fill_values.json"

_engine_lock = Lock()
_cached_engine: _MetaInferenceEngineState | None = None


@dataclass(frozen=True, slots=True)
class _MetaInferenceEngineState:
    """Meta 推論キャッシュ."""

    model: Any
    feature_columns: list[str]
    fill_values: dict[str, float]


def _resolve_models_dir() -> Path:
    return Path(os.getenv(_MODELS_DIR_ENV_KEY, "artifacts/models"))


def _load_engine() -> _MetaInferenceEngineState | None:
    global _cached_engine
    with _engine_lock:
        if _cached_engine is not None:
            return _cached_engine

        models_dir = _resolve_models_dir()
        model_path = models_dir / _META_MODEL_FILE
        columns_path = models_dir / _META_FEATURE_COLUMNS_FILE
        fill_path = models_dir / _META_FEATURE_FILL_FILE
        if not model_path.exists() or not columns_path.exists() or not fill_path.exists():
            logger.info(
                "Meta live モデル未配置のため Stage1 のみ使用",
                model_path=str(model_path),
            )
            return None

        import joblib

        raw_cols = json.loads(columns_path.read_text(encoding="utf-8"))
        if not isinstance(raw_cols, list) or not all(isinstance(c, str) for c in raw_cols):
            logger.warning("meta_feature_columns.json が不正", path=str(columns_path))
            return None
        raw_fill = json.loads(fill_path.read_text(encoding="utf-8"))
        if not isinstance(raw_fill, dict):
            logger.warning("meta_feature_fill_values.json が不正", path=str(fill_path))
            return None
        fill_values = {str(k): float(v) for k, v in raw_fill.items() if isinstance(v, (int, float))}

        _cached_engine = _MetaInferenceEngineState(
            model=joblib.load(model_path),
            feature_columns=cast(list[str], raw_cols),
            fill_values=fill_values,
        )
        return _cached_engine


def invalidate_cache() -> None:
    """Meta モデルキャッシュを破棄する."""
    global _cached_engine
    with _engine_lock:
        _cached_engine = None


@dataclass(frozen=True, slots=True)
class MetaEvSeparationResult:
    """M-10 案 A: Stage1 確率 (EV) と Meta 順位重みの分離結果."""

    stage1_predictions: list[tuple[int, float]]
    meta_scores_by_horse: dict[int, float]


def resolve_meta_ev_separation(
    detail: RaceDetail,
    stage1_predictions: list[tuple[int, float]],
    *,
    odds_observations: Sequence[OddsObservation] | None = None,
    enabled: bool = True,
    selection_weight_mode: MetaSelectionWeightMode = "min_shift",
    softmax_temperature: float | None = None,
) -> MetaEvSeparationResult | None:
    """Stage1 を EV 用に保持し、Meta スコアを順位重みとして返す.

    Meta 未配置・失敗・分離無効時は None。呼び出し元は Stage1 のみで EV を組み立てる。
    """
    if not enabled:
        return None
    if selection_weight_mode == "softmax" and softmax_temperature is None:
        softmax_temperature = load_meta_softmax_temperature()
    meta_adjusted = apply_meta_to_stage1_predictions(
        detail,
        stage1_predictions,
        odds_observations=odds_observations,
        selection_weight_mode=selection_weight_mode,
        softmax_temperature=softmax_temperature,
    )
    if meta_adjusted is None:
        return None
    return MetaEvSeparationResult(
        stage1_predictions=list(stage1_predictions),
        meta_scores_by_horse={int(hn): float(score) for hn, score in meta_adjusted},
    )


def apply_meta_to_stage1_predictions(
    detail: RaceDetail,
    stage1_predictions: list[tuple[int, float]],
    *,
    odds_observations: Sequence[OddsObservation] | None = None,
    selection_weight_mode: MetaSelectionWeightMode = "min_shift",
    softmax_temperature: float | None = None,
) -> list[tuple[int, float]] | None:
    """Stage1 予測を Meta live モデルで調整する.

    Args:
        detail: スナップショットオッズ適用済みレース詳細。
        stage1_predictions: Stage1 (馬番, pred_proba) リスト。

    Returns:
        調整後 (馬番, score) リスト。Meta 未配置・失敗時は None で呼び出し元が Stage1 を維持する。
    """
    engine = _load_engine()
    if engine is None:
        return None

    frame = build_single_race_meta_frame(
        detail,
        stage1_predictions,
        odds_observations=odds_observations,
    )
    if frame is None or frame.empty:
        return None

    x = frame.copy()
    for col in engine.feature_columns:
        if col not in x.columns:
            x[col] = engine.fill_values.get(col, 0.0)
        else:
            x[col] = pd.to_numeric(x[col], errors="coerce").fillna(engine.fill_values.get(col, 0.0))

    try:
        pred_return = np.asarray(engine.model.predict(x[engine.feature_columns]), dtype=np.float64)
    except Exception:
        logger.warning("Meta live 推論に失敗", race_id=detail.race_id, exc_info=True)
        return None

    scores = meta_selection_weights_from_pred_return(
        pred_return,
        mode=selection_weight_mode,
        temperature=softmax_temperature if softmax_temperature is not None else 1.0,
    )
    horse_numbers = x["horse_number"].astype(int).tolist()
    adjusted = list(zip(horse_numbers, scores.tolist(), strict=True))
    logger.info(
        "Meta live 推論で Stage1 出力を調整",
        race_id=detail.race_id,
        n_horses=len(adjusted),
    )
    return adjusted
