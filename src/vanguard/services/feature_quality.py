"""リアルタイム特徴量の品質監査."""

from __future__ import annotations

import numpy as np
import pandas as pd
import structlog

from vanguard.exceptions import DatabaseError
from vanguard.services.inference_engine import _load_engine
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


def compute_race_feature_missing_rate(race_id: str) -> float | None:
    """1 レース分の特徴量欠損率。フレーム未取得時は None."""
    try:
        built = build_single_race_features(race_id)
    except DatabaseError as exc:
        logger.warning(
            "特徴量欠損率を算出できない",
            race_id=race_id,
            error=exc.message,
        )
        return None
    if built.frame is None or built.frame.empty:
        return None

    engine = _load_engine()
    feature_columns = list(engine.feature_columns) if engine is not None else []
    return feature_missing_rate_from_frame(built.frame, feature_columns)
