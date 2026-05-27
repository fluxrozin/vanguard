"""Pre-Off 直前情報特徴量 (Plan §5.8 Phase 8.D / §5.11 P11).

Layer1 純粋契約の禁止列として ``odds_flow_signed`` を扱い、
``body_weight_today_z`` は Decision 専用列として decision データセットへ付与する。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.decision_contract import (
    BODY_WEIGHT_TODAY_Z_COLUMN,
    ODDS_FLOW_SIGNED_COLUMN,
)
from vanguard.analysis.implicit_knowledge_features import (
    BODY_WEIGHT_Z_3RUNS_COLUMN,
    _valid_body_weight,
)

_ODDS_FLOW_CLIP = 5.0
_BODY_WEIGHT_STD_FLOOR = 1.0
_PRE_OFF_SINGLE_SOURCE_SCALE = 0.5
_PRE_OFF_ALIGNED_SOURCE_SCALE = 1.0


def compute_odds_flow_signed_array(
    closing_odds: np.ndarray,
    pre_race_odds: np.ndarray,
) -> np.ndarray:
    """符号付きオッズ flow を返す.

    ``log(pre_race / closing)`` — 正はオッズ短縮(市場支持)、負はオッズ拡大。

    Args:
        closing_odds: 確定/Layer1 バックテストオッズ。
        pre_race_odds: 発走前スナップショット (t6 等) オッズ。

    Returns:
        行ごとの flow。無効行は NaN。
    """
    closing = np.asarray(closing_odds, dtype=np.float64)
    pre = np.asarray(pre_race_odds, dtype=np.float64)
    valid = np.isfinite(closing) & (closing > 0.0) & np.isfinite(pre) & (pre > 0.0)
    out = np.full(closing.shape[0], np.nan, dtype=np.float64)
    out[valid] = np.log(pre[valid] / closing[valid])
    return np.clip(out, -_ODDS_FLOW_CLIP, _ODDS_FLOW_CLIP)


def compute_body_weight_today_z_array(
    body_weight: np.ndarray,
    mean_3runs: np.ndarray,
    std_3runs: np.ndarray,
) -> np.ndarray:
    """当日馬体重の z-score を返す (Plan §5.11.1).

    Args:
        body_weight: 当日計測馬体重。
        mean_3runs: 直近 3 走平均。
        std_3runs: 直近 3 走標準偏差。

    Returns:
        z-score。統計不足・未計測行は NaN。
    """
    bw = np.asarray(body_weight, dtype=np.float64)
    mean = np.asarray(mean_3runs, dtype=np.float64)
    std = np.asarray(std_3runs, dtype=np.float64)
    valid_bw = np.isfinite(bw) & (bw >= 1.0) & (bw <= 998.0)
    valid_stats = np.isfinite(mean) & np.isfinite(std)
    valid = valid_bw & valid_stats
    out = np.full(bw.shape[0], np.nan, dtype=np.float64)
    denom = np.maximum(std[valid], _BODY_WEIGHT_STD_FLOOR)
    out[valid] = (bw[valid] - mean[valid]) / denom
    return out


def compute_pre_off_columns_from_predictions(
    predictions: pd.DataFrame,
    *,
    pre_race_odds: np.ndarray | None = None,
) -> dict[str, np.ndarray]:
    """predictions から Pre-Off 列を構築する.

    ``body_weight_today_z`` は (body_weight, mean, std) が揃うとき z-score を計算する。
    揃わないが ``body_weight_z_3runs`` がある場合はバックテスト代理として流用する。

    ``odds_flow_signed`` は ``odds`` (closing) と ``pre_race_odds`` / ``db_pre_race_odds`` から算出する。

    Args:
        predictions: profitability_runner 互換 predictions。
        pre_race_odds: 既に解決済みの発走前オッズ。省略時は predictions から解決。

    Returns:
        ``body_weight_today_z`` と ``odds_flow_signed`` を含む dict。
    """
    n = len(predictions)
    body_z = np.full(n, np.nan, dtype=np.float64)
    if {"body_weight", "body_weight_mean_3runs", "body_weight_std_3runs"}.issubset(predictions.columns):
        body_z = compute_body_weight_today_z_array(
            pd.to_numeric(predictions["body_weight"], errors="coerce").to_numpy(dtype=np.float64),
            pd.to_numeric(predictions["body_weight_mean_3runs"], errors="coerce").to_numpy(dtype=np.float64),
            pd.to_numeric(predictions["body_weight_std_3runs"], errors="coerce").to_numpy(dtype=np.float64),
        )
    elif BODY_WEIGHT_Z_3RUNS_COLUMN in predictions.columns:
        body_z = pd.to_numeric(predictions[BODY_WEIGHT_Z_3RUNS_COLUMN], errors="coerce").to_numpy(dtype=np.float64)

    closing = np.clip(
        pd.to_numeric(predictions["odds"], errors="coerce").to_numpy(dtype=np.float64, copy=False),
        1.0e-6,
        np.inf,
    )
    if pre_race_odds is not None:
        pre = np.asarray(pre_race_odds, dtype=np.float64)
    elif "db_pre_race_odds" in predictions.columns:
        dbv = pd.to_numeric(predictions["db_pre_race_odds"], errors="coerce").to_numpy(dtype=np.float64, copy=False)
        has_db = np.isfinite(dbv) & (dbv > 0.0)
        pre = np.where(has_db, dbv, closing)
    else:
        pre = closing.copy()
    flow = compute_odds_flow_signed_array(closing, pre)
    return {
        BODY_WEIGHT_TODAY_Z_COLUMN: body_z,
        ODDS_FLOW_SIGNED_COLUMN: flow,
    }


def pre_off_contribution_scale(*, n_active_sources: int, signs_aligned: bool) -> float:
    """Pre-Off 寄与のソース数・方向整合に応じたスケールを返す (Plan §5.11.3).

    単一ソースは複数ソース一致時より弱い boost / penalty とする。
    """
    if n_active_sources <= 0:
        return 0.0
    if n_active_sources == 1:
        return _PRE_OFF_SINGLE_SOURCE_SCALE
    if signs_aligned:
        return _PRE_OFF_ALIGNED_SOURCE_SCALE
    return _PRE_OFF_SINGLE_SOURCE_SCALE


def compute_pre_off_score_contributions(
    odds_flow: float,
    body_weight_today_z: float,
    *,
    flow_coef: float = 0.04,
    weight_coef: float = 0.03,
) -> dict[str, float]:
    """Pre-Off 特徴量から Decision スコア寄与 dict を構築する.

    大きな馬体重 z (|z|>2) は警戒として負寄与、オッズ flow は符号に従う。

    Args:
        odds_flow: ``odds_flow_signed`` 値。
        body_weight_today_z: 当日馬体重 z-score。
        flow_coef: flow のスコア換算係数。
        weight_coef: 馬体重 z のスコア換算係数。

    Returns:
        列名 → 寄与。非有限値は 0 扱い。
    """
    contributions: dict[str, float] = {}
    if np.isfinite(odds_flow) and abs(odds_flow) > 1.0e-12:
        contributions[ODDS_FLOW_SIGNED_COLUMN] = flow_coef * float(odds_flow)
    if np.isfinite(body_weight_today_z) and abs(body_weight_today_z) > 1.0e-12:
        alert = -weight_coef * min(abs(body_weight_today_z), 3.0)
        if body_weight_today_z > 0:
            contributions[BODY_WEIGHT_TODAY_Z_COLUMN] = alert
        else:
            contributions[BODY_WEIGHT_TODAY_Z_COLUMN] = -alert

    active = [v for v in contributions.values() if abs(v) > 1.0e-12]
    n_active = len(active)
    if n_active == 0:
        return contributions
    signs = {int(np.sign(v)) for v in active}
    scale = pre_off_contribution_scale(n_active_sources=n_active, signs_aligned=len(signs) == 1)
    return {name: value * scale for name, value in contributions.items()}


def merge_body_weight_stats_into_predictions(
    predictions: pd.DataFrame,
    stats: pd.DataFrame,
) -> pd.DataFrame:
    """``body_weight_*_3runs`` 統計列を predictions に left join する (P11 dataset 用)."""
    if stats.empty:
        return predictions.copy()
    work = predictions.copy()
    if "horse_cd" not in work.columns or "race_date" not in work.columns:
        return work
    join_stats = stats[["horse_cd", "target_race_date", "body_weight_mean_3runs", "body_weight_std_3runs"]].copy()
    merged = work.merge(
        join_stats,
        left_on=["horse_cd", "race_date"],
        right_on=["horse_cd", "target_race_date"],
        how="left",
    )
    return merged.drop(columns=["target_race_date"], errors="ignore")


def attach_body_weight_column(predictions: pd.DataFrame, feature_df: pd.DataFrame) -> pd.DataFrame:
    """特徴量 DataFrame から ``body_weight`` を predictions に付与する."""
    if feature_df.empty or "body_weight" not in feature_df.columns:
        return predictions.copy()
    keys = ["race_id", "horse_number"]
    if not all(k in predictions.columns for k in keys):
        return predictions.copy()
    subset = feature_df[[*keys, "body_weight"]].drop_duplicates(subset=keys, keep="first")
    subset["body_weight"] = _valid_body_weight(subset["body_weight"])
    out = predictions.merge(subset, on=keys, how="left", suffixes=("", "_feat"))
    if "body_weight_feat" in out.columns:
        out["body_weight"] = out["body_weight"].fillna(out["body_weight_feat"])
        out = out.drop(columns=["body_weight_feat"])
    return out
