"""リアルタイム推論用の特徴量生成モジュール.

1 レース分の DB データを取得し、バッチパイプライン (build_features) と
互換性のある特徴量 DataFrame を生成する。
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_multi_race_trends
from vanguard.analysis.features import build_features
from vanguard.analysis.layer1_t6_market_features import Layer1T6MarketStage
from vanguard.analysis.realtime_batch_feature_defaults import REALTIME_SUPPLEMENT_DEFAULTS
from vanguard.repositories.race_repository import (
    diagnose_race_feature_query_gap,
    fetch_discourse_eval_single,
    fetch_entry_stats_single,
    fetch_previous_races_single,
    fetch_race_feature_data,
)

logger = structlog.get_logger()

_PREV_SCALAR_COLUMNS: tuple[str, ...] = (
    "prev_position",
    "prev_last_3f",
    "prev_speed_nishida",
)


@dataclass(slots=True)
class SingleRaceFeaturesBuildResult:
    """build_single_race_features の戻り値."""

    frame: pd.DataFrame | None
    empty_detail_code: str | None = None
    empty_detail_message: str | None = None


def build_single_race_features(
    race_id: str,
    *,
    layer1_t6_market_stage: Layer1T6MarketStage = "i2_0",
) -> SingleRaceFeaturesBuildResult:
    """1 レース分の特徴量 DataFrame を生成する.

    Args:
        race_id: 対象レース ID。
        layer1_t6_market_stage: デプロイ済み Stage1 が要求する I2 t6 market 拡張 stage。

    Returns:
        成功時は frame に特徴量 DataFrame。
        失敗時は frame が None または空で、empty_detail_* に理由を載せる。
    """
    entries = fetch_race_feature_data(race_id)
    if not entries:
        logger.warning("出馬データが空のためスキップ", race_id=race_id)
        gap = diagnose_race_feature_query_gap(race_id)
        return SingleRaceFeaturesBuildResult(
            frame=None,
            empty_detail_code=gap.detail_code,
            empty_detail_message=gap.detail_message,
        )

    df = pd.DataFrame(entries)
    if df.empty:
        gap = diagnose_race_feature_query_gap(race_id)
        return SingleRaceFeaturesBuildResult(
            frame=None,
            empty_detail_code=gap.detail_code,
            empty_detail_message=gap.detail_message,
        )

    df = _supplement_missing_columns(df)

    stats_rows = fetch_entry_stats_single(race_id)
    if stats_rows:
        stats_df = pd.DataFrame(stats_rows)
        df = df.merge(stats_df, on=["race_id", "horse_cd"], how="left", suffixes=("", "_stats"))
        dup_cols = [c for c in df.columns if c.endswith("_stats")]
        df = df.drop(columns=dup_cols, errors="ignore")

    horse_cds = df["horse_cd"].dropna().unique().tolist()
    race_date = df["race_date"].iloc[0]
    if horse_cds:
        prev_rows = fetch_previous_races_single(horse_cds, race_date)
        df = _merge_previous_race_features(df, prev_rows, race_id=race_id)

    discourse_rows = fetch_discourse_eval_single(race_id)
    if discourse_rows:
        discourse_df = pd.DataFrame(discourse_rows)
        df = df.merge(discourse_df, on=["race_id", "horse_number"], how="left")

    df["signed_weight_diff"] = df["weight_diff"].fillna(0).astype(float)
    if "weight_diff_sign" in df.columns:
        df.loc[df["weight_diff_sign"] == "-", "signed_weight_diff"] *= -1

    if "post_final_position" not in df.columns:
        df["post_final_position"] = 0

    df = df.drop_duplicates(subset=["race_id", "horse_number"], keep="first")

    feat_df = build_features(df, layer1_t6_market_stage=layer1_t6_market_stage)
    logger.info(
        "リアルタイム特徴量を生成",
        race_id=race_id,
        n_entries=len(feat_df),
        n_features=len(feat_df.columns),
        layer1_t6_market_stage=layer1_t6_market_stage,
    )
    if feat_df.empty:
        return SingleRaceFeaturesBuildResult(
            frame=None,
            empty_detail_code="feature_pipeline_empty",
            empty_detail_message=(
                "build_features 後の特徴量 DataFrame が 0 行である。"
                "中間マージや必須列の欠損により行が失われた可能性がある。"
            ),
        )
    return SingleRaceFeaturesBuildResult(frame=feat_df)


def _merge_previous_race_features(
    df: pd.DataFrame,
    prev_rows: list[dict[str, object]],
    *,
    race_id: str,
) -> pd.DataFrame:
    """前走スカラーと複数走トレンドをバッチ pipeline と同順で結合する."""
    if not prev_rows:
        logger.warning(
            "前走データが 0 件",
            race_id=race_id,
            horses_requested=len(df["horse_cd"].dropna().unique()),
        )
        out = df.copy()
        for col in _PREV_SCALAR_COLUMNS:
            if col not in out.columns:
                out[col] = pd.NA
        return out

    prev_df = pd.DataFrame(prev_rows)
    horses_with_prev = {str(row["horse_cd"]) for row in prev_rows if row.get("prev_rank") == 1 and row.get("horse_cd")}
    horses_requested = {str(cd) for cd in df["horse_cd"].dropna().unique()}
    if len(horses_with_prev) < len(horses_requested):
        logger.warning(
            "前走結合が不完全",
            race_id=race_id,
            horses_total=len(horses_requested),
            horses_with_prev=len(horses_with_prev),
            horses_missing_prev=sorted(horses_requested - horses_with_prev)[:10],
        )

    prev1 = prev_df[prev_df["prev_rank"] == 1].drop(columns=["prev_rank"])
    merged = df.merge(
        prev1,
        left_on=["horse_cd", "race_date"],
        right_on=["horse_cd", "target_race_date"],
        how="left",
    )
    merged = merged.drop(columns=["target_race_date"], errors="ignore")

    multi_trends = load_multi_race_trends(prev_df)
    if not multi_trends.empty:
        merged = merged.merge(
            multi_trends,
            left_on=["horse_cd", "race_date"],
            right_on=["horse_cd", "target_race_date"],
            how="left",
        )
        merged = merged.drop(columns=["target_race_date"], errors="ignore")
    return merged


def _supplement_missing_columns(df: pd.DataFrame) -> pd.DataFrame:
    """build_features が期待する必須列で欠損しているものを補完する."""
    out = df.copy()
    for col, default_value in REALTIME_SUPPLEMENT_DEFAULTS.items():
        if col not in out.columns:
            out[col] = default_value

    if "starter_count" in out.columns:
        race_size = out.groupby("race_id")["horse_number"].transform("count")
        starter = out["starter_count"].fillna(race_size)
        starter = starter.where(starter != 0, race_size)
        out["starter_count"] = starter.fillna(18)
    else:
        out["starter_count"] = out.groupby("race_id")["horse_number"].transform("count")

    return out
