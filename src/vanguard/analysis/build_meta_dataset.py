"""T4.5-03 向けメタデータセット構築CLI.

第1段 OOF(predictions.csv) と race_entries.odds_anomaly(snapshots.tx) を内部結合し、
執行判定メタモデル用の特徴量とターゲットを生成する。

メタ入力に市場由来列を追加・変更する前は
``docs/analysis/evidence/meta_market_column_boundary_20260423.md`` のチェックリストと
``layer1-decision-layer-spec.md`` §3 を満たすこと。
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.data_loader import build_backtest_dataframe, load_odds_snapshot
from vanguard.analysis.features import build_features
from vanguard.analysis.meta_feature_derivation import META_TAU_FEATURE_COLUMNS, append_meta_minutes_before_features
from vanguard.analysis.profitability_runner import load_config

logger = structlog.get_logger()

# partial_predictions_odds_fallback 行数がこの値以上なら ERROR (採用ゲート監査用)
PARTIAL_FALLBACK_ROWS_ALERT_THRESHOLD = 50


@dataclass
class BuildSummary:
    input_rows: int
    t30_source_rows: int
    merged_rows: int
    dropped_missing_t30: int
    dropped_invalid_odds: int
    output_rows: int
    return_clip_max: float
    odds_source: str
    odds_data_kbn: str | None
    used_fallback_data_kbn: str | None
    used_predictions_odds_fallback: bool
    fallback_reason: str | None
    odds_snapshot_key: str
    secondary_odds_snapshot_key: str | None
    partial_fallback_rows: int = 0
    excluded_partial_fallback_rows: int = 0
    confirmed_odds_source: str | None = None
    confirmed_odds_joined: int = 0
    confirmed_odds_missing: int = 0


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="メタモデル学習用データセットを構築する")
    parser.add_argument("--predictions-path", required=True, help="profitability_runner の predictions.csv パス")
    parser.add_argument("--output-path", required=True, help="出力CSVパス")
    parser.add_argument(
        "--summary-path",
        default=None,
        help="構築サマリJSON出力先 (未指定時は output-path と同ディレクトリに保存)",
    )
    parser.add_argument("--config", default=None, help="profitability TOML (追加特徴量結合に使用)")
    parser.add_argument(
        "--return-clip-max",
        type=float,
        default=20.0,
        help="target_return の上側クリップ値 (Winsorize)",
    )
    parser.add_argument(
        "--odds-data-kbn",
        default="3",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--fallback-odds-data-kbn",
        default=None,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--sc-top-n",
        type=int,
        default=5,
        help="sc_ 系代表特徴量として保持する列数",
    )
    parser.add_argument(
        "--allow-predictions-odds-fallback",
        action="store_true",
        help="T-30履歴が0件のとき predictions の odds 列を odds_t30 として代用する",
    )
    parser.add_argument(
        "--force-predictions-odds-fallback",
        action="store_true",
        help="T-30履歴の有無に関係なく predictions の odds 列を odds_t30 として代用する",
    )
    parser.add_argument(
        "--partial-predictions-odds-fallback",
        action="store_true",
        help="T-30がある行は実スナップショットを使用し、ない行のみ predictions.odds で補完する",
    )
    parser.add_argument(
        "--no-exclude-partial-fallback-rows",
        action="store_true",
        help="partial fallback で predictions.odds を使った行も出力に残す (研究用。既定は除外)",
    )
    parser.add_argument(
        "--odds-snapshot",
        default="t6",
        help="odds_anomaly から利用するスナップショットキー (例: t6=t-30, t5=t-60)",
    )
    parser.add_argument(
        "--secondary-odds-snapshot",
        default=None,
        help="時点差分特徴量用の第2スナップショットキー (例: t6)。未指定時は差分特徴を作らない",
    )
    parser.add_argument(
        "--confirmed-odds-source",
        default=None,
        help="確定オッズCSVパス。指定時は target_return/is_profitable_bet を確定オッズで計算する (Split Odds)",
    )
    return parser.parse_args()


def _apply_structured_comment_ablation_local(
    df: pd.DataFrame,
    *,
    enabled: bool,
    mode: str,
    keep_features: list[str],
) -> pd.DataFrame:
    """profitability_runner と同等の列アブレーションを適用する."""
    if not enabled or mode == "all":
        return df
    out = df.copy()
    sc_cols = [c for c in out.columns if c.startswith("sc_")]
    kb_sc_cols = [c for c in out.columns if c.startswith("kb_sc_")]
    nk_sc_cols = [c for c in out.columns if c.startswith("nk_sc_")]
    ta_cols = [c for c in out.columns if c.startswith("ta_")]
    gap_cols = [c for c in out.columns if c == "gap_confidence_vs_training"]
    all_comment_cols = sc_cols + kb_sc_cols + nk_sc_cols + ta_cols + gap_cols

    keep_cols: set[str]
    if mode == "sc_only":
        keep_cols = set(sc_cols)
    elif mode == "ta_only":
        keep_cols = set(ta_cols)
    elif mode == "gap_only":
        keep_cols = set(gap_cols)
    elif mode == "kb_only":
        keep_cols = set(kb_sc_cols)
    elif mode == "nk_only":
        keep_cols = set(nk_sc_cols)
    elif mode == "kb_nk_split":
        keep_cols = set(kb_sc_cols + nk_sc_cols)
    elif mode == "custom":
        keep_cols = {c for c in keep_features if c in all_comment_cols}
    else:
        keep_cols = set(all_comment_cols)

    drop_cols = [c for c in all_comment_cols if c not in keep_cols]
    if drop_cols:
        out = out.drop(columns=drop_cols, errors="ignore")
    return out


def _load_snapshot_odds(*, start_date: str | None, end_date: str | None, snapshot_key: str) -> pd.DataFrame:
    return load_odds_snapshot(start_date=start_date, end_date=end_date, snapshot_key=snapshot_key)[
        ["race_id", "horse_number", "odds_snapshot", "minutes_before_snapshot"]
    ]


def _load_optional_feature_frame(config_path: Path, *, sc_top_n: int) -> pd.DataFrame:
    cfg = load_config(config_path)
    base_df = build_backtest_dataframe(
        start_date=cfg.period.train_start,
        end_date=cfg.period.test_end,
        include_previous_features=cfg.run.include_previous_features,
        include_optional_joins=cfg.run.include_optional_joins,
        include_discourse_features=cfg.run.include_discourse_features,
        include_structured_comment_features=cfg.run.include_structured_comment_features,
        include_expanded_stats=cfg.run.include_expanded_stats,
        include_bloodline_features=cfg.run.include_bloodline_features,
        include_course_features=cfg.run.include_course_features,
        include_mining_predictions=cfg.run.include_mining_predictions,
        statement_timeout_ms=cfg.run.db_statement_timeout_ms,
    )
    feat_df = build_features(base_df)
    feat_df = _apply_structured_comment_ablation_local(
        feat_df,
        enabled=cfg.model.include_structured_comment,
        mode=cfg.model.structured_comment_ablation,
        keep_features=cfg.model.structured_comment_keep_features,
    )
    base_keep = [
        "race_id",
        "horse_number",
        "course_cd",
        "venue_cd",
        "track_cd",
        "distance",
        "starter_count",
        "grade_cd",
        "popularity",
    ]
    mining_cols = [c for c in feat_df.columns if c.startswith(("dm_time", "dm_error", "tm_score"))]
    burden_cols = [c for c in feat_df.columns if c in ("burden_ratio", "weight_change_rate")]
    sc_cols = sorted([c for c in feat_df.columns if c.startswith("sc_")])
    keep_cols = [c for c in base_keep if c in feat_df.columns]
    keep_cols += sc_cols[: max(sc_top_n, 0)]
    keep_cols += mining_cols
    keep_cols += burden_cols
    return feat_df[keep_cols].drop_duplicates(subset=["race_id", "horse_number"])


def _extend_output_columns_with_runtime_minutes(
    output_cols: list[str],
    *,
    available_columns: set[str],
) -> list[str]:
    """runtime 分前監査列を出力列へ追加する.

    upstream predictions に列が存在する場合のみ透過的に連携する。
    """
    extended = list(output_cols)
    for column in ("computed_minutes_before", "applied_minutes_before"):
        if column in available_columns and column not in extended:
            extended.append(column)
    return extended


def _resolve_runtime_minutes_columns(df: pd.DataFrame) -> pd.DataFrame:
    """runtime 分前列を解決する.

    優先順位:
    1. upstream predictions が持つ `computed/applied`
    2. odds_anomaly snapshot の `minutes_before_snapshot`
    """
    out = df.copy()
    snapshot_minutes = (
        pd.to_numeric(out["snapshot_minutes_before"], errors="coerce")
        if "snapshot_minutes_before" in out.columns
        else pd.Series(np.nan, index=out.index)
    )
    applied_raw = (
        pd.to_numeric(out["applied_minutes_before"], errors="coerce")
        if "applied_minutes_before" in out.columns
        else pd.Series(np.nan, index=out.index)
    )
    computed_raw = (
        pd.to_numeric(out["computed_minutes_before"], errors="coerce")
        if "computed_minutes_before" in out.columns
        else pd.Series(np.nan, index=out.index)
    )
    applied_resolved = applied_raw.fillna(snapshot_minutes)
    computed_resolved = computed_raw.fillna(applied_resolved)
    out["applied_minutes_before"] = pd.Series(applied_resolved, index=out.index, dtype="Float64").astype("Int64")
    out["computed_minutes_before"] = pd.Series(computed_resolved, index=out.index, dtype="Float64").astype("Int64")
    return out


def build_meta_dataset(args: argparse.Namespace) -> tuple[pd.DataFrame, BuildSummary]:
    pred_path = Path(args.predictions_path)
    pred_df = pd.read_csv(pred_path)
    required = {"race_id", "horse_number", "race_date", "target_win", "pred_proba"}
    missing = sorted(required - set(pred_df.columns))
    if missing:
        msg = f"predictions に必須列が不足: {missing}"
        raise ValueError(msg)

    pred_df = pred_df.copy()
    pred_df["race_id"] = pred_df["race_id"].astype(str)
    pred_df["horse_number"] = pd.to_numeric(pred_df["horse_number"], errors="coerce").astype("Int64")
    pred_df = pred_df.dropna(subset=["horse_number"]).copy()
    pred_df["horse_number"] = pred_df["horse_number"].astype(int)
    pred_df["race_date"] = pd.to_datetime(pred_df["race_date"], errors="coerce")
    pred_df = pred_df.dropna(subset=["race_date"]).copy()

    start_date = str(pred_df["race_date"].min().date())
    end_date = str(pred_df["race_date"].max().date())
    if args.force_predictions_odds_fallback:
        odds_snapshot_df = pd.DataFrame(
            columns=["race_id", "horse_number", "odds_snapshot", "minutes_before_snapshot"],
        )
        t30_source_rows = 0
    else:
        odds_snapshot_df = _load_snapshot_odds(
            start_date=start_date,
            end_date=end_date,
            snapshot_key=args.odds_snapshot,
        )
        t30_source_rows = len(odds_snapshot_df)
    odds_snapshot_df = odds_snapshot_df.copy()
    odds_snapshot_df["race_id"] = odds_snapshot_df["race_id"].astype(str)
    odds_snapshot_df["horse_number"] = pd.to_numeric(odds_snapshot_df["horse_number"], errors="coerce").astype("Int64")
    odds_snapshot_df = odds_snapshot_df.dropna(subset=["horse_number"]).copy()
    odds_snapshot_df["horse_number"] = odds_snapshot_df["horse_number"].astype(int)
    odds_snapshot_df["odds_snapshot"] = pd.to_numeric(odds_snapshot_df["odds_snapshot"], errors="coerce")
    odds_snapshot_df = odds_snapshot_df.rename(
        columns={"odds_snapshot": "odds_t30", "minutes_before_snapshot": "snapshot_minutes_before"}
    )
    secondary_snapshot_key: str | None = args.secondary_odds_snapshot
    if secondary_snapshot_key is not None:
        secondary_odds_df = _load_snapshot_odds(
            start_date=start_date,
            end_date=end_date,
            snapshot_key=secondary_snapshot_key,
        ).copy()
        secondary_odds_df["race_id"] = secondary_odds_df["race_id"].astype(str)
        secondary_odds_df["horse_number"] = pd.to_numeric(secondary_odds_df["horse_number"], errors="coerce").astype(
            "Int64"
        )
        secondary_odds_df = secondary_odds_df.dropna(subset=["horse_number"]).copy()
        secondary_odds_df["horse_number"] = secondary_odds_df["horse_number"].astype(int)
        secondary_odds_df["odds_snapshot"] = pd.to_numeric(secondary_odds_df["odds_snapshot"], errors="coerce")
        secondary_odds_df = secondary_odds_df.rename(columns={"odds_snapshot": "odds_secondary"})
    else:
        secondary_odds_df = None

    input_rows = len(pred_df)
    partial_fallback_rows = 0

    if args.partial_predictions_odds_fallback:
        if "odds" not in pred_df.columns:
            msg = "partial fallback指定ありだが predictions に odds 列が存在しないため代用できない。"
            raise ValueError(msg)
        merged = pred_df.merge(odds_snapshot_df, on=["race_id", "horse_number"], how="left")
        missing_mask = merged["odds_t30"].isna()
        partial_fallback_rows = int(missing_mask.sum())
        merged.loc[missing_mask, "odds_t30"] = pd.to_numeric(merged.loc[missing_mask, "odds"], errors="coerce")
        merged["odds_t30_source"] = np.where(missing_mask, "predictions_odds", "snapshot")
        merged_rows = len(merged)
        dropped_missing_t30 = 0
        used_predictions_odds_fallback = True
        fallback_reason = "partial_predictions_odds"
        logger.info(
            "パーシャルフォールバック: T-30スナップショット優先、欠損分はpredictions.oddsで補完",
            input_rows=input_rows,
            t30_source_rows=t30_source_rows,
            snapshot_rows=merged_rows - partial_fallback_rows,
            fallback_rows=partial_fallback_rows,
        )
    elif args.force_predictions_odds_fallback:
        if "odds" not in pred_df.columns:
            msg = "force fallback指定ありだが predictions に odds 列が存在しないため代用できない。"
            raise ValueError(msg)
        merged = pred_df.merge(odds_snapshot_df, on=["race_id", "horse_number"], how="inner")
        merged_rows = len(merged)
        dropped_missing_t30 = input_rows - merged_rows
        used_predictions_odds_fallback = False
        fallback_reason = None
        logger.warning(
            "force指定のため predictions.odds を odds_t30 として代用する",
            input_rows=input_rows,
            t30_source_rows=t30_source_rows,
        )
        merged = pred_df.copy()
        merged["odds_t30"] = pd.to_numeric(merged["odds"], errors="coerce")
        dropped_missing_t30 = 0
        merged_rows = len(merged)
        used_predictions_odds_fallback = True
        fallback_reason = "forced_predictions_odds"
    else:
        merged = pred_df.merge(odds_snapshot_df, on=["race_id", "horse_number"], how="inner")
        merged_rows = len(merged)
        dropped_missing_t30 = input_rows - merged_rows
        used_predictions_odds_fallback = False
        fallback_reason = None

    if merged_rows == 0 and not args.allow_predictions_odds_fallback:
        msg = (
            "T-30オッズ結合結果が0件である。predictions.odds 代用を許可する場合は "
            "--allow-predictions-odds-fallback を明示指定すること。"
        )
        raise ValueError(msg)

    if merged_rows == 0 and args.allow_predictions_odds_fallback and "odds" in pred_df.columns:
        logger.warning(
            "オッズ履歴結合が0件のため predictions.odds を代用する",
            input_rows=input_rows,
            snapshot_key=args.odds_snapshot,
        )
        merged = pred_df.copy()
        merged["odds_t30"] = pd.to_numeric(merged["odds"], errors="coerce")
        dropped_missing_t30 = 0
        merged_rows = len(merged)
        used_predictions_odds_fallback = True
        fallback_reason = "t30_join_zero_rows"
    elif merged_rows == 0 and args.allow_predictions_odds_fallback and "odds" not in pred_df.columns:
        msg = "fallback指定ありだが predictions に odds 列が存在しないため代用できない。"
        raise ValueError(msg)

    before_valid_odds = len(merged)
    merged = merged[merged["odds_t30"] > 0].copy()
    dropped_invalid_odds = before_valid_odds - len(merged)

    if args.config is not None:
        extra_df = _load_optional_feature_frame(Path(args.config), sc_top_n=args.sc_top_n)
        extra_df["race_id"] = extra_df["race_id"].astype(str)
        extra_df["horse_number"] = pd.to_numeric(extra_df["horse_number"], errors="coerce").astype("Int64")
        extra_df = extra_df.dropna(subset=["horse_number"]).copy()
        extra_df["horse_number"] = extra_df["horse_number"].astype(int)
        merged = merged.merge(extra_df, on=["race_id", "horse_number"], how="left")

    merged["implied_prob"] = 1.0 / merged["odds_t30"]
    merged["confidence_gap"] = merged["pred_proba"] - merged["implied_prob"]
    merged["base_ev"] = merged["pred_proba"] * merged["odds_t30"]

    confirmed_odds_joined = 0
    confirmed_odds_missing = 0
    confirmed_odds_source_path: str | None = None
    if args.confirmed_odds_source is not None:
        confirmed_odds_source_path = args.confirmed_odds_source
        conf_df = pd.read_csv(confirmed_odds_source_path, usecols=["race_id", "horse_number", "odds"])
        conf_df["race_id"] = conf_df["race_id"].astype(str)
        conf_df["horse_number"] = conf_df["horse_number"].astype(int)
        conf_df = conf_df.rename(columns={"odds": "odds_confirmed"})
        conf_df["odds_confirmed"] = pd.to_numeric(conf_df["odds_confirmed"], errors="coerce")
        merged = merged.merge(conf_df, on=["race_id", "horse_number"], how="left")
        confirmed_odds_joined = int(merged["odds_confirmed"].notna().sum())
        confirmed_odds_missing = int(merged["odds_confirmed"].isna().sum())
        settlement_odds = merged["odds_confirmed"].fillna(merged["odds_t30"])
        logger.info(
            "Split Odds: 特徴量=odds_t30、ターゲット/決済=odds_confirmed",
            confirmed_joined=confirmed_odds_joined,
            confirmed_missing=confirmed_odds_missing,
        )
    else:
        settlement_odds = merged["odds_t30"]

    merged["raw_return"] = merged["target_win"] * settlement_odds - 1.0
    merged["target_return"] = np.clip(merged["raw_return"], a_min=-1.0, a_max=float(args.return_clip_max))
    merged["is_profitable_bet"] = (merged["raw_return"] > 0.0).astype(int)
    merged["month"] = merged["race_date"].dt.month
    if secondary_odds_df is not None:
        merged = merged.merge(secondary_odds_df, on=["race_id", "horse_number"], how="left")
        merged["odds_secondary"] = pd.to_numeric(merged["odds_secondary"], errors="coerce")
        valid_secondary = merged["odds_secondary"] > 0
        merged.loc[~valid_secondary, "odds_secondary"] = np.nan
        merged["implied_prob_secondary"] = np.where(
            valid_secondary,
            1.0 / merged["odds_secondary"],
            np.nan,
        )
        merged["odds_delta_abs"] = merged["odds_t30"] - merged["odds_secondary"]
        merged["odds_delta_ratio"] = np.where(
            valid_secondary,
            merged["odds_t30"] / merged["odds_secondary"] - 1.0,
            np.nan,
        )
        merged["implied_prob_delta"] = merged["implied_prob"] - merged["implied_prob_secondary"]
        merged["confidence_gap_secondary"] = merged["pred_proba"] - merged["implied_prob_secondary"]
        merged["confidence_gap_delta"] = merged["confidence_gap"] - merged["confidence_gap_secondary"]

    has_cat = "pred_proba_cat" in merged.columns
    if has_cat:
        cat_std = merged.groupby("race_id")["pred_proba_cat"].transform(lambda s: s.std(ddof=0)).replace(0.0, np.nan)
        cat_mean = merged.groupby("race_id")["pred_proba_cat"].transform("mean")
        merged["pred_proba_cat_zscore_race"] = ((merged["pred_proba_cat"] - cat_mean) / cat_std).fillna(0.0)
        merged["cat_lgb_gap"] = merged["pred_proba_cat"] - merged["pred_proba"]
        merged["cat_lgb_ratio"] = (merged["pred_proba_cat"] / merged["pred_proba"].clip(lower=1e-6)).fillna(1.0)
        merged["confidence_gap_cat"] = merged["pred_proba_cat"] - merged["implied_prob"]
        logger.info(
            "CatBoost 独立特徴量を生成",
            pred_proba_cat_mean=f"{merged['pred_proba_cat'].mean():.6f}",
            cat_lgb_gap_mean=f"{merged['cat_lgb_gap'].mean():.6f}",
        )

    merged["pred_rank"] = merged.groupby("race_id")["pred_proba"].rank(method="min", ascending=False)
    merged["base_pred_proba_rank"] = merged["pred_rank"]
    merged["odds_rank_t30"] = merged.groupby("race_id")["odds_t30"].rank(method="min", ascending=True)
    merged["odds_rank"] = merged["odds_rank_t30"]
    merged["rank_gap"] = merged["pred_rank"] - merged["odds_rank_t30"]
    merged["odds_t30_log"] = np.log1p(merged["odds_t30"].clip(lower=0.0))
    merged["confidence_gap_rank_pct"] = merged.groupby("race_id")["confidence_gap"].rank(
        method="average", pct=True, ascending=False
    )
    merged["implied_prob_rank_pct"] = merged.groupby("race_id")["implied_prob"].rank(
        method="average", pct=True, ascending=False
    )
    merged["base_ev_rank_pct"] = merged.groupby("race_id")["base_ev"].rank(method="average", pct=True, ascending=False)
    merged["race_confidence_gap_max"] = merged.groupby("race_id")["confidence_gap"].transform("max")
    merged["gap_to_race_confidence_gap_max"] = merged["race_confidence_gap_max"] - merged["confidence_gap"]
    merged["race_confidence_gap_p75"] = merged.groupby("race_id")["confidence_gap"].transform(
        lambda s: s.quantile(0.75)
    )
    merged["race_confidence_gap_p90"] = merged.groupby("race_id")["confidence_gap"].transform(
        lambda s: s.quantile(0.90)
    )
    pred_std = merged.groupby("race_id")["pred_proba"].transform(lambda s: s.std(ddof=0)).replace(0.0, np.nan)
    race_pred_mean = merged.groupby("race_id")["pred_proba"].transform("mean")
    merged["pred_proba_zscore_race"] = ((merged["pred_proba"] - race_pred_mean) / pred_std).fillna(0.0)
    gap_std = merged.groupby("race_id")["confidence_gap"].transform(lambda s: s.std(ddof=0)).replace(0.0, np.nan)
    merged["confidence_gap_zscore_race"] = (
        (merged["confidence_gap"] - merged.groupby("race_id")["confidence_gap"].transform("mean")) / gap_std
    ).fillna(0.0)
    top2 = merged.groupby("race_id")["confidence_gap"].nlargest(2).reset_index(level=0)
    top2_spread = top2.groupby("race_id")["confidence_gap"].agg(
        lambda s: float(s.iloc[0] - s.iloc[1]) if len(s) >= 2 else 0.0
    )
    merged = merged.merge(top2_spread.rename("race_confidence_gap_top2_spread"), on="race_id", how="left")
    merged["race_confidence_gap_top2_spread"] = merged["race_confidence_gap_top2_spread"].fillna(0.0)
    merged["race_implied_prob_std"] = (
        merged.groupby("race_id")["implied_prob"].transform(lambda s: s.std(ddof=0)).fillna(0.0)
    )
    race_implied_prob_mean = merged.groupby("race_id")["implied_prob"].transform("mean")
    merged["race_odds_cv"] = (merged["race_implied_prob_std"] / race_implied_prob_mean.replace(0.0, np.nan)).fillna(0.0)
    if "venue_cd" not in merged.columns and "course_cd" in merged.columns:
        merged["venue_cd"] = merged["course_cd"]
    if "popularity" in merged.columns:
        pop = pd.to_numeric(merged["popularity"], errors="coerce")
        merged["loss_domain_odds5to10_pop4to6"] = (
            (merged["odds_t30"] >= 5.0) & (merged["odds_t30"] < 10.0) & (pop >= 4.0) & (pop <= 6.0)
        ).astype(int)
    else:
        merged["loss_domain_odds5to10_pop4to6"] = 0

    merged = _resolve_runtime_minutes_columns(merged)
    merged = append_meta_minutes_before_features(merged)

    # 出力列は下記ホワイトリストのみ。profitability 出力に同梱されうる
    # ``db_pre_race_odds`` 等 (Decision/研究 export) は入らない。メタ拡張は
    # meta_market_column_boundary_20260423.md 別合議。layer1_predictions... §4-3 参照。
    output_cols = [
        "race_id",
        "horse_number",
        "race_date",
        "target_win",
        "pred_proba",
        "odds_t30",
        "implied_prob",
        "confidence_gap",
        "base_ev",
        "raw_return",
        "target_return",
        "is_profitable_bet",
        "pred_rank",
        "base_pred_proba_rank",
        "odds_rank_t30",
        "odds_rank",
        "rank_gap",
        "odds_t30_log",
        "confidence_gap_rank_pct",
        "implied_prob_rank_pct",
        "base_ev_rank_pct",
        "race_confidence_gap_max",
        "gap_to_race_confidence_gap_max",
        "race_confidence_gap_p75",
        "race_confidence_gap_p90",
        "pred_proba_zscore_race",
        "confidence_gap_zscore_race",
        "race_confidence_gap_top2_spread",
        "race_implied_prob_std",
        "race_odds_cv",
        "month",
        "loss_domain_odds5to10_pop4to6",
    ]
    delta_cols = [
        "odds_secondary",
        "implied_prob_secondary",
        "odds_delta_abs",
        "odds_delta_ratio",
        "implied_prob_delta",
        "confidence_gap_secondary",
        "confidence_gap_delta",
    ]
    optional_cols = [
        "venue_cd",
        "course_cd",
        "track_cd",
        "distance",
        "starter_count",
        "grade_cd",
        "popularity",
    ]
    sc_cols = sorted([c for c in merged.columns if c.startswith("sc_")])
    mining_burden_cols = sorted(
        c
        for c in merged.columns
        if c.startswith(("dm_time", "dm_error", "tm_score", "burden_ratio", "weight_change_rate"))
    )
    output_cols += [c for c in optional_cols if c in merged.columns]
    output_cols += [c for c in delta_cols if c in merged.columns]
    output_cols += sc_cols
    output_cols += mining_burden_cols
    catboost_indep_cols = [
        "pred_proba_cat",
        "pred_proba_cat_zscore_race",
        "cat_lgb_gap",
        "cat_lgb_ratio",
        "confidence_gap_cat",
    ]
    output_cols += [c for c in catboost_indep_cols if c in merged.columns]
    if "odds_confirmed" in merged.columns:
        output_cols.append("odds_confirmed")
    if "odds_t30_source" in merged.columns:
        output_cols.append("odds_t30_source")
    output_cols = _extend_output_columns_with_runtime_minutes(output_cols, available_columns=set(merged.columns))
    output_cols += [c for c in META_TAU_FEATURE_COLUMNS if c in merged.columns]
    output_cols = [c for c in output_cols if c in merged.columns]

    excluded_partial_fallback_rows = 0
    if partial_fallback_rows > 0:
        log_fn = logger.error if partial_fallback_rows >= PARTIAL_FALLBACK_ROWS_ALERT_THRESHOLD else logger.warning
        log_fn(
            "partial_predictions_odds_fallback で確定オッズ由来行を検出",
            partial_fallback_rows=partial_fallback_rows,
            merged_rows=merged_rows,
            alert_threshold=PARTIAL_FALLBACK_ROWS_ALERT_THRESHOLD,
        )
    if not getattr(args, "no_exclude_partial_fallback_rows", False) and "odds_t30_source" in merged.columns:
        leak_mask = merged["odds_t30_source"] == "predictions_odds"
        excluded_partial_fallback_rows = int(leak_mask.sum())
        if excluded_partial_fallback_rows > 0:
            logger.info(
                "確定オッズ proxy 行をメタデータセットから除外",
                excluded_rows=excluded_partial_fallback_rows,
            )
            merged = merged.loc[~leak_mask].copy()

    out_df = merged[output_cols].sort_values(["race_date", "race_id", "horse_number"]).reset_index(drop=True)
    summary = BuildSummary(
        input_rows=input_rows,
        t30_source_rows=t30_source_rows,
        merged_rows=merged_rows,
        dropped_missing_t30=dropped_missing_t30,
        dropped_invalid_odds=dropped_invalid_odds,
        output_rows=len(out_df),
        return_clip_max=float(args.return_clip_max),
        odds_source=f"race_entries.odds_anomaly.snapshots.{args.odds_snapshot}",
        odds_data_kbn=None,
        used_fallback_data_kbn=None,
        used_predictions_odds_fallback=used_predictions_odds_fallback,
        fallback_reason=fallback_reason,
        odds_snapshot_key=args.odds_snapshot,
        secondary_odds_snapshot_key=secondary_snapshot_key,
        partial_fallback_rows=partial_fallback_rows,
        excluded_partial_fallback_rows=excluded_partial_fallback_rows,
        confirmed_odds_source=confirmed_odds_source_path,
        confirmed_odds_joined=confirmed_odds_joined,
        confirmed_odds_missing=confirmed_odds_missing,
    )
    return out_df, summary


def main() -> None:
    args = _parse_args()
    co_raw = args.confirmed_odds_source
    logger.info(
        "再学習段 R2 入出力パス (T3-3)",
        phase="R2",
        predictions_path=str(Path(args.predictions_path).resolve()),
        output_path=str(Path(args.output_path).resolve()),
        config_path=str(Path(args.config).resolve()) if args.config else None,
        confirmed_odds_source=str(Path(co_raw).resolve()) if co_raw else None,
    )
    output_path = Path(args.output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out_df, summary = build_meta_dataset(args)
    out_df.to_csv(output_path, index=False)

    summary_path = Path(args.summary_path) if args.summary_path else output_path.with_suffix(".summary.json")
    summary_path.write_text(json.dumps(asdict(summary), ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "メタデータセット構築が完了",
        output_path=str(output_path),
        summary_path=str(summary_path),
        output_rows=summary.output_rows,
        dropped_missing_t30=summary.dropped_missing_t30,
        dropped_invalid_odds=summary.dropped_invalid_odds,
        odds_source=summary.odds_source,
        used_predictions_odds_fallback=summary.used_predictions_odds_fallback,
    )


if __name__ == "__main__":
    main()
