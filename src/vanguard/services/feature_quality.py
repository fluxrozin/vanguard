"""リアルタイム特徴量の品質監査."""

from __future__ import annotations

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.layer1_t6_market_features import infer_layer1_t6_market_stage_from_feature_columns
from vanguard.exceptions import DatabaseError
from vanguard.services.inference_engine import _apply_target_encoding, _load_engine
from vanguard.services.realtime_features import build_single_race_features

logger = structlog.get_logger()


def feature_missing_rate_from_frame(feat_df: pd.DataFrame, feature_columns: list[str]) -> float:
    """特徴量 DataFrame から欠損率を算出する."""
    if not feature_columns:
        present_cols = [c for c in feat_df.columns if c not in {"race_id", "horse_number", "horse_cd"}]
        return float(feat_df[present_cols].isna().mean().mean()) if present_cols else 0.0

    working = feat_df.copy()
    for col in feature_columns:
        if col not in working.columns:
            working[col] = np.nan
    return float(working[feature_columns].isna().mean().mean()) if feature_columns else 0.0


def prepare_race_inference_feature_frame(race_id: str) -> pd.DataFrame | None:
    """推論と同一前処理 (I2 stage 特徴 + Target Encoding) 後の特徴量 DataFrame を返す."""
    engine = _load_engine()
    feature_columns = list(engine.feature_columns) if engine is not None else []
    layer1_t6_market_stage = infer_layer1_t6_market_stage_from_feature_columns(feature_columns)
    try:
        built = build_single_race_features(race_id, layer1_t6_market_stage=layer1_t6_market_stage)
    except DatabaseError as exc:
        logger.warning(
            "推論用特徴量フレームを生成できない",
            race_id=race_id,
            error=exc.message,
        )
        return None
    if built.frame is None or built.frame.empty:
        return None
    if engine is None:
        return built.frame
    return _apply_target_encoding(built.frame, engine)


def compute_race_feature_missing_rate(race_id: str) -> float | None:
    """1 レース分の特徴量欠損率。フレーム未取得時は None."""
    feat_df = prepare_race_inference_feature_frame(race_id)
    if feat_df is None:
        return None

    engine = _load_engine()
    feature_columns = list(engine.feature_columns) if engine is not None else []
    return feature_missing_rate_from_frame(feat_df, feature_columns)
