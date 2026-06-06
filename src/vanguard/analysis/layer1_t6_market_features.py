"""Phase I2: t6-native Layer1 用 market 特徴量定義 (legacy odds 列の置換候補)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, TypedDict

import numpy as np
import pandas as pd

from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band

APPROACH = "layer1_t6_market_features"
APPROACH_VERSION = "layer1_t6_market_features_v2"

Layer1T6MarketStage = Literal["i2_0", "i2_1", "i2_2", "i2_3", "i2_4"]
DEFAULT_LAYER1_T6_MARKET_STAGE: Layer1T6MarketStage = "i2_0"
LAYER1_T6_MARKET_STAGES: tuple[Layer1T6MarketStage, ...] = ("i2_0", "i2_1", "i2_2", "i2_3", "i2_4")

I2_RACE_RELATIVE_COLUMNS: tuple[str, ...] = (
    "field_relative_implied_prob_t6",
    "t6_top3_prob_share",
    "t6_favorite_gap",
    "t6_market_entropy",
)

I2_RANK_COLUMNS: tuple[str, ...] = (
    "odds_rank_ratio_t6",
    "popularity_t6",
)

I2_ABILITY_COLUMNS: tuple[str, ...] = (
    "ability_vs_market_t6",
    "extra_eval_vs_market_t6",
)

I2_INTERACTION_COLUMNS: tuple[str, ...] = ("extra_eval_x_odds_rank_t6",)

I2_STAGE_LABELS: dict[Layer1T6MarketStage, str] = {
    "i2_0": "current_t6_market_features (baseline)",
    "i2_1": "race-relative t6 market features (4 cols)",
    "i2_2": "I2-1 + rank/popularity t6",
    "i2_3": "I2-2 + ability_vs_market t6",
    "i2_4": "I2-3 + minimal interaction",
}

LEGACY_MARKET_FEATURE_NAMES: tuple[str, ...] = (
    "log_odds",
    "implied_prob",
    "odds_rank_ratio",
    "ability_vs_market",
    "popularity",
    "extra_eval_vs_market",
    "extra_eval_x_odds_rank",
)

T6_NATIVE_MARKET_FEATURE_NAMES: tuple[str, ...] = (
    "log_odds_t6",
    "implied_prob_t6",
    "popularity_t6",
    "odds_rank_ratio_t6",
    "field_relative_implied_prob_t6",
    "t6_market_entropy",
    "t6_favorite_gap",
    "t6_top3_prob_share",
    "t6_odds_rank_vs_model_rank",
    "ability_vs_market_t6",
    "extra_eval_vs_market_t6",
    "extra_eval_x_odds_rank_t6",
)


class T6MarketFeatureSpec(TypedDict):
    name: str
    legacy_equivalent: str | None
    description: str
    phase: str


T6_MARKET_FEATURE_SPECS: tuple[T6MarketFeatureSpec, ...] = (
    {
        "name": "log_odds_t6",
        "legacy_equivalent": "log_odds",
        "description": "log1p(pre_race_odds_t6)",
        "phase": "I2",
    },
    {
        "name": "implied_prob_t6",
        "legacy_equivalent": "implied_prob",
        "description": "1 / pre_race_odds_t6",
        "phase": "I2",
    },
    {
        "name": "popularity_t6",
        "legacy_equivalent": "popularity",
        "description": "pre_race_popularity_t6 (DB snapshot t6)",
        "phase": "I2",
    },
    {
        "name": "odds_rank_ratio_t6",
        "legacy_equivalent": "odds_rank_ratio",
        "description": "レース内 pre_race_odds_t6 percentile rank",
        "phase": "I2",
    },
    {
        "name": "field_relative_implied_prob_t6",
        "legacy_equivalent": None,
        "description": "implied_prob_t6 / race_sum(implied_prob_t6)",
        "phase": "I2",
    },
    {
        "name": "t6_market_entropy",
        "legacy_equivalent": None,
        "description": "レース内 implied_prob_t6 分布のエントロピー",
        "phase": "I2",
    },
    {
        "name": "t6_favorite_gap",
        "legacy_equivalent": None,
        "description": "2番人気 implied_prob / 1番人気 implied_prob",
        "phase": "I2",
    },
    {
        "name": "t6_top3_prob_share",
        "legacy_equivalent": None,
        "description": "上位3頭 implied_prob 合計 / 全頭合計",
        "phase": "I2",
    },
    {
        "name": "t6_odds_rank_vs_model_rank",
        "legacy_equivalent": None,
        "description": "odds_rank_ratio_t6 - pred_proba rank pct (学習時のみ)",
        "phase": "I2",
    },
    {
        "name": "ability_vs_market_t6",
        "legacy_equivalent": "ability_vs_market",
        "description": "horse_show_rate - implied_prob_t6",
        "phase": "I2",
    },
    {
        "name": "extra_eval_vs_market_t6",
        "legacy_equivalent": "extra_eval_vs_market",
        "description": "extra_eval_composite * ability_vs_market_t6",
        "phase": "I2",
    },
    {
        "name": "extra_eval_x_odds_rank_t6",
        "legacy_equivalent": "extra_eval_x_odds_rank",
        "description": "extra_eval_composite * odds_rank_ratio_t6",
        "phase": "I2",
    },
)


def extra_columns_for_stage(stage: Layer1T6MarketStage) -> tuple[str, ...]:
    """I2 stage ごとに Layer1 へ追加する market 特徴量列名を返す."""
    if stage == "i2_0":
        return ()
    cols = list(I2_RACE_RELATIVE_COLUMNS)
    if stage in ("i2_2", "i2_3", "i2_4"):
        cols.extend(I2_RANK_COLUMNS)
    if stage in ("i2_3", "i2_4"):
        cols.extend(I2_ABILITY_COLUMNS)
    if stage == "i2_4":
        cols.extend(I2_INTERACTION_COLUMNS)
    return tuple(cols)


def infer_layer1_t6_market_stage_from_feature_columns(
    feature_columns: Sequence[str],
) -> Layer1T6MarketStage:
    """学習済みモデルの特徴量列名から I2 market stage を推定する.

    リアルタイム推論はデプロイ済み ``stage1_feature_columns.json`` と同一 stage で
    t6 拡張列を生成する必要がある。
    """
    cols = set(feature_columns)
    resolved: Layer1T6MarketStage = DEFAULT_LAYER1_T6_MARKET_STAGE
    for stage in LAYER1_T6_MARKET_STAGES:
        extra = extra_columns_for_stage(stage)
        if extra and all(col in cols for col in extra):
            resolved = stage
    return resolved


def _race_entropy_from_implied_prob(group: pd.Series) -> float:
    probs = pd.to_numeric(group, errors="coerce").astype(float)
    total = float(probs.sum())
    if total <= 0:
        return 0.0
    p = probs / total
    p = p[p > 0]
    return float(-(p * np.log(p)).sum())


def _race_favorite_gap(group: pd.Series) -> float:
    ip = pd.to_numeric(group, errors="coerce").sort_values(ascending=False)
    if len(ip) < 2 or ip.iloc[0] <= 0:
        return 1.0
    return float(ip.iloc[1] / ip.iloc[0])


def _race_top3_prob_share(group: pd.Series) -> float:
    ip = pd.to_numeric(group, errors="coerce").sort_values(ascending=False)
    total = float(ip.sum())
    if total <= 0:
        return 0.0
    return float(ip.head(3).sum() / total)


def append_layer1_t6_market_features_by_stage(
    df: pd.DataFrame,
    *,
    stage: Layer1T6MarketStage = DEFAULT_LAYER1_T6_MARKET_STAGE,
) -> pd.DataFrame:
    """Layer1 feature pipeline 用: I2 stage に応じた t6 market 拡張列を付与する."""
    extra = extra_columns_for_stage(stage)
    if not extra:
        return df
    if "implied_prob" not in df.columns:
        msg = "I2 market 拡張には implied_prob 列が必要"
        raise ValueError(msg)
    if "race_id" not in df.columns:
        msg = "I2 market 拡張には race_id 列が必要"
        raise ValueError(msg)

    out = df.copy()
    ip = pd.to_numeric(out["implied_prob"], errors="coerce").fillna(0.0).clip(lower=0.0)

    if any(col in I2_RACE_RELATIVE_COLUMNS for col in extra):
        race_sum = out.groupby("race_id", observed=True)["implied_prob"].transform("sum").replace(0.0, np.nan)
        out["field_relative_implied_prob_t6"] = (ip / race_sum).fillna(0.0)
        out["t6_market_entropy"] = out.groupby("race_id", observed=True)["implied_prob"].transform(
            _race_entropy_from_implied_prob
        )
        fav_gap = out.groupby("race_id", observed=True)["implied_prob"].transform(_race_favorite_gap)
        top3_share = out.groupby("race_id", observed=True)["implied_prob"].transform(_race_top3_prob_share)
        out["t6_favorite_gap"] = fav_gap
        out["t6_top3_prob_share"] = top3_share

    if any(col in I2_RANK_COLUMNS for col in extra):
        odds_col = "odds" if "odds" in out.columns else "pre_race_odds_t6"
        if odds_col not in out.columns:
            msg = f"I2 rank 列生成に {odds_col} が必要"
            raise ValueError(msg)
        out["odds_rank_ratio_t6"] = out.groupby("race_id", observed=True)[odds_col].rank(pct=True)
        pop_col = "pre_race_popularity_t6" if "pre_race_popularity_t6" in out.columns else "popularity"
        if pop_col in out.columns:
            out["popularity_t6"] = pd.to_numeric(out[pop_col], errors="coerce")

    if any(col in I2_ABILITY_COLUMNS for col in extra):
        if "horse_show_rate" not in out.columns:
            msg = "I2 ability 列生成に horse_show_rate が必要"
            raise ValueError(msg)
        hsr = pd.to_numeric(out["horse_show_rate"], errors="coerce")
        out["ability_vs_market_t6"] = hsr - ip
        if "extra_eval_composite" in out.columns:
            ev = pd.to_numeric(out["extra_eval_composite"], errors="coerce")
            out["extra_eval_vs_market_t6"] = ev * out["ability_vs_market_t6"]

    if any(col in I2_INTERACTION_COLUMNS for col in extra):
        if "extra_eval_composite" not in out.columns or "odds_rank_ratio_t6" not in out.columns:
            msg = "I2 interaction 列生成に extra_eval_composite / odds_rank_ratio_t6 が必要"
            raise ValueError(msg)
        ev = pd.to_numeric(out["extra_eval_composite"], errors="coerce")
        out["extra_eval_x_odds_rank_t6"] = ev * out["odds_rank_ratio_t6"]

    missing = [col for col in extra if col not in out.columns]
    if missing:
        msg = f"I2 stage={stage} の列生成に失敗: {missing}"
        raise ValueError(msg)
    return out


def build_t6_market_features(
    df: pd.DataFrame,
    *,
    odds_col: str = "pre_race_odds_t6",
    popularity_col: str = "pre_race_popularity_t6",
    model_proba_col: str | None = None,
) -> pd.DataFrame:
    """t6 odds / popularity から I2 候補 market 特徴量を生成する (診断・試作向け)."""
    if odds_col not in df.columns:
        msg = f"必須列が不足: {odds_col}"
        raise ValueError(msg)
    out = df.copy()
    odds = pd.to_numeric(out[odds_col], errors="coerce").clip(lower=1.0)
    out["log_odds_t6"] = np.log1p(odds)
    out["implied_prob_t6"] = 1.0 / odds
    out["odds_rank_ratio_t6"] = out.groupby("race_id", observed=True)[odds_col].rank(pct=True)

    race_ip_sum = out.groupby("race_id", observed=True)["implied_prob_t6"].transform("sum").replace(0.0, np.nan)
    out["field_relative_implied_prob_t6"] = (out["implied_prob_t6"] / race_ip_sum).fillna(0.0)

    def _race_entropy(group: pd.Series) -> float:
        probs = group.astype(float)
        total = probs.sum()
        if total <= 0:
            return 0.0
        p = probs / total
        p = p[p > 0]
        return float(-(p * np.log(p)).sum())

    out["t6_market_entropy"] = out.groupby("race_id", observed=True)["implied_prob_t6"].transform(_race_entropy)

    fav_gap: list[float] = []
    top3_share: list[float] = []
    for _, race_df in out.groupby("race_id", observed=True):
        ip = race_df["implied_prob_t6"].sort_values(ascending=False)
        gap = float(ip.iloc[1] / ip.iloc[0]) if len(ip) >= 2 and ip.iloc[0] > 0 else 1.0
        total = float(ip.sum())
        share = float(ip.head(3).sum() / total) if total > 0 else 0.0
        fav_gap.extend([gap] * len(race_df))
        top3_share.extend([share] * len(race_df))
    out["t6_favorite_gap"] = fav_gap
    out["t6_top3_prob_share"] = top3_share

    if popularity_col in out.columns:
        out["popularity_t6"] = pd.to_numeric(out[popularity_col], errors="coerce")
    elif "popularity" in out.columns:
        out["popularity_t6"] = pd.to_numeric(out["popularity"], errors="coerce")

    if "horse_show_rate" in out.columns:
        hsr = pd.to_numeric(out["horse_show_rate"], errors="coerce")
        out["ability_vs_market_t6"] = hsr - out["implied_prob_t6"]
        if "extra_eval_composite" in out.columns:
            ev = pd.to_numeric(out["extra_eval_composite"], errors="coerce")
            out["extra_eval_vs_market_t6"] = ev * out["ability_vs_market_t6"]
            out["extra_eval_x_odds_rank_t6"] = ev * out["odds_rank_ratio_t6"]

    if model_proba_col is not None and model_proba_col in out.columns:
        model_rank = out.groupby("race_id", observed=True)[model_proba_col].rank(pct=True)
        out["t6_odds_rank_vs_model_rank"] = out["odds_rank_ratio_t6"] - model_rank

    return out


def summarize_t6_odds_scale(
    df: pd.DataFrame,
    *,
    odds_col: str = "pre_race_odds_t6",
    settlement_col: str = "settlement_odds",
) -> dict[str, object]:
    """t6 / settlement odds のスケール統計 (I1 診断用)."""
    if odds_col not in df.columns:
        return {"available": False, "reason": f"missing {odds_col}"}
    t6 = pd.to_numeric(df[odds_col], errors="coerce")
    valid = t6 > 0
    summary: dict[str, object] = {
        "available": True,
        "n_rows": int(valid.sum()),
        "mean": float(t6[valid].mean()),
        "median": float(t6[valid].median()),
        "p10": float(t6[valid].quantile(0.10)),
        "p90": float(t6[valid].quantile(0.90)),
        "by_band": [],
    }
    work = df.loc[valid].copy()
    work["_band"] = t6[valid].map(lambda v: _assign_odds_band(float(v)))
    for band, grp in work.groupby("_band", observed=True):
        summary["by_band"].append(
            {
                "band": str(band),
                "n_rows": len(grp),
                "mean_odds": float(pd.to_numeric(grp[odds_col], errors="coerce").mean()),
            }
        )
    if settlement_col in df.columns:
        settle = pd.to_numeric(df[settlement_col], errors="coerce")
        both = valid & (settle > 0)
        ratio = settle[both] / t6[both]
        summary["settlement_over_t6"] = {
            "mean": float(ratio.mean()),
            "median": float(ratio.median()),
        }
    return summary
