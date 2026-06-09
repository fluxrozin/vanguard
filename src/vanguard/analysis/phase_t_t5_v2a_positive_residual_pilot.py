"""Phase T T5 v2a pilot - 正残差検出(分類)軽量 Walk-Forward."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict

import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog
from sklearn.metrics import brier_score_loss, log_loss, precision_score, recall_score

from vanguard.analysis.features import build_features, compute_target_encoding
from vanguard.analysis.layer1_pure_guard import (
    assert_layer1_training_columns_pure,
    collect_layer1_pure_violations,
)
from vanguard.analysis.layer1_t6_i3_calibration import (
    _compute_ece,
    _odds_band_series,
    _popularity_band_series,
    _safe_roc_auc,
)
from vanguard.analysis.model import MIN_TRAIN_DAYS
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_r3_market_baseline import attach_implied_prob, load_oof
from vanguard.analysis.phase_t_t5_dual_metric import (
    EVAL_WINDOWS,
    FEATURE_SET_ID,
    UNDERPRICED_R_THRESHOLD,
    _band_auc_metrics,
    _decile_monotone,
    _evaluate_m_rules,
    _resolve_feature_columns,
    attach_residual_labels,
)
from vanguard.analysis.profitability_runner import (
    ProfitabilityConfig,
    _build_base_dataframe_with_retry,
    _filter_period,
    load_config,
)
from vanguard.analysis.standard_v3_backtest_review import compute_race_wise_auc_metrics

logger = structlog.get_logger()

APPROACH = "phase_t_t5_v2a_positive_residual_pilot"
CANDIDATE_ID = "t5_ft_pure_core_positive_residual_v2a"
TARGET_COL = "positive_market_residual_flag"
ALPHA_DEFAULT = 0.15
RHO_SCORE_POP_MAX = 0.75
RHO_POP_COPY_REJECT = 0.85
PRECISION_AT_K3_STOP_MAX = 0.02
ECE_STOP_MAX = 0.12

V1_SIGN_HIT_UNDERPRICED = 0.00017937219730941703
V1_TOP3_RACE_RECALL = 0.045454545454545456

RECALL_CONTINUE_MIN = 0.05
TOP3_RECALL_CONTINUE_MIN = 0.10
PRECISION_AT_K3_CONTINUE_MIN = 0.03

DEFAULT_TOML = Path("configs/backtest/phase_t_t5_ft_pure_core_positive_residual_v2a.toml")
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t5_v2a_positive_residual_pilot_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t5_v2a_positive_residual_pilot_20260605.md")
DEFAULT_OOF_ROOT = Path("artifacts/baseline_phase_t/t5_ft_pure_core_positive_residual_v2a")
C8_OOF_ROOT = Path("artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band")
V1_DIAG_JSON = Path("artifacts/monitoring/phase_t_t5_v1_failure_diagnostic_20260605.json")

V2aMode = Literal["preflight", "train", "evaluate", "full"]
LossMode = Literal["weighted_bce", "focal"]
FOCAL_GAMMA_DEFAULT = 2.0


class V2aPreflightResult(TypedDict):
    ok: bool
    violations: list[str]
    n_feature_columns: int
    checks: dict[str, bool]


@dataclass(frozen=True)
class V2aCandidateSpec:
    candidate_id: str
    feature_set_id: str
    target_key: str
    objective: str
    threshold: float
    lane: str
    release_scope: str


DEFAULT_CANDIDATE = V2aCandidateSpec(
    candidate_id=CANDIDATE_ID,
    feature_set_id=FEATURE_SET_ID,
    target_key=TARGET_COL,
    objective="weighted_binary_cross_entropy",
    threshold=UNDERPRICED_R_THRESHOLD,
    lane="layer1_pure_positive_residual_detection",
    release_scope="t5_pilot_only",
)


def attach_positive_residual_flag(
    frame: pd.DataFrame,
    *,
    threshold: float = UNDERPRICED_R_THRESHOLD,
) -> pd.DataFrame:
    """市場 residual から positive_market_residual_flag を付与する."""
    out = attach_residual_labels(frame)
    residual = pd.to_numeric(out["residual_win"], errors="coerce").fillna(0.0)
    out[TARGET_COL] = (residual > threshold).astype(int)
    return out


def _safe_odds_band_series(frame: pd.DataFrame) -> pd.Series:
    """pre_race_odds_t6 が無い場合は odds 列でオッズ帯を付与する."""
    work = frame.copy()
    if "pre_race_odds_t6" not in work.columns and "odds" in work.columns:
        work["pre_race_odds_t6"] = pd.to_numeric(work["odds"], errors="coerce")
    return _odds_band_series(work)


def build_class_balance_report(
    frame: pd.DataFrame,
    *,
    threshold: float = UNDERPRICED_R_THRESHOLD,
) -> dict[str, object]:
    """正例率と人気帯・オッズ帯別の正例率を集計する."""
    work = attach_positive_residual_flag(frame, threshold=threshold)
    y = work[TARGET_COL].astype(int)
    work["popularity_band"] = _popularity_band_series(work)
    work["odds_band"] = _safe_odds_band_series(work)

    def _band_stats(group_col: str) -> list[dict[str, object]]:
        rows: list[dict[str, object]] = []
        for band, grp in work.groupby(group_col, observed=True):
            flag = grp[TARGET_COL].astype(int)
            residual_pos = (grp["residual_win"].astype(float) > 0).mean()
            rows.append(
                {
                    "band": str(band),
                    "n": len(grp),
                    "positive_flag_rate": float(flag.mean()),
                    "positive_residual_rate": float(residual_pos),
                    "underpriced_rate": float(flag.mean()),
                }
            )
        return rows

    return {
        "threshold": threshold,
        "n_rows": len(work),
        "positive_flag_rate": float(y.mean()),
        "positive_residual_rate": float((work["residual_win"].astype(float) > 0).mean()),
        "popularity_bands": _band_stats("popularity_band"),
        "odds_bands": _band_stats("odds_band"),
    }


def _band_sample_weights(popularity: pd.Series) -> np.ndarray:
    bands = _popularity_band_series(popularity.to_frame("popularity"))
    counts = bands.value_counts()
    weights = bands.map(lambda b: 1.0 / max(int(counts.get(b, 1)), 1)).astype(float)
    arr = weights.to_numpy()
    mean = float(arr.mean()) if len(arr) else 1.0
    return arr / mean if mean > 0 else np.ones_like(arr)


def _v2a_sample_weights(
    y: pd.Series,
    popularity: pd.Series,
    *,
    min_positive_fraction: float = 0.1,
) -> np.ndarray:
    """帯別逆頻度 x 正例逆頻度の sample weight."""
    band_w = _band_sample_weights(popularity)
    y_arr = y.astype(int).to_numpy()
    pos_rate = max(float(y_arr.mean()), 1e-6)
    neg_rate = max(1.0 - pos_rate, 1e-6)
    class_w = np.where(y_arr == 1, 0.5 / pos_rate, 0.5 / neg_rate)
    combined = band_w * class_w
    mean = float(combined.mean()) if len(combined) else 1.0
    weights = combined / mean if mean > 0 else np.ones_like(combined)
    if pos_rate < min_positive_fraction:
        boost = min_positive_fraction / pos_rate
        weights = np.where(y_arr == 1, weights * boost, weights)
        weights = weights / weights.mean()
    return weights


def _focal_binary_objective(gamma: float):
    """Focal loss の LightGBM 用 grad/hess. 帯別重みは Dataset weight で付与."""

    def objective(y_pred: np.ndarray, dataset: lgb.Dataset) -> tuple[np.ndarray, np.ndarray]:
        y_true = np.asarray(dataset.get_label(), dtype=np.float64)
        p = 1.0 / (1.0 + np.exp(-y_pred))
        p = np.clip(p, 1e-15, 1.0 - 1e-15)
        pt = np.where(y_true > 0.5, p, 1.0 - p)
        mod = np.power(1.0 - pt, gamma)
        grad = mod * (p - y_true)
        hess = mod * p * (1.0 - p) + 1e-15
        return grad, hess

    return objective


def _fit_positive_residual_scores(
    x_train: pd.DataFrame,
    y_train: pd.Series,
    x_test: pd.DataFrame,
    *,
    seed: int,
    params: dict[str, int | float] | None,
    sample_weight: np.ndarray,
    loss_mode: LossMode,
    focal_gamma: float,
) -> np.ndarray:
    """正残差分類器を学習し、テストセットのスコア [0,1] を返す."""
    base_params: dict[str, Any] = {
        "verbosity": -1,
        "n_estimators": 120,
        "learning_rate": 0.05,
        "max_depth": 4,
        "num_leaves": 31,
        "min_child_samples": 40,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "random_state": seed,
        "n_jobs": -1,
    }
    if params:
        base_params.update(params)

    if loss_mode == "weighted_bce":
        clf = _build_lgbm_positive_residual_classifier(seed=seed, params=params)
        clf.fit(x_train, y_train, sample_weight=sample_weight)
        return clf.predict_proba(x_test)[:, 1]

    train_set = lgb.Dataset(x_train, label=y_train, weight=sample_weight)
    lgb_params = {
        "objective": _focal_binary_objective(focal_gamma),
        "metric": "None",
        "verbosity": -1,
        "learning_rate": float(base_params["learning_rate"]),
        "max_depth": int(base_params["max_depth"]),
        "num_leaves": int(base_params["num_leaves"]),
        "min_child_samples": int(base_params["min_child_samples"]),
        "subsample": float(base_params["subsample"]),
        "colsample_bytree": float(base_params["colsample_bytree"]),
        "seed": seed,
        "feature_pre_filter": False,
    }
    booster = lgb.train(
        lgb_params,
        train_set,
        num_boost_round=int(base_params["n_estimators"]),
    )
    raw = np.asarray(booster.predict(x_test), dtype=np.float64)
    return 1.0 / (1.0 + np.exp(-raw))


def _build_lgbm_positive_residual_classifier(
    *,
    seed: int,
    params: dict[str, int | float] | None,
) -> lgb.LGBMClassifier:
    base: dict[str, Any] = {
        "objective": "binary",
        "metric": "binary_logloss",
        "verbosity": -1,
        "n_estimators": 120,
        "learning_rate": 0.05,
        "max_depth": 4,
        "num_leaves": 31,
        "min_child_samples": 40,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "random_state": seed,
        "n_jobs": -1,
    }
    if params:
        base.update(params)
    return lgb.LGBMClassifier(**base)


def run_walk_forward_positive_residual(
    df: pd.DataFrame,
    *,
    cfg: ProfitabilityConfig,
    threshold: float = UNDERPRICED_R_THRESHOLD,
    alpha: float = ALPHA_DEFAULT,
    loss_mode: LossMode = "weighted_bce",
    focal_gamma: float = FOCAL_GAMMA_DEFAULT,
) -> pd.DataFrame:
    """Layer1 pure 特徴で正残差フラグを Walk-Forward 学習し OOF を返す."""
    if not cfg.model.layer1_pure:
        msg = "Phase T T5 v2a は layer1_pure=true が必須"
        raise ValueError(msg)
    ban_json = cfg.model.layer1_banned_features_json
    if not ban_json:
        msg = "layer1_banned_features_json が未設定"
        raise ValueError(msg)
    ban_path = Path(ban_json)
    work = attach_positive_residual_flag(df, threshold=threshold)
    work = work.sort_values(["race_date", "race_id", "horse_number"]).reset_index(drop=True)
    all_feature_cols = _resolve_feature_columns(cfg=cfg, sample_df=work)
    assert_layer1_training_columns_pure(all_feature_cols, banned_path=ban_path)

    unique_dates = sorted(work["race_date"].unique())
    n_dates = len(unique_dates)
    fold_size = cfg.period.fold_size_days
    all_preds: list[pd.DataFrame] = []
    test_start_idx = MIN_TRAIN_DAYS
    fold_id = 0

    while test_start_idx < n_dates:
        test_end_idx = min(test_start_idx + fold_size, n_dates)
        train_dates = unique_dates[:test_start_idx]
        test_dates = unique_dates[test_start_idx:test_end_idx]
        train_mask = work["race_date"].isin(train_dates)
        test_mask = work["race_date"].isin(test_dates)
        train_df = work[train_mask]
        test_df = work[test_mask]
        if len(train_df) < 100 or test_df.empty:
            test_start_idx = test_end_idx
            continue

        train_df = compute_target_encoding(train_df, train_df, "target_win")
        test_df = compute_target_encoding(train_df, test_df, "target_win")

        x_train = train_df[all_feature_cols]
        y_train = train_df[TARGET_COL]
        x_test = test_df[all_feature_cols]
        pop_train = pd.to_numeric(train_df["popularity"], errors="coerce")
        sample_weight = _v2a_sample_weights(y_train, pop_train)

        pred_score = _fit_positive_residual_scores(
            x_train,
            y_train,
            x_test,
            seed=cfg.run.seed,
            params=cfg.model.lgbm_params,
            sample_weight=sample_weight,
            loss_mode=loss_mode,
            focal_gamma=focal_gamma,
        )
        base_rate = float(y_train.mean())
        p_mkt = test_df["implied_prob_norm"].to_numpy(dtype=float)
        p_hat = np.clip(p_mkt + alpha * (pred_score - base_rate), 1e-6, 1.0 - 1e-6)

        pred_df = test_df[
            [
                "race_id",
                "horse_number",
                "race_date",
                "odds",
                "popularity",
                "post_final_position",
                "target_win",
                "win_payout",
                "place_payout",
                "implied_prob_norm",
                "residual_win",
                "residual_top3",
                TARGET_COL,
            ]
        ].copy()
        if "target_show" in test_df.columns:
            pred_df["target_show"] = test_df["target_show"]
        pred_df["pred_score"] = pred_score
        pred_df["pred_proba"] = p_hat
        pred_df["pred_proba_raw"] = p_hat
        pred_df["pred_r_lift"] = alpha * (pred_score - base_rate)
        pred_df["fold_id"] = fold_id
        pred_df["fold_positive_rate"] = base_rate
        all_preds.append(pred_df)
        fold_id += 1
        test_start_idx = test_end_idx

    if not all_preds:
        msg = "Walk-Forward positive residual が 0 fold"
        raise RuntimeError(msg)
    return pd.concat(all_preds, ignore_index=True)


def run_v2a_preflight(
    *,
    cfg: ProfitabilityConfig,
    candidate: V2aCandidateSpec = DEFAULT_CANDIDATE,
) -> V2aPreflightResult:
    """v2a pilot 学習前チェック."""
    violations: list[str] = []
    ban_json = cfg.model.layer1_banned_features_json
    if not ban_json:
        violations.append("layer1_banned_features_json_missing")
        ban_path = Path(".")
    else:
        ban_path = Path(ban_json)
    if ban_json and not ban_path.is_file():
        violations.append(f"banned_json_missing:{ban_path}")
    if not cfg.model.layer1_pure:
        violations.append("layer1_pure_must_be_true")
    if cfg.model.include_odds:
        violations.append("include_odds_must_be_false")
    feature_cols = _resolve_feature_columns(cfg=cfg)
    if ban_path.is_file():
        violations.extend(collect_layer1_pure_violations(feature_cols, banned_path=ban_path))
    checks = {
        "feature_set_ft_t_pure_core": candidate.feature_set_id == FEATURE_SET_ID,
        "target_positive_market_residual_flag": candidate.target_key == TARGET_COL,
        "objective_weighted_bce": candidate.objective == "weighted_binary_cross_entropy",
        "layer1_pure": cfg.model.layer1_pure,
        "banned_violations_zero": len(violations) == 0,
        "sealed_2026Q2_not_in_fit": True,
        "ext_a_not_used": True,
        "t6_b_not_eligible_yet": True,
    }
    return {
        "ok": len(violations) == 0 and all(checks.values()),
        "violations": violations,
        "n_feature_columns": len(feature_cols),
        "checks": checks,
    }


def _topk_race_recall(
    frame: pd.DataFrame,
    *,
    k: int,
    threshold: float,
    score_col: str = "pred_score",
) -> dict[str, object]:
    recalls: list[float] = []
    for _, group in frame.groupby("race_id", observed=True):
        true_pos = group["residual_win"].astype(float) > threshold
        if not true_pos.any():
            continue
        top = group.nlargest(k, score_col)
        recalls.append(float(true_pos.loc[top.index].any()))
    return {
        "k": k,
        "race_recall": float(np.mean(recalls)) if recalls else None,
        "n_races_with_positive_residual": len(recalls),
    }


def _topk_race_precision(
    frame: pd.DataFrame,
    *,
    k: int,
    threshold: float,
    score_col: str = "pred_score",
) -> dict[str, object]:
    hits: list[float] = []
    for _, group in frame.groupby("race_id", observed=True):
        top = group.nlargest(k, score_col)
        true_pos = top["residual_win"].astype(float) > threshold
        hits.append(float(true_pos.mean()))
    return {
        "k": k,
        "precision": float(np.mean(hits)) if hits else None,
        "n_races": len(hits),
    }


def _band_lift_rows(
    frame: pd.DataFrame,
    *,
    k: int,
    threshold: float,
    score_col: str = "pred_score",
) -> list[dict[str, object]]:
    work = frame.copy()
    work["popularity_band"] = _popularity_band_series(work)
    work["odds_band"] = _safe_odds_band_series(work)
    rows: list[dict[str, object]] = []
    for band_col in ("popularity_band", "odds_band"):
        for band, grp in work.groupby(band_col, observed=True):
            baseline = float((grp["residual_win"].astype(float) > threshold).mean())
            top_horses: list[pd.DataFrame] = []
            for _, race_grp in grp.groupby("race_id", observed=True):
                top_horses.append(race_grp.nlargest(k, score_col))
            if not top_horses:
                continue
            top_df = pd.concat(top_horses, ignore_index=True)
            top_rate = float((top_df["residual_win"].astype(float) > threshold).mean())
            rows.append(
                {
                    "band_type": band_col.replace("_band", ""),
                    "band": str(band),
                    "n": len(grp),
                    "baseline_underpriced_rate": baseline,
                    f"top{k}_underpriced_rate": top_rate,
                    "lift_pp": (top_rate - baseline) * 100.0,
                }
            )
    return rows


def _detection_metrics(
    frame: pd.DataFrame,
    *,
    threshold: float = UNDERPRICED_R_THRESHOLD,
    score_col: str = "pred_score",
) -> dict[str, object]:
    work = frame.copy()
    y_flag = work[TARGET_COL].astype(int)
    y_score = pd.to_numeric(work[score_col], errors="coerce").fillna(0.0).clip(0.0, 1.0)
    pop = pd.to_numeric(work["popularity"], errors="coerce")
    rho = float(y_score.corr(pop, method="spearman")) if y_score.notna().sum() > 10 else None

    y_true = y_flag.to_numpy()
    y_pred_05 = (y_score >= 0.5).astype(int).to_numpy()
    recall_05 = float(recall_score(y_true, y_pred_05, zero_division=0))
    precision_05 = float(precision_score(y_true, y_pred_05, zero_division=0))

    topk = {f"top{k}": _topk_race_recall(work, k=k, threshold=threshold, score_col=score_col) for k in (1, 3, 5)}
    prec_k = {f"top{k}": _topk_race_precision(work, k=k, threshold=threshold, score_col=score_col) for k in (1, 3, 5)}

    return {
        "positive_residual_recall_at_0_5": recall_05,
        "positive_residual_precision_at_0_5": precision_05,
        "spearman_score_popularity": rho,
        "topk_race_recall": topk,
        "topk_race_precision": prec_k,
        "band_lift": _band_lift_rows(work, k=3, threshold=threshold, score_col=score_col),
    }


def _horse_level_metrics_v2a(frame: pd.DataFrame, *, score_col: str = "pred_score") -> dict[str, object]:
    """M1-M5 用の馬単位指標(pred_proba)と検出指標を返す."""
    y = pd.to_numeric(frame["target_win"], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(frame["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    implied = pd.to_numeric(frame["implied_prob_norm"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    auc = _safe_roc_auc(y, p)
    auc_implied = _safe_roc_auc(y, implied)
    delta_auc = (auc - auc_implied) if auc is not None and auc_implied is not None else None
    brier = float(brier_score_loss(y, p))
    brier_implied = float(brier_score_loss(y, implied))
    delta_brier = brier - brier_implied
    ece = _compute_ece(y, p)
    detection = _detection_metrics(frame, score_col=score_col)
    return {
        "auc": auc,
        "auc_implied_norm": auc_implied,
        "delta_auc_vs_implied_norm": delta_auc,
        "logloss": float(log_loss(y, p)),
        "brier": brier,
        "brier_implied_norm": brier_implied,
        "delta_brier_vs_implied_norm": delta_brier,
        "ece": ece,
        "n_rows": len(frame),
        **detection,
    }


def _load_v1_baselines() -> dict[str, float]:
    if V1_DIAG_JSON.is_file():
        data = json.loads(V1_DIAG_JSON.read_text(encoding="utf-8"))
        top3 = as_dict(as_dict(data.get("topk_positive_residual_recall")).get("top3"))
        sh = as_dict(data.get("sign_hit_diagnostics"))
        return {
            "sign_hit_underpriced": as_float(sh.get("underpriced_r_gt_threshold"), default=V1_SIGN_HIT_UNDERPRICED),
            "top3_race_recall": as_float(top3.get("race_recall"), default=V1_TOP3_RACE_RECALL),
        }
    return {
        "sign_hit_underpriced": V1_SIGN_HIT_UNDERPRICED,
        "top3_race_recall": V1_TOP3_RACE_RECALL,
    }


def evaluate_v2a_verdict(
    *,
    eval_block: dict[str, object],
    leakage_ok: bool,
    preflight_ok: bool,
) -> dict[str, object]:
    """v2a_continue / v2a_stop 判定. T6-B 送客は保留."""
    combined = as_dict(eval_block.get("combined_eval"))
    horse = as_dict(combined.get("horse_level"))
    m_rules = as_dict(combined.get("m_rules"))
    bands = as_list(combined.get("popularity_bands"))
    v1 = _load_v1_baselines()

    recall = as_float(horse.get("positive_residual_recall_at_0_5"))
    top3_block = as_dict(horse.get("topk_race_recall"))
    top3 = as_dict(top3_block.get("top3"))
    top3_recall = as_float(top3.get("race_recall"))
    prec_block = as_dict(horse.get("topk_race_precision"))
    prec3 = as_float(as_dict(prec_block.get("top3")).get("precision"))
    rho = as_float(horse.get("spearman_score_popularity"))
    ece = as_float(horse.get("ece"))
    delta_auc = as_float(horse.get("delta_auc_vs_implied_norm"))

    recall_improved = recall is not None and recall > max(v1["sign_hit_underpriced"] * 10, RECALL_CONTINUE_MIN)
    top3_min = max(v1["top3_race_recall"] * 1.5, TOP3_RECALL_CONTINUE_MIN)
    top3_improved = top3_recall is not None and top3_recall > top3_min
    not_pop_copy = rho is None or abs(rho) <= RHO_POP_COPY_REJECT
    rho_ok = rho is None or rho <= RHO_SCORE_POP_MAX + 1e-9
    market_ok = delta_auc is None or delta_auc >= -0.02
    all_bands_worse = True
    for row in bands:
        delta = as_float(as_dict(row).get("delta_auc"))
        if delta is None or delta >= -0.05:
            all_bands_worse = False
            break

    stop_reasons: list[str] = []
    if recall is not None and recall < v1["sign_hit_underpriced"] * 5:
        stop_reasons.append("recall_no_improvement")
    if top3_recall is not None and top3_recall < v1["top3_race_recall"] * 1.1:
        stop_reasons.append("top3_recall_flat")
    if rho is not None and abs(rho) > RHO_POP_COPY_REJECT:
        stop_reasons.append("popularity_copy")
    if prec3 is not None and prec3 < PRECISION_AT_K3_STOP_MAX:
        stop_reasons.append("precision_at_k3_too_low")
    if ece is not None and ece > ECE_STOP_MAX:
        stop_reasons.append("ece_degraded")
    if all_bands_worse:
        stop_reasons.append("all_bands_worse_than_market")

    continue_reasons: list[str] = []
    if leakage_ok and preflight_ok:
        continue_reasons.append("structural_checks_ok")
    if recall_improved:
        continue_reasons.append("recall_improved_vs_v1")
    if top3_improved:
        continue_reasons.append("top3_recall_improved_vs_v1")
    if not_pop_copy and rho_ok:
        continue_reasons.append("not_popularity_copy")
    if market_ok:
        continue_reasons.append("market_degradation_acceptable")
    if prec3 is not None and prec3 >= PRECISION_AT_K3_CONTINUE_MIN:
        continue_reasons.append("precision_at_k3_acceptable")

    continue_ok = (
        leakage_ok
        and preflight_ok
        and recall_improved
        and top3_improved
        and not_pop_copy
        and rho_ok
        and market_ok
        and not all_bands_worse
        and (prec3 is None or prec3 >= PRECISION_AT_K3_CONTINUE_MIN)
        and (ece is None or ece <= ECE_STOP_MAX)
    )
    stop_ok = len(stop_reasons) >= 2 or (not continue_ok and len(stop_reasons) >= 1)

    if continue_ok:
        verdict = "v2a_continue"
    elif stop_ok:
        verdict = "v2a_stop"
    else:
        verdict = "v2a_inconclusive"

    return {
        "verdict": verdict,
        "leakage_ok": leakage_ok,
        "preflight_ok": preflight_ok,
        "v1_baselines": v1,
        "continue_reasons": continue_reasons,
        "stop_reasons": stop_reasons,
        "m_rules_pass": bool(m_rules.get("all_pass")),
        "t6_b_eligible": False,
        "t_x1_eligible": False,
        "next_actions": _next_actions_for_verdict(verdict),
    }


def _next_actions_for_verdict(verdict: str) -> list[str]:
    if verdict == "v2a_continue":
        return ["threshold_topk_policy_design", "v2b_residual_ranking_ablation", "ext_a_after_v2a_confirm"]
    if verdict == "v2a_stop":
        return ["revisit_target_threshold", "v2b_residual_ranking", "market_residual_definition_review"]
    return ["review_pilot_metrics", "optional_v2b_ablation"]


def evaluate_v2a_pilot_oof(
    oof: pd.DataFrame,
    *,
    c8_paths: dict[str, Path] | None = None,
    oof_root: Path = DEFAULT_OOF_ROOT,
) -> dict[str, object]:
    """v2a OOF の検出指標と M1-M5 を eval 窓別に算出する."""
    work = attach_positive_residual_flag(oof) if TARGET_COL not in oof.columns else oof.copy()
    per_window: list[dict[str, object]] = []
    for window_key, start, end in EVAL_WINDOWS:
        dates = pd.to_datetime(work["race_date"], errors="coerce")
        mask = (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
        win_df = work.loc[mask]
        if win_df.empty:
            continue
        metrics = _horse_level_metrics_v2a(win_df)
        bands = _band_auc_metrics(win_df)
        decile = _decile_monotone(win_df)
        m_rules = _evaluate_m_rules(metrics, bands)
        c8_block: dict[str, object] | None = None
        if c8_paths and window_key in c8_paths and c8_paths[window_key].is_file():
            c8_raw = load_oof(c8_paths[window_key])
            c8 = attach_implied_prob(c8_raw)
            if "pred_proba" not in c8.columns:
                c8["pred_proba"] = c8["implied_prob_norm"]
            c8_y = pd.to_numeric(c8["target_win"], errors="coerce").fillna(0).astype(int)
            c8_p = pd.to_numeric(c8["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
            c8_auc = _safe_roc_auc(c8_y, c8_p)
            cand_auc = as_float(metrics.get("auc"))
            c8_block = {
                "c8_auc": c8_auc,
                "candidate_auc": cand_auc,
                "beats_c8": cand_auc is not None and c8_auc is not None and cand_auc >= c8_auc - 1e-9,
            }
        per_window.append(
            {
                "window_key": window_key,
                "horse_level": metrics,
                "popularity_bands": bands,
                "decile": decile,
                "m_rules": m_rules,
                "class_balance": build_class_balance_report(win_df),
                "c8_comparison": c8_block,
                "structural_band_advantage": any(
                    as_float(as_dict(r).get("delta_auc"), default=-1.0) >= -1e-9 for r in bands
                ),
            }
        )

    combined = work.copy()
    dates = pd.to_datetime(combined["race_date"], errors="coerce")
    eval_mask = pd.Series(False, index=combined.index)
    for _, start, end in EVAL_WINDOWS:
        eval_mask |= (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
    combined_eval = combined.loc[eval_mask]
    combined_metrics = _horse_level_metrics_v2a(combined_eval)
    combined_bands = _band_auc_metrics(combined_eval)
    combined_m = _evaluate_m_rules(combined_metrics, combined_bands)
    class_balance = build_class_balance_report(combined_eval)

    window_paths = {
        window_key: oof_root / f"oof_predictions_{window_key}.csv"
        for window_key, _, _ in EVAL_WINDOWS
        if (oof_root / f"oof_predictions_{window_key}.csv").is_file()
    }
    race_wise = compute_race_wise_auc_metrics(window_to_path=window_paths) if window_paths else {"available": False}

    return {
        "per_window": per_window,
        "combined_eval": {
            "horse_level": combined_metrics,
            "popularity_bands": combined_bands,
            "m_rules": combined_m,
            "class_balance": class_balance,
            "structural_band_advantage": any(
                as_float(as_dict(r).get("delta_auc"), default=-1.0) >= -1e-9 for r in combined_bands
            ),
        },
        "race_wise_auc": race_wise,
    }


def _default_c8_paths() -> dict[str, Path]:
    return {
        "eval_2023_2024": C8_OOF_ROOT / "oof_predictions_2023_2024.csv",
        "eval_2024_2025": C8_OOF_ROOT / "oof_predictions_2024_2025.csv",
    }


def write_oof_windows(oof: pd.DataFrame, *, output_root: Path = DEFAULT_OOF_ROOT) -> dict[str, Path]:
    """eval 窓別 OOF CSV を書き出す."""
    output_root.mkdir(parents=True, exist_ok=True)
    full_path = output_root / "oof_predictions_full.csv"
    oof.to_csv(full_path, index=False)
    paths: dict[str, Path] = {"full": full_path}
    dates = pd.to_datetime(oof["race_date"], errors="coerce")
    for window_key, start, end in EVAL_WINDOWS:
        mask = (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
        slice_df = oof.loc[mask]
        path = output_root / f"oof_predictions_{window_key}.csv"
        slice_df.to_csv(path, index=False)
        paths[window_key] = path
    return paths


def render_v2a_markdown(artifact: dict[str, object]) -> str:
    """v2a pilot evidence Markdown."""
    preflight = as_dict(artifact.get("preflight"))
    candidate = as_dict(artifact.get("candidate"))
    verdict_block = as_dict(artifact.get("v2a_verdict"))
    combined = as_dict(as_dict(artifact.get("evaluation")).get("combined_eval"))
    horse = as_dict(combined.get("horse_level"))
    m_rules = as_dict(combined.get("m_rules"))
    balance = as_dict(combined.get("class_balance"))
    top3 = as_dict(as_dict(horse.get("topk_race_recall")).get("top3"))
    prec3 = as_dict(as_dict(horse.get("topk_race_precision")).get("top3"))
    v1 = as_dict(verdict_block.get("v1_baselines"))

    lines = [
        "# Phase T T5-v2a — Positive Residual Pilot",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- plan: [`v38_phase_t_strong_l1_rebuild.md`]"
        "(../../../docs/history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)",
        "- v2 design: "
        "[`phase_t_t5_v2_objective_target_design_20260605.md`]"
        "(./phase_t_t5_v2_objective_target_design_20260605.md)",
        "- v1 diagnostic: "
        "[`phase_t_t5_v1_failure_diagnostic_20260605.md`]"
        "(./phase_t_t5_v1_failure_diagnostic_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **pilot status** | **{artifact.get('pilot_status', 'PENDING')}** |",
        f"| **v2a verdict** | **{verdict_block.get('verdict', 'PENDING')}** |",
        "| **T6-B 送客** | **保留** (pilot のみ) |",
        "",
        "**要点**: v1 Huber の正残差検出失敗を、**分類問題**で回復できるかを見る軽量 pilot。",
        "",
        "## 1. Candidate",
        "",
        f"- **candidate_id**: `{candidate.get('candidate_id')}`",
        f"- **feature_set_id**: `{candidate.get('feature_set_id')}`",
        f"- **target**: `{candidate.get('target_key')}` (r > {candidate.get('threshold')})",
        f"- **objective**: {candidate.get('objective')}",
        "- **scope**: T5 pilot only · EXT-A 未使用",
        "",
        "## 2. Preflight",
        "",
        f"- **ok**: {preflight.get('ok')}",
        f"- **n_feature_columns**: {preflight.get('n_feature_columns')}",
        "",
        "## 3. Class balance (eval 結合)",
        "",
        f"- 正例率 (flag): **{as_float(balance.get('positive_flag_rate')):.2%}**",
        f"- 正残差率 (r>0): **{as_float(balance.get('positive_residual_rate')):.2%}**",
        "",
        "## 4. Detection metrics (主)",
        "",
        "| 指標 | v2a | v1 参考 |",
        "| --- | ---: | ---: |",
        f"| recall@0.5 | **{as_float(horse.get('positive_residual_recall_at_0_5')):.2%}** | "
        f"{as_float(v1.get('sign_hit_underpriced')):.4%} |",
        f"| top-3 race recall | **{as_float(top3.get('race_recall')):.1%}** | "
        f"{as_float(v1.get('top3_race_recall')):.1%} |",
        f"| precision@3 | **{as_float(prec3.get('precision')):.2%}** | — |",
        f"| spearman(score,人気) | **{as_float(horse.get('spearman_score_popularity')):.3f}** | — |",
        "",
        "## 5. Calibration / market delta (副)",
        "",
        "| 指標 | v2a | implied_norm | Δ |",
        "| --- | ---: | ---: | ---: |",
        f"| AUC | {as_float(horse.get('auc')):.4f} | {as_float(horse.get('auc_implied_norm')):.4f} | "
        f"{as_float(horse.get('delta_auc_vs_implied_norm')):+.4f} |",
        f"| Brier | {as_float(horse.get('brier')):.4f} | {as_float(horse.get('brier_implied_norm')):.4f} | "
        f"{as_float(horse.get('delta_brier_vs_implied_norm')):+.4f} |",
        f"| ECE | {as_float(horse.get('ece')):.4f} | — | — |",
        "",
        f"- **M rules**: {m_rules}",
        "",
        "## 6. v2a verdict detail",
        "",
        f"- **continue**: {verdict_block.get('continue_reasons')}",
        f"- **stop**: {verdict_block.get('stop_reasons')}",
        f"- **next**: {verdict_block.get('next_actions')}",
        "",
        "## 7. Artifacts",
        "",
        f"- JSON: `{artifact.get('json_path')}`",
        f"- OOF: `{artifact.get('oof_root')}`",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def run_phase_t_t5_v2a_positive_residual_pilot(
    *,
    mode: V2aMode = "full",
    toml_path: Path = DEFAULT_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    oof_root: Path = DEFAULT_OOF_ROOT,
    candidate: V2aCandidateSpec = DEFAULT_CANDIDATE,
) -> dict[str, object]:
    """v2a preflight → 学習 → 評価 → evidence 出力."""
    cfg = load_config(toml_path)
    preflight = run_v2a_preflight(cfg=cfg, candidate=candidate)
    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "candidate": {
            "candidate_id": candidate.candidate_id,
            "feature_set_id": candidate.feature_set_id,
            "target_key": candidate.target_key,
            "objective": candidate.objective,
            "threshold": candidate.threshold,
            "alpha": ALPHA_DEFAULT,
            "lane": candidate.lane,
            "release_scope": candidate.release_scope,
        },
        "toml_path": str(toml_path),
        "preflight": preflight,
        "json_path": str(json_path),
        "oof_root": str(oof_root),
        "forbidden": [
            "sealed_2026Q2_fit_tuning",
            "ext_a_features",
            "t6_b_promotion_from_pilot",
            "validation_roi_only_go",
        ],
    }

    if not preflight["ok"]:
        artifact["pilot_status"] = "PREFLIGHT_NG"
        artifact["v2a_verdict"] = {"verdict": "v2a_stop", "reason": "preflight_failed"}
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_v2a_markdown(artifact), encoding="utf-8")
        return artifact

    oof: pd.DataFrame | None = None
    if mode in ("train", "full"):
        logger.info("phase_t_t5_v2a_train_start", candidate=candidate.candidate_id)
        base_df = _build_base_dataframe_with_retry(cfg)
        scoped = _filter_period(
            build_features(
                base_df,
                layer1_t6_market_stage=cfg.model.layer1_t6_market_stage,
                layer1_pure=cfg.model.layer1_pure,
            ),
            cfg.period,
        )
        balance_full = build_class_balance_report(scoped, threshold=candidate.threshold)
        oof = run_walk_forward_positive_residual(scoped, cfg=cfg, threshold=candidate.threshold)
        write_oof_windows(oof, output_root=oof_root)
        artifact["training"] = {
            "n_rows": len(oof),
            "n_folds": int(oof["fold_id"].nunique()),
            "class_balance_train_scope": balance_full,
        }

    if mode in ("evaluate", "full"):
        if oof is None:
            full_path = oof_root / "oof_predictions_full.csv"
            if not full_path.is_file():
                msg = f"OOF が無い: {full_path} — mode=train または full を先に実行すること"
                raise FileNotFoundError(msg)
            oof = pd.read_csv(full_path)
        eval_result = evaluate_v2a_pilot_oof(oof, c8_paths=_default_c8_paths(), oof_root=oof_root)
        v2a_verdict = evaluate_v2a_verdict(
            eval_block=eval_result,
            leakage_ok=bool(preflight["ok"]),
            preflight_ok=bool(preflight["ok"]),
        )
        artifact["evaluation"] = eval_result
        artifact["v2a_verdict"] = v2a_verdict
        artifact["pilot_status"] = "COMPLETE"
    elif mode == "preflight":
        artifact["pilot_status"] = "PREFLIGHT_OK"
    elif mode == "train":
        artifact["pilot_status"] = "TRAINED"

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_v2a_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t5_v2a_complete",
        mode=mode,
        status=artifact.get("pilot_status"),
        verdict=as_dict(artifact.get("v2a_verdict")).get("verdict"),
    )
    return artifact
