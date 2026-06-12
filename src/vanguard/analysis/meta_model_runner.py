"""T4.5-03: 執行判定メタモデル学習ランナー.

meta dataset builder が出力したデータセットを入力に、
Walk-Forward で LightGBMRegressor(objective='huber') を学習し、
期待リターン予測と閾値ベット評価を実行する。
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal, NotRequired, TypedDict, cast

import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog
from pydantic import BaseModel, Field
from sklearn.decomposition import PCA
from sklearn.metrics import average_precision_score, mean_absolute_error

from vanguard.analysis.meta_deployment import persist_meta_deployment_artifacts
from vanguard.analysis.metrics_utils import compute_drawdown, compute_sharpe_ratio
from vanguard.analysis.pandas_datetime import as_normalized_timestamp
from vanguard.analysis.run_reproducibility_meta import build_run_reproducibility_meta, merge_run_meta
from vanguard.db.connection import get_connection

logger = structlog.get_logger()


class RunConfig(BaseModel):
    name: str
    seed: int = 42


class DataConfig(BaseModel):
    input_path: str
    target_column: str = "target_return"
    aux_target_column: str = "is_profitable_bet"


class PeriodConfig(BaseModel):
    train_start: str
    test_end: str
    fold_size_days: int = 30
    min_train_days: int = 120


class ModelConfig(BaseModel):
    objective: str = "huber"
    metric: str = "l1"
    n_estimators: int = 600
    learning_rate: float = 0.03
    max_depth: int = 5
    num_leaves: int = 31
    min_child_samples: int = 80
    min_child_weight: float = 1e-3
    subsample: float = 0.8
    colsample_bytree: float = 0.8
    reg_alpha: float = 1.0
    reg_lambda: float = 5.0
    early_stopping_rounds: int = 100


class StrategyConfig(BaseModel):
    thresholds: list[float] = Field(default_factory=lambda: [-0.20, -0.10, -0.05, 0.00, 0.02, 0.05])
    odds_slippage_rates: list[float] = Field(default_factory=lambda: [0.00, 0.03])
    max_bets_per_race: int = 2
    min_odds: float = 1.1
    max_odds: float = 80.0
    band_slippage_rates: dict[str, float] = Field(default_factory=dict)
    fixed_bet_amount: int = 100
    trigger_mode: Literal["absolute", "race_top1", "race_topk", "daily_top_ratio"] = "absolute"
    trigger_topk: int = 2
    trigger_daily_top_ratio: float = 0.05


class OperationsConfig(BaseModel):
    correction_factor_reference: float = 1.0
    correction_factor_warn_drift_pct: float = 0.08
    correction_factor_stop_drift_pct: float = 0.12
    correction_factor_warn_consecutive_limit: int = 2
    bet_size_scale: float = 1.0
    daily_stop_loss_rate: float = -0.03
    daily_stop_consecutive_losses: int = 6
    phase2_unlock_window_weeks: int = 8
    phase2_unlock_min_roi_proxy_corrected: float = 1.03
    phase2_unlock_max_drawdown: float = -0.05
    phase2_unlock_min_bets: int = 150
    manual_resume_required: bool = True
    operation_mode: Literal["execute", "preview"] = "execute"
    operation_lane: Literal["t60", "t30"] = "t30"
    dedupe_mode: Literal["none", "skip_existing", "prefer_current"] = "none"
    reference_bets_path: str | None = None
    stop_scope: Literal["global", "t60_only", "t30_only"] = "global"
    global_stop_state_path: str | None = None
    auto_apply_weekly_recommendation: bool = False
    weekly_progress_path: str = "artifacts/monitoring/mvp_weekly/progress.json"
    weekly_recommendation_week_label: str | None = None


class TextEmbeddingConfig(BaseModel):
    enabled: bool = False
    target_column: str = "kb_training_brief"
    target_columns: list[str] = Field(default_factory=list)
    n_components: int = Field(default=8, ge=1)
    pca_prefix: str = "emb_pca"
    min_samples_for_pca: int = Field(default=200, ge=1)


class FeatureControlConfig(BaseModel):
    drop_prefixes: list[str] = Field(default_factory=list)
    drop_columns: list[str] = Field(default_factory=list)


class MetaModelConfig(BaseModel):
    run: RunConfig
    data: DataConfig
    period: PeriodConfig
    model: ModelConfig = Field(default_factory=ModelConfig)
    strategy: StrategyConfig = Field(default_factory=StrategyConfig)
    operations: OperationsConfig = Field(default_factory=OperationsConfig)
    text_embedding: TextEmbeddingConfig = Field(default_factory=TextEmbeddingConfig)
    feature_control: FeatureControlConfig = Field(default_factory=FeatureControlConfig)


@dataclass
class FoldResult:
    fold_id: int
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    n_train: int
    n_test: int
    mae: float
    pr_auc: float


@dataclass
class ScenarioResult:
    threshold: float
    slippage_rate: float
    trigger_mode: str
    n_bets: int
    n_hits: int
    hit_rate: float
    total_bet: int
    total_return: int
    total_profit: int
    roi: float
    max_drawdown: float
    sharpe_ratio: float
    mean_pred_return: float
    guardrail_blocked_races: int = 0
    guardrail_triggered: bool = False
    guardrail_reasons: str = ""
    manual_resume_required: bool = True
    deduped_count: int = 0
    global_state_blocked_races: int = 0


class StopState(TypedDict):
    halted_dates: list[str]
    updated_at: str | None
    source_lane: NotRequired[str]
    source_run_name: NotRequired[str]
    source_run_dir: NotRequired[str]


@dataclass(frozen=True)
class RunnerOverrides:
    run_name: str | None = None
    seed: int | None = None
    embedding_enabled: bool | None = None
    embedding_target_columns: list[str] | None = None
    embedding_n_components: int | None = None
    embedding_min_samples_for_pca: int | None = None
    drop_feature_prefixes: list[str] | None = None
    drop_feature_columns: list[str] | None = None
    # True のとき v1〜v3 等を横比較するため、週次推奨オフ・bet_size_scale=1・日次停止を評価に載せない
    fair_compare: bool = False


def load_config(path: Path) -> MetaModelConfig:
    """TOML 設定をロードする."""
    import tomllib

    cfg_dict = tomllib.loads(path.read_text(encoding="utf-8"))
    return MetaModelConfig.model_validate(cfg_dict)


def _to_date(s: str) -> pd.Timestamp:
    return as_normalized_timestamp(s)


def _filter_period(df: pd.DataFrame, period: PeriodConfig) -> pd.DataFrame:
    start = _to_date(period.train_start)
    end = _to_date(period.test_end)
    race_date = pd.to_datetime(df["race_date"]).dt.normalize()
    out = df[(race_date >= start) & (race_date <= end)].copy()
    out["race_date"] = pd.to_datetime(out["race_date"]).dt.normalize()
    return out.sort_values(["race_date", "race_id", "horse_number"]).reset_index(drop=True)


def _exclude_confirmed_odds_leak_rows(
    df: pd.DataFrame,
    *,
    strict_odds_t30_source: bool = True,
) -> tuple[pd.DataFrame, int]:
    """``odds_t30_source=predictions_odds`` (確定オッズ proxy) 行を学習母集団から除外する."""
    if "odds_t30_source" not in df.columns:
        if strict_odds_t30_source:
            msg = "odds_t30_source 列が無い meta CSV は strict モードでは使用できない"
            raise ValueError(msg)
        return df, 0
    leak_mask = df["odds_t30_source"] == "predictions_odds"
    n_excluded = int(leak_mask.sum())
    if n_excluded == 0:
        return df, 0
    logger.warning(
        "meta 学習から確定オッズ proxy 行を除外",
        excluded_rows=n_excluded,
        rows_before=len(df),
    )
    return df.loc[~leak_mask].copy(), n_excluded


def _build_feature_columns(df: pd.DataFrame, *, target_col: str, aux_target_col: str) -> list[str]:
    exclude = {
        "race_id",
        "horse_number",
        "race_date",
        "target_win",
        "raw_return",
        # 確定オッズは事後情報であるため、特徴量としては常に除外する。
        "odds_confirmed",
        "odds_t30_source",
        # 確定人気 (data_division=7) は T-30 Meta 契約に反するため除外する。
        "popularity",
        target_col,
        aux_target_col,
    }
    cols = [c for c in df.columns if c not in exclude]
    numeric_cols = [c for c in cols if pd.api.types.is_numeric_dtype(df[c])]
    return sorted(numeric_cols)


def _apply_feature_control(feature_cols: list[str], control: FeatureControlConfig) -> list[str]:
    drop_columns = set(control.drop_columns)
    drop_prefixes = tuple(control.drop_prefixes)
    filtered: list[str] = []
    for col in feature_cols:
        if col in drop_columns:
            continue
        if drop_prefixes and col.startswith(drop_prefixes):
            continue
        filtered.append(col)
    return filtered


def _parse_vector_text(vector_text: str) -> np.ndarray | None:
    raw = vector_text.strip()
    if not raw:
        return None
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    if not raw:
        return None
    values = np.fromstring(raw, sep=",", dtype=float)
    if values.size == 0:
        return None
    return values


def _resolve_target_columns(emb_cfg: TextEmbeddingConfig) -> list[str]:
    if emb_cfg.target_columns:
        return [x for x in emb_cfg.target_columns if x]
    return [emb_cfg.target_column]


def _load_comment_embedding_vectors(
    *,
    start_date: str,
    end_date: str,
    target_columns: list[str],
) -> pd.DataFrame:
    sql = """
    SELECT DISTINCT ON (race_id, horse_number, target_column)
        race_id,
        horse_number,
        race_date,
        target_column,
        vector_data::text AS vector_text
    FROM race_comments_embeddings
    WHERE target_column = ANY(%s)
      AND (%s IS NULL OR race_date >= %s)
      AND (%s IS NULL OR race_date <= %s)
    ORDER BY race_id, horse_number, target_column, created_at DESC
    """
    params: tuple[object, ...] = (target_columns, start_date, start_date, end_date, end_date)
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
            columns = [desc.name for desc in cur.description]
        emb_df = pd.DataFrame(rows, columns=columns)
    emb_df["race_id"] = emb_df["race_id"].astype(str)
    emb_df["horse_number"] = pd.to_numeric(emb_df["horse_number"], errors="coerce").astype("Int64")
    emb_df = emb_df.dropna(subset=["horse_number"]).copy()
    emb_df["horse_number"] = emb_df["horse_number"].astype(int)
    emb_df["race_date"] = pd.to_datetime(emb_df["race_date"], errors="coerce").dt.normalize()
    emb_df = emb_df.dropna(subset=["race_date"]).copy()
    emb_df["embedding_vector"] = emb_df["vector_text"].astype(str).map(_parse_vector_text)
    emb_df = emb_df.drop(columns=["vector_text"])
    emb_df = emb_df.dropna(subset=["embedding_vector"]).copy()
    return emb_df


def _attach_comment_embeddings(df: pd.DataFrame, *, emb_cfg: TextEmbeddingConfig) -> pd.DataFrame:
    if not emb_cfg.enabled:
        out = df.copy()
        out["embedding_vector"] = None
        return out
    keyed = df.copy()
    # 再結合時に merge が embedding_vector_x/y を生成しないよう既存列を除去する
    if "embedding_vector" in keyed.columns:
        keyed = keyed.drop(columns=["embedding_vector"])
    keyed["race_id"] = keyed["race_id"].astype(str)
    keyed["horse_number"] = pd.to_numeric(keyed["horse_number"], errors="coerce").astype("Int64")
    keyed = keyed.dropna(subset=["horse_number"]).copy()
    keyed["horse_number"] = keyed["horse_number"].astype(int)
    target_columns = _resolve_target_columns(emb_cfg)
    start_date = str(pd.to_datetime(keyed["race_date"], errors="coerce").min().date())
    end_date = str(pd.to_datetime(keyed["race_date"], errors="coerce").max().date())
    emb_df = _load_comment_embedding_vectors(
        start_date=start_date,
        end_date=end_date,
        target_columns=target_columns,
    )
    if emb_df.empty:
        out = keyed.copy()
        out["embedding_vector"] = None
        return out
    wide = (
        emb_df.pivot_table(
            index=["race_id", "horse_number"],
            columns="target_column",
            values="embedding_vector",
            aggfunc="first",
        )
        .reset_index()
        .copy()
    )
    for target_column in target_columns:
        if target_column not in wide.columns:
            wide[target_column] = None

    def _concat_vector(row: pd.Series) -> np.ndarray | None:
        vectors: list[np.ndarray] = []
        for target_column in target_columns:
            value = row[target_column]
            if not isinstance(value, np.ndarray):
                return None
            vectors.append(value)
        return np.concatenate(vectors) if len(vectors) > 1 else vectors[0]

    wide["embedding_vector"] = wide.apply(_concat_vector, axis=1)
    wide = wide[["race_id", "horse_number", "embedding_vector"]]
    merged = keyed.merge(
        wide,
        on=["race_id", "horse_number"],
        how="left",
    )
    coverage = float(merged["embedding_vector"].notna().mean()) if len(merged) else 0.0
    logger.info(
        "コメントEmbeddingを結合",
        target_columns=target_columns,
        n_rows=len(merged),
        coverage=f"{coverage:.2%}",
        n_embeddings=len(wide),
    )
    return merged


def run_walk_forward_regression(
    df: pd.DataFrame,
    *,
    feature_cols: list[str],
    target_col: str,
    aux_target_col: str,
    fold_size_days: int,
    min_train_days: int,
    model_cfg: ModelConfig,
    text_embedding_cfg: TextEmbeddingConfig,
    seed: int,
) -> tuple[pd.DataFrame, list[FoldResult], dict[str, float]]:
    """回帰タスクの Walk-Forward を実行する."""
    unique_dates = sorted(df["race_date"].unique())
    n_dates = len(unique_dates)
    all_preds: list[pd.DataFrame] = []
    fold_results: list[FoldResult] = []
    pca_feature_cols = [f"{text_embedding_cfg.pca_prefix}_{i + 1}" for i in range(text_embedding_cfg.n_components)]
    all_feature_cols = feature_cols + (pca_feature_cols if text_embedding_cfg.enabled else [])
    importance_accum: dict[str, float] = {c: 0.0 for c in all_feature_cols}

    fold_id = 0
    # 疎な日次データでも設定値を尊重し、最低1日だけを下限とする。
    effective_min_train_days = min(max(1, min_train_days), max(n_dates - 1, 1))
    if effective_min_train_days != min_train_days:
        logger.warning(
            "min_train_days を実データ日数に合わせて調整",
            requested=min_train_days,
            effective=effective_min_train_days,
            n_dates=n_dates,
        )
    test_start_idx = effective_min_train_days
    while test_start_idx < n_dates:
        test_end_idx = min(test_start_idx + fold_size_days, n_dates)
        train_dates = unique_dates[:test_start_idx]
        test_dates = unique_dates[test_start_idx:test_end_idx]

        train_df = df[df["race_date"].isin(train_dates)].copy()
        test_df = df[df["race_date"].isin(test_dates)].copy()
        if len(train_df) < 200 or len(test_df) == 0:
            test_start_idx = test_end_idx
            continue

        train_dates_sorted = sorted(train_df["race_date"].unique())
        n_valid_dates = max(1, int(len(train_dates_sorted) * 0.2))
        valid_dates = set(train_dates_sorted[-n_valid_dates:])
        fit_df = train_df[~train_df["race_date"].isin(valid_dates)].copy()
        valid_df = train_df[train_df["race_date"].isin(valid_dates)].copy()
        if len(fit_df) < 100:
            fit_df = train_df
            valid_df = train_df

        fold_feature_cols = feature_cols
        if text_embedding_cfg.enabled:
            train_vectors = train_df["embedding_vector"].dropna().tolist()
            valid_vector_dims = [v.shape[0] for v in train_vectors if isinstance(v, np.ndarray)]
            enough_samples = len(train_vectors) >= max(
                text_embedding_cfg.min_samples_for_pca,
                text_embedding_cfg.n_components,
            )
            dims_consistent = len(set(valid_vector_dims)) == 1 if valid_vector_dims else False
            use_pca = bool(enough_samples and dims_consistent)
            for frame in (fit_df, valid_df, test_df):
                for col in pca_feature_cols:
                    frame[col] = 0.0
            if use_pca:
                pca = PCA(n_components=text_embedding_cfg.n_components, random_state=seed)
                train_matrix = np.vstack(train_vectors)
                pca.fit(train_matrix)
                for frame in (fit_df, valid_df, test_df):
                    mask = frame["embedding_vector"].notna()
                    if bool(mask.any()):
                        matrix = np.vstack(frame.loc[mask, "embedding_vector"].tolist())
                        transformed = pca.transform(matrix)
                        frame.loc[mask, pca_feature_cols] = transformed
            else:
                logger.warning(
                    "Embedding PCAをスキップ",
                    fold_id=fold_id,
                    enough_samples=enough_samples,
                    dims_consistent=dims_consistent,
                    n_vectors=len(train_vectors),
                )
            fold_feature_cols = feature_cols + pca_feature_cols

        model = lgb.LGBMRegressor(
            objective=model_cfg.objective,
            metric=model_cfg.metric,
            n_estimators=model_cfg.n_estimators,
            learning_rate=model_cfg.learning_rate,
            max_depth=model_cfg.max_depth,
            num_leaves=model_cfg.num_leaves,
            min_child_samples=model_cfg.min_child_samples,
            min_child_weight=model_cfg.min_child_weight,
            subsample=model_cfg.subsample,
            colsample_bytree=model_cfg.colsample_bytree,
            reg_alpha=model_cfg.reg_alpha,
            reg_lambda=model_cfg.reg_lambda,
            random_state=seed,
            n_jobs=-1,
            verbosity=-1,
        )
        model.fit(
            fit_df[fold_feature_cols],
            fit_df[target_col],
            eval_set=[(valid_df[fold_feature_cols], valid_df[target_col])],
            eval_metric="l1",
            callbacks=[
                lgb.early_stopping(stopping_rounds=model_cfg.early_stopping_rounds, verbose=False),
                lgb.log_evaluation(period=0),
            ],
        )

        pred_return = model.predict(test_df[fold_feature_cols])
        mae = float(mean_absolute_error(test_df[target_col], pred_return))
        y_aux = pd.to_numeric(test_df[aux_target_col], errors="coerce").fillna(0).astype(int)
        pr_auc = 0.0 if int(y_aux.sum()) == 0 else float(average_precision_score(y_aux, pred_return))

        pred_df = test_df.copy()
        pred_df["pred_return"] = pred_return
        all_preds.append(pred_df)

        importances = dict(zip(fold_feature_cols, model.feature_importances_, strict=True))
        for feat, imp in importances.items():
            importance_accum[feat] += float(imp)

        fold_results.append(
            FoldResult(
                fold_id=fold_id,
                train_start=str(train_dates[0]),
                train_end=str(train_dates[-1]),
                test_start=str(test_dates[0]),
                test_end=str(test_dates[-1]),
                n_train=len(train_df),
                n_test=len(test_df),
                mae=mae,
                pr_auc=pr_auc,
            )
        )
        fold_id += 1
        test_start_idx = test_end_idx

    if not all_preds:
        msg = "Walk-Forward の回帰予測が空である"
        raise ValueError(msg)

    n_folds = max(1, len(fold_results))
    avg_importance = {k: v / n_folds for k, v in importance_accum.items()}
    sorted_importance = dict(sorted(avg_importance.items(), key=lambda x: -x[1]))
    predictions = pd.concat(all_preds, ignore_index=True)
    return predictions, fold_results, sorted_importance


def evaluate_meta_scenario(
    predictions: pd.DataFrame,
    *,
    threshold: float,
    slippage_rate: float,
    strategy: StrategyConfig,
    daily_stop_loss_rate: float | None = None,
    daily_stop_consecutive_losses: int | None = None,
    manual_resume_required: bool = True,
) -> tuple[ScenarioResult, pd.DataFrame]:
    """pred_return 閾値でベットし、収益指標を評価する."""
    eval_df = predictions.copy()
    odds_t30 = pd.to_numeric(eval_df["odds_t30"], errors="coerce")
    effective_slippage = pd.Series(float(slippage_rate), index=eval_df.index, dtype=float)
    if strategy.band_slippage_rates:
        band_rate_35_10 = float(strategy.band_slippage_rates.get("3.5-10", slippage_rate))
        band_rate_10_30 = float(strategy.band_slippage_rates.get("10-30", slippage_rate))
        band_rate_30_plus = float(strategy.band_slippage_rates.get("30+", slippage_rate))
        mask_35_10 = (odds_t30 >= 3.5) & (odds_t30 < 10.0)
        mask_10_30 = (odds_t30 >= 10.0) & (odds_t30 < 30.0)
        mask_30_plus = (odds_t30 >= 30.0) & (odds_t30 <= 75.0)
        effective_slippage.loc[mask_35_10.fillna(False)] = np.clip(band_rate_35_10, 0.0, 0.99)
        effective_slippage.loc[mask_10_30.fillna(False)] = np.clip(band_rate_10_30, 0.0, 0.99)
        effective_slippage.loc[mask_30_plus.fillna(False)] = np.clip(band_rate_30_plus, 0.0, 0.99)
    eval_df["slippage_rate_effective"] = effective_slippage
    eval_df["odds_adj"] = odds_t30.clip(lower=strategy.min_odds, upper=strategy.max_odds) * (
        1.0 - eval_df["slippage_rate_effective"]
    )
    base_candidates = eval_df[
        (eval_df["odds_adj"] >= strategy.min_odds) & (eval_df["odds_adj"] <= strategy.max_odds)
    ].copy()
    if strategy.trigger_mode == "daily_top_ratio":
        # 相対評価モードでは pred_return の絶対閾値は使わず、日次上位率のみで選抜する。
        candidates = base_candidates
    else:
        candidates = base_candidates[base_candidates["pred_return"] > threshold].copy()

    if strategy.trigger_mode == "race_top1":
        bets = (
            candidates.sort_values(["race_id", "pred_return"], ascending=[True, False])
            .groupby("race_id", as_index=False, group_keys=False)
            .head(1)
            .copy()
        )
    elif strategy.trigger_mode == "race_topk":
        topk = max(1, int(strategy.trigger_topk))
        topk = min(topk, max(1, int(strategy.max_bets_per_race)))
        bets = (
            candidates.sort_values(["race_id", "pred_return"], ascending=[True, False])
            .groupby("race_id", as_index=False, group_keys=False)
            .head(topk)
            .copy()
        )
    elif strategy.trigger_mode == "daily_top_ratio":
        ratio = float(np.clip(strategy.trigger_daily_top_ratio, 1e-4, 1.0))
        ranked = candidates.sort_values(["race_date", "pred_return"], ascending=[True, False]).copy()
        ranked["daily_rank"] = ranked.groupby("race_date").cumcount() + 1
        ranked["daily_count"] = ranked.groupby("race_date")["race_id"].transform("count")
        ranked["daily_cut"] = np.ceil(ranked["daily_count"] * ratio).astype(int)
        bets = ranked[ranked["daily_rank"] <= ranked["daily_cut"]].copy()
        bets = (
            bets.sort_values(["race_id", "pred_return"], ascending=[True, False])
            .groupby("race_id", as_index=False, group_keys=False)
            .head(max(1, int(strategy.max_bets_per_race)))
            .copy()
        )
    else:
        bets = (
            candidates.sort_values(["race_id", "pred_return"], ascending=[True, False])
            .groupby("race_id", as_index=False, group_keys=False)
            .head(strategy.max_bets_per_race)
            .copy()
        )

    if bets.empty:
        return (
            ScenarioResult(
                threshold=threshold,
                slippage_rate=slippage_rate,
                trigger_mode=strategy.trigger_mode,
                n_bets=0,
                n_hits=0,
                hit_rate=0.0,
                total_bet=0,
                total_return=0,
                total_profit=0,
                roi=0.0,
                max_drawdown=0.0,
                sharpe_ratio=0.0,
                mean_pred_return=0.0,
                guardrail_blocked_races=0,
                guardrail_triggered=False,
                guardrail_reasons="",
                manual_resume_required=manual_resume_required,
            ),
            bets,
        )

    bets["bet_amount"] = int(strategy.fixed_bet_amount)
    bets["slippage_rate_applied"] = pd.to_numeric(bets["slippage_rate_effective"], errors="coerce").fillna(
        float(slippage_rate)
    )
    odds_t30_bets = pd.to_numeric(bets["odds_t30"], errors="coerce")
    bets["slippage_band"] = np.select(
        [
            (odds_t30_bets >= 3.5) & (odds_t30_bets < 10.0),
            (odds_t30_bets >= 10.0) & (odds_t30_bets < 30.0),
            (odds_t30_bets >= 30.0) & (odds_t30_bets <= 75.0),
        ],
        ["3.5-10", "10-30", "30+"],
        default="out_of_band",
    )
    bets["is_hit"] = (pd.to_numeric(bets["target_win"], errors="coerce").fillna(0).astype(int) == 1).astype(int)
    if "odds_confirmed" in bets.columns:
        settlement_odds = pd.to_numeric(bets["odds_confirmed"], errors="coerce").fillna(bets["odds_adj"])
    else:
        settlement_odds = bets["odds_adj"]
    bets["odds_settlement"] = settlement_odds
    bets["payout"] = np.where(
        bets["is_hit"] == 1,
        bets["bet_amount"] * settlement_odds,
        0.0,
    )
    bets["profit"] = bets["payout"] - bets["bet_amount"]

    blocked_races = 0
    guardrail_reasons: set[str] = set()
    guardrail_triggered = False
    if daily_stop_loss_rate is not None or daily_stop_consecutive_losses is not None:
        ordered = bets.sort_values(["race_date", "race_id", "pred_return"], ascending=[True, True, False]).copy()
        executed_chunks: list[pd.DataFrame] = []
        current_date: pd.Timestamp | None = None
        day_bet = 0.0
        day_profit = 0.0
        halted_today = False
        loss_streak = 0

        for (race_date, _race_id), race_bets in ordered.groupby(["race_date", "race_id"], sort=False):
            race_day = as_normalized_timestamp(race_date)
            if current_date is None or race_day != current_date:
                current_date = race_day
                day_bet = 0.0
                day_profit = 0.0
                halted_today = False

            if halted_today:
                blocked_races += 1
                continue

            executed_chunks.append(race_bets)
            day_bet += float(race_bets["bet_amount"].sum())
            day_profit += float(race_bets["profit"].sum())

            for profit in race_bets["profit"].tolist():
                if float(profit) < 0.0:
                    loss_streak += 1
                else:
                    loss_streak = 0

            triggered = False
            if daily_stop_loss_rate is not None and day_bet > 0.0:
                day_loss_rate = day_profit / day_bet
                if day_loss_rate <= float(daily_stop_loss_rate):
                    triggered = True
                    guardrail_reasons.add("daily_stop_loss_rate")
            if daily_stop_consecutive_losses is not None and loss_streak >= int(daily_stop_consecutive_losses):
                triggered = True
                guardrail_reasons.add("daily_stop_consecutive_losses")
            if triggered:
                halted_today = True

        bets = pd.concat(executed_chunks, ignore_index=True) if executed_chunks else ordered.iloc[0:0].copy()
        guardrail_triggered = bool(guardrail_reasons)

    daily = (
        bets.groupby("race_date", as_index=False)
        .agg(
            n_bets=("race_id", "count"),
            bet_amount_sum=("bet_amount", "sum"),
            payout_sum=("payout", "sum"),
            profit_sum=("profit", "sum"),
        )
        .sort_values("race_date")
    )

    total_bet = int(bets["bet_amount"].sum())
    total_return = int(bets["payout"].sum())
    total_profit = total_return - total_bet
    n_bets = len(bets)
    n_hits = int(bets["is_hit"].sum())
    hit_rate = n_hits / n_bets if n_bets > 0 else 0.0
    roi = total_return / total_bet if total_bet > 0 else 0.0
    max_dd = compute_drawdown(daily["profit_sum"], initial_capital=100_000.0) if not daily.empty else 0.0
    sharpe = compute_sharpe_ratio(daily["profit_sum"], initial_capital=100_000.0) if not daily.empty else 0.0

    result = ScenarioResult(
        threshold=threshold,
        slippage_rate=slippage_rate,
        trigger_mode=strategy.trigger_mode,
        n_bets=n_bets,
        n_hits=n_hits,
        hit_rate=hit_rate,
        total_bet=total_bet,
        total_return=total_return,
        total_profit=total_profit,
        roi=roi,
        max_drawdown=max_dd,
        sharpe_ratio=sharpe,
        mean_pred_return=float(bets["pred_return"].mean()),
        guardrail_blocked_races=int(blocked_races),
        guardrail_triggered=guardrail_triggered,
        guardrail_reasons="|".join(sorted(guardrail_reasons)),
        manual_resume_required=manual_resume_required,
    )
    return result, bets


def _compute_max_consecutive_losses(bets: pd.DataFrame) -> int:
    if bets.empty:
        return 0
    sort_cols = [c for c in ["race_date", "race_id", "horse_number"] if c in bets.columns]
    ordered = bets.sort_values(sort_cols, ascending=[True] * len(sort_cols)).copy() if sort_cols else bets.copy()
    losses = (pd.to_numeric(ordered["profit"], errors="coerce").fillna(0.0) < 0).astype(int).tolist()
    max_streak = 0
    current = 0
    for is_loss in losses:
        if is_loss == 1:
            current += 1
            max_streak = max(max_streak, current)
        else:
            current = 0
    return int(max_streak)


def _compute_daily_loss_rate_min(bets: pd.DataFrame) -> float:
    if bets.empty:
        return 0.0
    daily = (
        bets.groupby("race_date", as_index=False)
        .agg(
            daily_bet=("bet_amount", "sum"),
            daily_profit=("profit", "sum"),
        )
        .sort_values("race_date")
    )
    valid = daily["daily_bet"] > 0
    if not bool(valid.any()):
        return 0.0
    loss_rates = (daily.loc[valid, "daily_profit"] / daily.loc[valid, "daily_bet"]).astype(float)
    return float(loss_rates.min()) if not loss_rates.empty else 0.0


def _ticket_key_series(df: pd.DataFrame) -> pd.Series:
    horse_number = pd.to_numeric(df["horse_number"], errors="coerce").astype("Int64").astype(str)
    return df["race_id"].astype(str) + ":" + horse_number


def _apply_reference_dedupe(
    bets: pd.DataFrame,
    *,
    reference_bets_path: str | None,
    dedupe_mode: Literal["none", "skip_existing", "prefer_current"],
) -> tuple[pd.DataFrame, int]:
    if bets.empty or reference_bets_path is None or dedupe_mode == "none":
        return bets, 0
    ref_path = Path(reference_bets_path)
    if not ref_path.exists():
        logger.warning("reference_bets_path が存在しないため dedupe をスキップ", path=str(ref_path))
        return bets, 0
    ref_df = pd.read_csv(ref_path)
    if "race_id" not in ref_df.columns or "horse_number" not in ref_df.columns:
        logger.warning("reference_bets に必須列がないため dedupe をスキップ", path=str(ref_path))
        return bets, 0
    current = bets.copy()
    current["ticket_key"] = _ticket_key_series(current)
    ref = ref_df.copy()
    ref["ticket_key"] = _ticket_key_series(ref)
    ref_keys = set(ref["ticket_key"].dropna().astype(str))
    overlap_mask = current["ticket_key"].isin(ref_keys)
    overlap_count = int(overlap_mask.sum())
    if dedupe_mode == "prefer_current":
        return current.drop(columns=["ticket_key"]), overlap_count
    kept = current[~overlap_mask].copy().drop(columns=["ticket_key"])
    return kept, overlap_count


def _build_result_from_bets(
    bets: pd.DataFrame,
    *,
    threshold: float,
    slippage_rate: float,
    trigger_mode: str,
    blocked_races: int,
    guardrail_triggered: bool,
    guardrail_reasons: str,
    manual_resume_required: bool,
    deduped_count: int,
    global_state_blocked_races: int,
) -> ScenarioResult:
    if bets.empty:
        return ScenarioResult(
            threshold=threshold,
            slippage_rate=slippage_rate,
            trigger_mode=trigger_mode,
            n_bets=0,
            n_hits=0,
            hit_rate=0.0,
            total_bet=0,
            total_return=0,
            total_profit=0,
            roi=0.0,
            max_drawdown=0.0,
            sharpe_ratio=0.0,
            mean_pred_return=0.0,
            guardrail_blocked_races=blocked_races,
            guardrail_triggered=guardrail_triggered,
            guardrail_reasons=guardrail_reasons,
            manual_resume_required=manual_resume_required,
            deduped_count=deduped_count,
            global_state_blocked_races=global_state_blocked_races,
        )
    daily = (
        bets.groupby("race_date", as_index=False)
        .agg(
            n_bets=("race_id", "count"),
            bet_amount_sum=("bet_amount", "sum"),
            payout_sum=("payout", "sum"),
            profit_sum=("profit", "sum"),
        )
        .sort_values("race_date")
    )
    total_bet = int(bets["bet_amount"].sum())
    total_return = int(bets["payout"].sum())
    total_profit = total_return - total_bet
    n_bets = len(bets)
    n_hits = int(bets["is_hit"].sum())
    hit_rate = n_hits / n_bets if n_bets > 0 else 0.0
    roi = total_return / total_bet if total_bet > 0 else 0.0
    max_dd = compute_drawdown(daily["profit_sum"], initial_capital=100_000.0) if not daily.empty else 0.0
    sharpe = compute_sharpe_ratio(daily["profit_sum"], initial_capital=100_000.0) if not daily.empty else 0.0
    return ScenarioResult(
        threshold=threshold,
        slippage_rate=slippage_rate,
        trigger_mode=trigger_mode,
        n_bets=n_bets,
        n_hits=n_hits,
        hit_rate=hit_rate,
        total_bet=total_bet,
        total_return=total_return,
        total_profit=total_profit,
        roi=roi,
        max_drawdown=max_dd,
        sharpe_ratio=sharpe,
        mean_pred_return=float(bets["pred_return"].mean()),
        guardrail_blocked_races=int(blocked_races),
        guardrail_triggered=guardrail_triggered,
        guardrail_reasons=guardrail_reasons,
        manual_resume_required=manual_resume_required,
        deduped_count=deduped_count,
        global_state_blocked_races=global_state_blocked_races,
    )


def _load_stop_state(path: Path) -> StopState:
    if not path.exists():
        return StopState(halted_dates=[], updated_at=None)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return StopState(halted_dates=[], updated_at=None)
    halted = data.get("halted_dates", [])
    if not isinstance(halted, list):
        halted = []
    raw_updated_at = data.get("updated_at")
    updated_at = raw_updated_at if isinstance(raw_updated_at, str) else None
    state: StopState = StopState(halted_dates=[str(x) for x in halted], updated_at=updated_at)
    for key in ("source_lane", "source_run_name", "source_run_dir"):
        value = data.get(key)
        if isinstance(value, str):
            state[key] = value
    return state


def _save_stop_state(path: Path, state: StopState) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _resolve_weekly_recommendation_scale(
    operations: OperationsConfig,
) -> tuple[float, dict[str, object]]:
    info: dict[str, object] = {
        "enabled": bool(operations.auto_apply_weekly_recommendation),
        "applied": False,
        "source_path": operations.weekly_progress_path,
        "selected_week_label": None,
        "recommended_action": "continue",
        "recommended_reason": "auto_apply_disabled",
        "recommended_bet_size_scale": 1.0,
    }
    if not operations.auto_apply_weekly_recommendation:
        return 1.0, info

    progress_path = Path(operations.weekly_progress_path)
    if not progress_path.exists():
        info["recommended_reason"] = "progress_not_found"
        logger.warning("週次進捗ファイルが見つからないため自動縮小をスキップ", progress_path=str(progress_path))
        return 1.0, info

    try:
        progress = json.loads(progress_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        info["recommended_reason"] = "progress_json_invalid"
        logger.warning("週次進捗ファイルのJSON読込に失敗したため自動縮小をスキップ", progress_path=str(progress_path))
        return 1.0, info

    entries_raw = progress.get("entries", [])
    entries = entries_raw if isinstance(entries_raw, list) else []
    if not entries:
        info["recommended_reason"] = "progress_entries_empty"
        return 1.0, info

    target_week = operations.weekly_recommendation_week_label
    selected: dict[str, object] | None = None
    if target_week is not None:
        selected = next((e for e in entries if isinstance(e, dict) and e.get("week_label") == target_week), None)
        if selected is None:
            info["recommended_reason"] = "target_week_not_found"
            return 1.0, info
    else:
        dict_entries = [e for e in entries if isinstance(e, dict)]
        if not dict_entries:
            info["recommended_reason"] = "progress_entries_empty"
            return 1.0, info
        selected = sorted(dict_entries, key=lambda e: str(e.get("generated_at", "")))[-1]

    op_rec = selected.get("operation_recommendation")
    if not isinstance(op_rec, dict):
        info["recommended_reason"] = "operation_recommendation_missing"
        return 1.0, info

    try:
        rec_scale = float(op_rec.get("recommended_bet_size_scale", 1.0))
    except (TypeError, ValueError):
        info["recommended_reason"] = "recommended_scale_invalid"
        return 1.0, info
    if rec_scale < 0.0:
        info["recommended_reason"] = "recommended_scale_negative"
        return 1.0, info

    info.update(
        {
            "applied": True,
            "selected_week_label": selected.get("week_label"),
            "recommended_action": str(op_rec.get("action", "continue")),
            "recommended_reason": str(op_rec.get("reason", "unknown")),
            "recommended_bet_size_scale": rec_scale,
        }
    )
    return rec_scale, info


def _extract_halted_dates(
    bets: pd.DataFrame,
    *,
    daily_stop_loss_rate: float,
    daily_stop_consecutive_losses: int,
) -> list[str]:
    if bets.empty:
        return []
    ordered = bets.sort_values(["race_date", "race_id", "pred_return"], ascending=[True, True, False]).copy()
    current_date: pd.Timestamp | None = None
    day_bet = 0.0
    day_profit = 0.0
    halted_today = False
    loss_streak = 0
    halted_dates: list[str] = []
    for _, race_bets in ordered.groupby(["race_date", "race_id"], sort=False):
        race_day = as_normalized_timestamp(race_bets["race_date"].iloc[0])
        if current_date is None or race_day != current_date:
            current_date = race_day
            day_bet = 0.0
            day_profit = 0.0
            halted_today = False
        if halted_today:
            continue
        day_bet += float(race_bets["bet_amount"].sum())
        day_profit += float(race_bets["profit"].sum())
        for profit in race_bets["profit"].tolist():
            if float(profit) < 0.0:
                loss_streak += 1
            else:
                loss_streak = 0
        triggered = day_bet > 0.0 and (day_profit / day_bet) <= daily_stop_loss_rate
        triggered = triggered or (loss_streak >= daily_stop_consecutive_losses)
        if triggered:
            halted_today = True
            halted_dates.append(str(race_day.date()))
    return halted_dates


def _apply_overrides(cfg: MetaModelConfig, overrides: RunnerOverrides | None) -> MetaModelConfig:
    if overrides is None:
        return cfg
    cfg_dict = cfg.model_dump()
    if overrides.run_name is not None:
        cfg_dict["run"]["name"] = overrides.run_name
    if overrides.seed is not None:
        cfg_dict["run"]["seed"] = overrides.seed
    if overrides.embedding_enabled is not None:
        cfg_dict["text_embedding"]["enabled"] = overrides.embedding_enabled
    if overrides.embedding_target_columns is not None:
        cfg_dict["text_embedding"]["target_columns"] = overrides.embedding_target_columns
    if overrides.embedding_n_components is not None:
        cfg_dict["text_embedding"]["n_components"] = overrides.embedding_n_components
    if overrides.embedding_min_samples_for_pca is not None:
        cfg_dict["text_embedding"]["min_samples_for_pca"] = overrides.embedding_min_samples_for_pca
    if overrides.drop_feature_prefixes is not None:
        cfg_dict["feature_control"]["drop_prefixes"] = overrides.drop_feature_prefixes
    if overrides.drop_feature_columns is not None:
        cfg_dict["feature_control"]["drop_columns"] = overrides.drop_feature_columns
    if overrides.fair_compare:
        cfg_dict["operations"]["auto_apply_weekly_recommendation"] = False
        cfg_dict["operations"]["bet_size_scale"] = 1.0
    return MetaModelConfig.model_validate(cfg_dict)


def run(config_path: Path, output_root: Path, *, overrides: RunnerOverrides | None = None) -> Path:
    """T4.5-03 メタモデル学習を実行する."""
    cfg = _apply_overrides(load_config(config_path), overrides)
    fair_compare = bool(overrides and overrides.fair_compare)
    started_at = datetime.now()

    logger.info(
        "再学習段 R3 入出力パス (T3-3)",
        phase="R3",
        config_path=str(config_path.resolve()),
        output_root=str(output_root.resolve()),
        meta_input_csv=str(Path(cfg.data.input_path).resolve()),
        run_name=cfg.run.name,
        test_end=cfg.period.test_end,
    )

    df = pd.read_csv(cfg.data.input_path)
    scoped_df = _filter_period(df, cfg.period)
    scoped_df, excluded_odds_leak = _exclude_confirmed_odds_leak_rows(scoped_df)
    if excluded_odds_leak > 0 and scoped_df.empty:
        msg = "確定オッズ proxy 行の除外後に学習データが空になった"
        raise ValueError(msg)
    feature_cols = _build_feature_columns(
        scoped_df,
        target_col=cfg.data.target_column,
        aux_target_col=cfg.data.aux_target_column,
    )
    feature_cols = _apply_feature_control(feature_cols, cfg.feature_control)
    if not feature_cols:
        msg = "学習に使用可能な数値特徴量が存在しない"
        raise ValueError(msg)

    scoped_with_embeddings = _attach_comment_embeddings(scoped_df, emb_cfg=cfg.text_embedding)
    predictions, fold_results, feature_importances = run_walk_forward_regression(
        scoped_with_embeddings,
        feature_cols=feature_cols,
        target_col=cfg.data.target_column,
        aux_target_col=cfg.data.aux_target_column,
        fold_size_days=cfg.period.fold_size_days,
        min_train_days=cfg.period.min_train_days,
        model_cfg=cfg.model,
        text_embedding_cfg=cfg.text_embedding,
        seed=cfg.run.seed,
    )

    run_dir = output_root / cfg.run.name / started_at.strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    logger.info(
        "再学習段 R3 実行ディレクトリ確定 (T3-3)",
        phase="R3",
        run_dir=str(run_dir.resolve()),
        predictions_meta_csv=str((run_dir / "predictions_meta.csv").resolve()),
        run_meta_json=str((run_dir / "run_meta.json").resolve()),
    )

    predictions.to_csv(run_dir / "predictions_meta.csv", index=False)
    fold_df = pd.DataFrame([asdict(x) for x in fold_results])
    fold_df.to_csv(run_dir / "fold_summary.csv", index=False)

    imp_df = (
        pd.DataFrame([{"feature": k, "importance": float(v)} for k, v in feature_importances.items()])
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )
    imp_df["rank"] = imp_df.index + 1
    imp_df.to_csv(run_dir / "feature_importance_meta.csv", index=False)

    predictions_eval = predictions.copy()
    global_state_blocked_races = 0
    stop_state_path = (
        Path(cfg.operations.global_stop_state_path) if cfg.operations.global_stop_state_path is not None else None
    )
    stop_state: StopState = (
        _load_stop_state(stop_state_path)
        if stop_state_path is not None
        else StopState(
            halted_dates=[],
            updated_at=None,
        )
    )
    halted_dates = set(stop_state["halted_dates"])
    if halted_dates and cfg.operations.operation_lane == "t30" and cfg.operations.stop_scope == "global":
        race_dates = pd.to_datetime(predictions_eval["race_date"], errors="coerce").dt.date.astype(str)
        blocked_mask = race_dates.isin(halted_dates)
        if bool(blocked_mask.any()):
            global_state_blocked_races = int(predictions_eval.loc[blocked_mask, "race_id"].astype(str).nunique())
            predictions_eval = predictions_eval.loc[~blocked_mask].copy()
            logger.info(
                "共有停止状態により T-30 候補日を除外",
                blocked_races=global_state_blocked_races,
                blocked_dates=len(halted_dates),
            )

    apply_stop = not fair_compare and (
        cfg.operations.stop_scope == "global"
        or (cfg.operations.stop_scope == "t60_only" and cfg.operations.operation_lane == "t60")
        or (cfg.operations.stop_scope == "t30_only" and cfg.operations.operation_lane == "t30")
    )

    weekly_scale, weekly_scale_info = _resolve_weekly_recommendation_scale(cfg.operations)
    applied_bet_size_scale = float(cfg.operations.bet_size_scale) * float(weekly_scale)
    scaled_bet_amount = max(1, round(float(cfg.strategy.fixed_bet_amount) * applied_bet_size_scale))
    eval_strategy = cfg.strategy.model_copy(update={"fixed_bet_amount": scaled_bet_amount})

    scenario_rows: list[ScenarioResult] = []
    best_bets = pd.DataFrame()
    best_result: ScenarioResult | None = None
    for slippage in cfg.strategy.odds_slippage_rates:
        for threshold in cfg.strategy.thresholds:
            raw_result, bets = evaluate_meta_scenario(
                predictions_eval,
                threshold=threshold,
                slippage_rate=slippage,
                strategy=eval_strategy,
                daily_stop_loss_rate=cfg.operations.daily_stop_loss_rate if apply_stop else None,
                daily_stop_consecutive_losses=cfg.operations.daily_stop_consecutive_losses if apply_stop else None,
                manual_resume_required=cfg.operations.manual_resume_required,
            )
            bets_deduped, deduped_count = _apply_reference_dedupe(
                bets,
                reference_bets_path=cfg.operations.reference_bets_path,
                dedupe_mode=cfg.operations.dedupe_mode,
            )
            result = _build_result_from_bets(
                bets_deduped,
                threshold=raw_result.threshold,
                slippage_rate=raw_result.slippage_rate,
                trigger_mode=raw_result.trigger_mode,
                blocked_races=raw_result.guardrail_blocked_races,
                guardrail_triggered=raw_result.guardrail_triggered,
                guardrail_reasons=raw_result.guardrail_reasons,
                manual_resume_required=raw_result.manual_resume_required,
                deduped_count=deduped_count,
                global_state_blocked_races=global_state_blocked_races,
            )
            scenario_rows.append(result)
            if best_result is None or result.roi > best_result.roi:
                best_result = result
                best_bets = bets_deduped

    scenario_df = pd.DataFrame([asdict(x) for x in scenario_rows]).sort_values(
        ["roi", "n_bets", "threshold"],
        ascending=[False, False, True],
    )
    scenario_df.to_csv(run_dir / "scenario_summary.csv", index=False)
    if not best_bets.empty:
        best_bets.to_csv(run_dir / "bets_detail.csv", index=False)

    mean_mae = float(fold_df["mae"].mean()) if not fold_df.empty else float("nan")
    mean_pr_auc = float(fold_df["pr_auc"].mean()) if not fold_df.empty else float("nan")
    if best_result is None:
        msg = "シナリオ評価結果が空である"
        raise ValueError(msg)

    best_roi_corrected_proxy = float(best_result.roi) * float(cfg.operations.correction_factor_reference)
    effective_feature_count = len(feature_importances)
    min_daily_loss_rate = _compute_daily_loss_rate_min(best_bets)
    max_consecutive_losses = _compute_max_consecutive_losses(best_bets)
    daily_stop_triggered = (
        bool(min_daily_loss_rate <= float(cfg.operations.daily_stop_loss_rate)) if apply_stop else False
    )
    losing_streak_triggered = (
        bool(max_consecutive_losses >= int(cfg.operations.daily_stop_consecutive_losses)) if apply_stop else False
    )
    phase2_unlock_ready = bool(
        best_roi_corrected_proxy >= float(cfg.operations.phase2_unlock_min_roi_proxy_corrected)
        and best_result.max_drawdown >= float(cfg.operations.phase2_unlock_max_drawdown)
        and best_result.n_bets >= int(cfg.operations.phase2_unlock_min_bets)
    )

    report_lines = [
        f"# Meta Model Report: {cfg.run.name}",
        "",
        "## Summary",
        "",
        f"- input_path: `{cfg.data.input_path}`",
        f"- rows(scoped): `{len(scoped_df)}`",
        f"- n_features: `{effective_feature_count}`",
        f"- objective: `{cfg.model.objective}`",
        f"- metric: `{cfg.model.metric}`",
        f"- mean_mae: `{mean_mae:.6f}`",
        f"- mean_pr_auc: `{mean_pr_auc:.6f}`",
        f"- best_threshold: `{best_result.threshold:.3f}`",
        f"- best_slippage: `{best_result.slippage_rate:.2%}`",
        f"- bet_size_scale(base): `{cfg.operations.bet_size_scale:.3f}`",
        f"- bet_size_scale(weekly_recommendation): `{weekly_scale:.3f}`",
        f"- bet_size_scale(applied): `{applied_bet_size_scale:.3f}`",
        f"- fixed_bet_amount(base): `{cfg.strategy.fixed_bet_amount}`",
        f"- fixed_bet_amount(applied): `{scaled_bet_amount}`",
        f"- weekly_recommendation_week: `{weekly_scale_info.get('selected_week_label')}`",
        f"- weekly_recommendation_action: `{weekly_scale_info.get('recommended_action')}`",
        f"- weekly_recommendation_reason: `{weekly_scale_info.get('recommended_reason')}`",
        f"- best_roi: `{best_result.roi:.3f}`",
        f"- best_roi_proxy_corrected: `{best_roi_corrected_proxy:.3f}`",
        f"- best_n_bets: `{best_result.n_bets}`",
        f"- best_max_drawdown: `{best_result.max_drawdown:.1%}`",
        f"- best_sharpe_ratio: `{best_result.sharpe_ratio:.3f}`",
        f"- min_daily_loss_rate: `{min_daily_loss_rate:.2%}`",
        f"- max_consecutive_losses: `{max_consecutive_losses}`",
        f"- daily_stop_triggered: `{daily_stop_triggered}`",
        f"- losing_streak_triggered: `{losing_streak_triggered}`",
        f"- guardrail_blocked_races: `{best_result.guardrail_blocked_races}`",
        f"- guardrail_triggered: `{best_result.guardrail_triggered}`",
        f"- guardrail_reasons: `{best_result.guardrail_reasons or 'none'}`",
        f"- phase2_unlock_ready: `{phase2_unlock_ready}`",
        "",
        "## Notes",
        "",
        "- 学習は `target_return` 回帰、監査は `is_profitable_bet` への PR-AUC で実施した。",
        "- 執行判定は `pred_return > θ` を基本とし、日次停止条件(損失率/連敗)を適用した。",
    ]
    if fair_compare:
        report_lines.insert(
            -2,
            "- **fair_compare**: 週次推奨オフ・`bet_size_scale=1.0`・日次停止を評価に適用しない (横比較用)。",
        )
    (run_dir / "report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    if (
        stop_state_path is not None
        and cfg.operations.operation_lane == "t60"
        and cfg.operations.stop_scope == "global"
        and apply_stop
    ):
        halted = _extract_halted_dates(
            best_bets,
            daily_stop_loss_rate=float(cfg.operations.daily_stop_loss_rate),
            daily_stop_consecutive_losses=int(cfg.operations.daily_stop_consecutive_losses),
        )
        merged = sorted(set(halted_dates | set(halted)))
        state_out: StopState = {
            "halted_dates": merged,
            "updated_at": datetime.now().isoformat(),
            "source_lane": cfg.operations.operation_lane,
            "source_run_name": cfg.run.name,
            "source_run_dir": str(run_dir),
        }
        _save_stop_state(stop_state_path, state_out)

    run_meta = {
        "run_name": cfg.run.name,
        "fair_compare": fair_compare,
        "started_at": started_at.isoformat(),
        "finished_at": datetime.now().isoformat(),
        "config_path": str(config_path),
        "input_path": cfg.data.input_path,
        "objective": cfg.model.objective,
        "metric": cfg.model.metric,
        "rows_scoped": len(scoped_df),
        "n_features": effective_feature_count,
        "mean_mae": mean_mae,
        "mean_pr_auc": mean_pr_auc,
        "best_scenario": asdict(best_result),
        "best_roi_proxy_corrected": best_roi_corrected_proxy,
        "operations": cfg.operations.model_dump(),
        "text_embedding": cfg.text_embedding.model_dump(),
        "feature_control": cfg.feature_control.model_dump(),
        "operation_checks": {
            "min_daily_loss_rate": min_daily_loss_rate,
            "daily_stop_loss_rate_threshold": cfg.operations.daily_stop_loss_rate,
            "daily_stop_triggered": daily_stop_triggered,
            "max_consecutive_losses": max_consecutive_losses,
            "daily_stop_consecutive_losses_threshold": cfg.operations.daily_stop_consecutive_losses,
            "losing_streak_triggered": losing_streak_triggered,
            "guardrail_blocked_races": int(best_result.guardrail_blocked_races),
            "guardrail_triggered": bool(best_result.guardrail_triggered),
            "guardrail_reasons": best_result.guardrail_reasons,
            "deduped_count": int(best_result.deduped_count),
            "global_state_blocked_races": int(best_result.global_state_blocked_races),
            "phase2_unlock_ready": phase2_unlock_ready,
            "phase2_unlock_window_weeks": cfg.operations.phase2_unlock_window_weeks,
            "phase2_unlock_roi_proxy_corrected": best_roi_corrected_proxy,
            "phase2_unlock_min_roi_proxy_corrected": cfg.operations.phase2_unlock_min_roi_proxy_corrected,
            "phase2_unlock_max_drawdown": cfg.operations.phase2_unlock_max_drawdown,
            "phase2_unlock_min_bets": cfg.operations.phase2_unlock_min_bets,
            "manual_resume_required": cfg.operations.manual_resume_required,
            "bet_size_scale_base": float(cfg.operations.bet_size_scale),
            "bet_size_scale_weekly_recommendation": float(weekly_scale),
            "bet_size_scale_applied": float(applied_bet_size_scale),
            "fixed_bet_amount_applied": int(scaled_bet_amount),
            "weekly_recommendation": weekly_scale_info,
        },
    }
    repro = build_run_reproducibility_meta(
        config_path=config_path,
        config_dict=cfg.model_dump(mode="json"),
        run_dir=run_dir,
        input_row_counts_by_period={"rows_scoped": len(scoped_df)},
    )
    run_meta = merge_run_meta(cast("dict[str, object]", run_meta), repro)
    (run_dir / "run_meta.json").write_text(json.dumps(run_meta, ensure_ascii=False, indent=2), encoding="utf-8")

    persist_meta_deployment_artifacts(scoped_df=scoped_with_embeddings, cfg=cfg)

    logger.info("メタモデルラン完了", run_dir=str(run_dir))
    return run_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="T4.5-03 メタモデル学習ランナー")
    parser.add_argument(
        "--config",
        default="configs/backtest/meta_model_t503.toml",
        help="実行設定 TOML パス",
    )
    parser.add_argument(
        "--output-root",
        default="artifacts/meta_model",
        help="成果物出力ルート",
    )
    parser.add_argument("--override-run-name", help="run.name の上書き")
    parser.add_argument("--override-seed", type=int, help="run.seed の上書き")
    parser.add_argument(
        "--embedding-enabled",
        choices=["true", "false"],
        help="text_embedding.enabled の上書き",
    )
    parser.add_argument(
        "--embedding-target-columns",
        help="Embedding対象カラム(カンマ区切り。例: kb_training_brief,kb_stable_comment)",
    )
    parser.add_argument("--embedding-n-components", type=int, help="text_embedding.n_components の上書き")
    parser.add_argument("--embedding-min-samples-for-pca", type=int, help="PCA実行の最小サンプル数")
    parser.add_argument(
        "--drop-feature-prefixes",
        help="除外する特徴量プレフィックス(カンマ区切り。例: sc_,ta_)",
    )
    parser.add_argument(
        "--drop-feature-columns",
        help="除外する特徴量カラム(カンマ区切り)",
    )
    parser.add_argument(
        "--fair-compare",
        action="store_true",
        help="週次推奨オフ・bet_size_scale=1・日次停止を評価に載せず、戦略間の横比較を行う",
    )
    return parser.parse_args()


def _parse_csv_option(raw: str | None) -> list[str] | None:
    if raw is None:
        return None
    parts = [x.strip() for x in raw.split(",")]
    values = [x for x in parts if x]
    return values


def main() -> None:
    args = parse_args()
    overrides = RunnerOverrides(
        run_name=args.override_run_name,
        seed=args.override_seed,
        embedding_enabled=None if args.embedding_enabled is None else (args.embedding_enabled == "true"),
        embedding_target_columns=_parse_csv_option(args.embedding_target_columns),
        embedding_n_components=args.embedding_n_components,
        embedding_min_samples_for_pca=args.embedding_min_samples_for_pca,
        drop_feature_prefixes=_parse_csv_option(args.drop_feature_prefixes),
        drop_feature_columns=_parse_csv_option(args.drop_feature_columns),
        fair_compare=bool(args.fair_compare),
    )
    run(Path(args.config), Path(args.output_root), overrides=overrides)


if __name__ == "__main__":
    main()
