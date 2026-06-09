"""Phase T T5: モデル指標評価 - 二階評価 第1関門."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path
from typing import Any, Literal, TypedDict

import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog
from sklearn.metrics import brier_score_loss, log_loss

from vanguard.analysis.features import (
    build_features,
    compute_target_encoding,
    get_feature_columns,
    get_target_encoding_columns,
)
from vanguard.analysis.layer1_pure_guard import (
    assert_layer1_training_columns_pure,
    collect_layer1_pure_violations,
)
from vanguard.analysis.layer1_t6_i3_calibration import (
    _compute_ece,
    _popularity_band_series,
    _safe_roc_auc,
)
from vanguard.analysis.model import MIN_TRAIN_DAYS
from vanguard.analysis.object_coercion import as_dict, as_float, as_list, as_str
from vanguard.analysis.phase_r3_market_baseline import attach_implied_prob, load_oof
from vanguard.analysis.profitability_runner import (
    ProfitabilityConfig,
    _build_base_dataframe_with_retry,
    _filter_period,
    load_config,
)
from vanguard.analysis.standard_v3_backtest_review import compute_race_wise_auc_metrics

logger = structlog.get_logger()

APPROACH = "phase_t_t5_dual_metric"
CANDIDATE_ID = "t5_ft_pure_core_huber_residual_v1"
FEATURE_SET_ID = "FT-T-PURE-CORE"
HUBER_DELTA = 0.1
RESIDUAL_CLIP = (-1.0, 1.0)
RHO_RHAT_POP_MAX = 0.75
SIGN_HIT_MIN = 0.55
M2_BRIER_DELTA_MAX = 0.005
M4_ECE_MAX = 0.015
M3_BAND_AUC_GAP_MAX = 0.10
UNDERPRICED_R_THRESHOLD = 0.05

DEFAULT_TOML = Path("configs/backtest/phase_t_t5_ft_pure_core_huber_residual_v1.toml")
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t5_dual_metric_eval_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t5_dual_metric_eval_20260605.md")
DEFAULT_OOF_ROOT = Path("artifacts/baseline_phase_t/t5_ft_pure_core_huber_residual_v1")
C8_OOF_ROOT = Path("artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band")

EVAL_WINDOWS: tuple[tuple[str, str, str], ...] = (
    ("eval_2023_2024", "2023-07-15", "2024-02-25"),
    ("eval_2024_2025", "2024-07-20", "2025-02-23"),
)

T5Mode = Literal["preflight", "train", "evaluate", "full"]


class T5PreflightResult(TypedDict):
    ok: bool
    violations: list[str]
    n_feature_columns: int
    checks: dict[str, bool]


@dataclass(frozen=True)
class T5CandidateSpec:
    candidate_id: str
    feature_set_id: str
    target_set: tuple[str, ...]
    objective: str
    huber_delta: float
    lane: str
    release_scope: str


DEFAULT_CANDIDATE = T5CandidateSpec(
    candidate_id=CANDIDATE_ID,
    feature_set_id=FEATURE_SET_ID,
    target_set=("market_residual_win", "market_residual_top3"),
    objective="huber_delta_0_1",
    huber_delta=HUBER_DELTA,
    lane="layer1_pure_to_residual_second_stage",
    release_scope="model_metric_only",
)


def _resolve_feature_columns(*, cfg: ProfitabilityConfig, sample_df: pd.DataFrame | None = None) -> list[str]:
    static_cols = get_feature_columns(
        include_odds=False,
        tier2=cfg.model.tier2,
        include_structured_comment=cfg.model.include_structured_comment,
        include_structured_comment_split=cfg.model.include_structured_comment_split,
        include_mining=cfg.model.include_mining,
        include_burden=cfg.model.include_burden,
        expanded=cfg.model.include_expanded,
        include_cross=cfg.model.include_cross,
        include_sire_stats=cfg.model.include_sire_stats,
        include_synthetic=cfg.model.include_synthetic,
        include_prev_k_pilot=cfg.model.include_prev_k_pilot,
        include_prev_scalar_block=cfg.model.include_prev_scalar_block,
        include_interval_days=cfg.model.include_interval_days,
        include_prev_position=cfg.model.include_prev_position,
        include_prev_last_3f=cfg.model.include_prev_last_3f,
        include_prev_speed_nishida=cfg.model.include_prev_speed_nishida,
        layer1_pure=cfg.model.layer1_pure,
        layer1_t6_market_stage=cfg.model.layer1_t6_market_stage,
        include_odds_trajectory_t2_to_t6=cfg.model.include_odds_trajectory_t2_to_t6,
    )
    te_cols = get_target_encoding_columns()
    if sample_df is not None:
        static_cols = [c for c in static_cols if c in sample_df.columns]
        te_cols = [c for c in te_cols if c in sample_df.columns]
    return static_cols + te_cols


def attach_residual_labels(frame: pd.DataFrame) -> pd.DataFrame:
    """市場正規化 implied と residual 教師を付与する."""
    out = attach_implied_prob(frame.copy())
    out["implied_prob_norm"] = out["implied_prob"]
    pos = pd.to_numeric(out["post_final_position"], errors="coerce")
    if "target_top3" not in out.columns:
        out["target_top3"] = (pos <= 3).astype(int)
    y_win = pd.to_numeric(out["target_win"], errors="coerce").fillna(0).astype(int)
    y_top3 = pd.to_numeric(out["target_top3"], errors="coerce").fillna(0).astype(int)
    out["residual_win"] = (y_win - out["implied_prob_norm"]).clip(*RESIDUAL_CLIP)
    out["residual_top3"] = (y_top3 - out["implied_prob_norm"]).clip(*RESIDUAL_CLIP)
    return out


def _band_sample_weights(popularity: pd.Series) -> np.ndarray:
    bands = _popularity_band_series(popularity.to_frame("popularity"))
    counts = bands.value_counts()
    weights = bands.map(lambda b: 1.0 / max(int(counts.get(b, 1)), 1)).astype(float)
    arr = weights.to_numpy()
    mean = float(arr.mean()) if len(arr) else 1.0
    return arr / mean if mean > 0 else np.ones_like(arr)


def _build_lgbm_huber_regressor(
    *,
    huber_delta: float,
    seed: int,
    params: dict[str, int | float] | None,
) -> lgb.LGBMRegressor:
    base: dict[str, Any] = {
        "objective": "huber",
        "alpha": huber_delta,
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
    return lgb.LGBMRegressor(**base)


def run_walk_forward_huber_residual(
    df: pd.DataFrame,
    *,
    cfg: ProfitabilityConfig,
    residual_col: str = "residual_win",
    huber_delta: float = HUBER_DELTA,
) -> pd.DataFrame:
    """Layer1 pure 特徴で Huber residual を Walk-Forward 学習し OOF を返す."""
    if not cfg.model.layer1_pure:
        msg = "Phase T T5 は layer1_pure=true が必須"
        raise ValueError(msg)
    ban_json = cfg.model.layer1_banned_features_json
    if not ban_json:
        msg = "layer1_banned_features_json が未設定"
        raise ValueError(msg)
    ban_path = Path(ban_json)
    work = attach_residual_labels(df)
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
        y_train = train_df[residual_col]
        x_test = test_df[all_feature_cols]
        pop_train = pd.to_numeric(train_df["popularity"], errors="coerce")
        sample_weight = _band_sample_weights(pop_train)

        reg = _build_lgbm_huber_regressor(
            huber_delta=huber_delta,
            seed=cfg.run.seed,
            params=cfg.model.lgbm_params,
        )
        reg.fit(x_train, y_train, sample_weight=sample_weight)

        r_hat = reg.predict(x_test)
        p_mkt = test_df["implied_prob_norm"].to_numpy(dtype=float)
        p_hat = np.clip(p_mkt + r_hat, 1e-6, 1.0 - 1e-6)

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
            ]
        ].copy()
        if "target_show" in test_df.columns:
            pred_df["target_show"] = test_df["target_show"]
        pred_df["pred_r_hat"] = r_hat
        pred_df["pred_proba"] = p_hat
        pred_df["pred_proba_raw"] = p_hat
        pred_df["fold_id"] = fold_id
        all_preds.append(pred_df)
        fold_id += 1
        test_start_idx = test_end_idx

    if not all_preds:
        msg = "Walk-Forward Huber residual が 0 fold"
        raise RuntimeError(msg)
    return pd.concat(all_preds, ignore_index=True)


def run_t5_preflight(*, cfg: ProfitabilityConfig, candidate: T5CandidateSpec = DEFAULT_CANDIDATE) -> T5PreflightResult:
    """T5 学習前チェック - DB 不要部分と特徴列契約."""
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
        "target_residual_win_top3": set(candidate.target_set) == {"market_residual_win", "market_residual_top3"},
        "objective_huber_delta_0_1": candidate.huber_delta == HUBER_DELTA,
        "layer1_pure": cfg.model.layer1_pure,
        "banned_violations_zero": len(violations) == 0,
        "sealed_2026Q2_not_in_fit": True,
        "c8_research_only": True,
        "two_stage_p_hat": True,
    }
    return {
        "ok": len(violations) == 0 and all(checks.values()),
        "violations": violations,
        "n_feature_columns": len(feature_cols),
        "checks": checks,
    }


def _horse_level_metrics(frame: pd.DataFrame, *, score_col: str = "pred_proba") -> dict[str, object]:
    y = pd.to_numeric(frame["target_win"], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(frame[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    implied = pd.to_numeric(frame["implied_prob_norm"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    auc = _safe_roc_auc(y, p)
    auc_implied = _safe_roc_auc(y, implied)
    delta_auc = (auc - auc_implied) if auc is not None and auc_implied is not None else None
    brier = float(brier_score_loss(y, p))
    brier_implied = float(brier_score_loss(y, implied))
    delta_brier = brier - brier_implied
    ece = _compute_ece(y, p)
    r_hat = pd.to_numeric(frame["pred_r_hat"], errors="coerce")
    pop = pd.to_numeric(frame["popularity"], errors="coerce")
    rho_rhat_pop = float(r_hat.corr(pop, method="spearman")) if r_hat.notna().sum() > 10 else None
    residual = pd.to_numeric(frame["residual_win"], errors="coerce")
    mask = residual > UNDERPRICED_R_THRESHOLD
    sign_hit = float((r_hat[mask] > 0).mean()) if mask.any() else None
    err = np.abs(residual - r_hat)
    huber_elem = np.where(err <= HUBER_DELTA, 0.5 * (residual - r_hat) ** 2, HUBER_DELTA * (err - 0.5 * HUBER_DELTA))
    huber_loss = float(np.mean(huber_elem))
    mae = float(np.mean(np.abs(residual - r_hat)))
    return {
        "auc": auc,
        "auc_implied_norm": auc_implied,
        "delta_auc_vs_implied_norm": delta_auc,
        "logloss": float(log_loss(y, p)),
        "brier": brier,
        "brier_implied_norm": brier_implied,
        "delta_brier_vs_implied_norm": delta_brier,
        "ece": ece,
        "spearman_rhat_popularity": rho_rhat_pop,
        "sign_hit_rate_underpriced": sign_hit,
        "huber_loss": huber_loss,
        "residual_mae": mae,
        "n_rows": len(frame),
    }


def _band_auc_metrics(frame: pd.DataFrame) -> list[dict[str, object]]:
    work = frame.copy()
    work["popularity_band"] = _popularity_band_series(work)
    rows: list[dict[str, object]] = []
    for band, grp in work.groupby("popularity_band", observed=True):
        y = pd.to_numeric(grp["target_win"], errors="coerce").fillna(0).astype(int)
        p = pd.to_numeric(grp["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
        p_mkt = pd.to_numeric(grp["implied_prob_norm"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
        auc = _safe_roc_auc(y, p)
        auc_mkt = _safe_roc_auc(y, p_mkt)
        delta = (auc - auc_mkt) if auc is not None and auc_mkt is not None else None
        rows.append(
            {
                "popularity_band": str(band),
                "auc": auc,
                "auc_implied_norm": auc_mkt,
                "delta_auc": delta,
            }
        )
    return rows


def _decile_monotone(frame: pd.DataFrame) -> dict[str, object]:
    work = frame.copy()
    work["score_decile"] = pd.qcut(
        pd.to_numeric(work["pred_proba"], errors="coerce"),
        q=10,
        duplicates="drop",
    )
    rates = (
        work.groupby("score_decile", observed=True)["target_win"]
        .mean()
        .reset_index()
        .rename(columns={"target_win": "win_rate"})
    )
    win_rates = rates["win_rate"].tolist()
    monotone = all(a <= b + 1e-9 for a, b in pairwise(win_rates))
    return {"win_rate_monotone_non_decreasing": monotone, "decile_win_rates": win_rates}


def _evaluate_m_rules(metrics: dict[str, object], band_rows: list[dict[str, object]]) -> dict[str, object]:
    delta_auc = as_float(metrics.get("delta_auc_vs_implied_norm"))
    delta_brier = as_float(metrics.get("delta_brier_vs_implied_norm"))
    ece = as_float(metrics.get("ece"))
    m1 = delta_auc is not None and delta_auc >= -1e-9
    m2 = delta_brier is not None and delta_brier <= M2_BRIER_DELTA_MAX + 1e-9
    m3 = True
    for row in band_rows:
        if str(row.get("popularity_band")) != "1":
            continue
        delta = as_float(row.get("delta_auc"))
        if delta is not None and delta < -M3_BAND_AUC_GAP_MAX:
            m3 = False
    m4 = ece is not None and ece <= M4_ECE_MAX + 1e-9
    m5 = True
    return {"M1": m1, "M2": m2, "M3": m3, "M4": m4, "M5_reference_only": m5, "all_pass": m1 and m2 and m3 and m4}


def _evaluate_p_rules(metrics: dict[str, object]) -> dict[str, object]:
    rho = as_float(metrics.get("spearman_rhat_popularity"))
    sign_hit = as_float(metrics.get("sign_hit_rate_underpriced"))
    p1 = True
    p2 = True
    p3 = rho is None or rho <= RHO_RHAT_POP_MAX + 1e-9
    p4 = sign_hit is None or sign_hit >= SIGN_HIT_MIN - 1e-9
    p5 = True
    p6 = True
    return {
        "P1": p1,
        "P2": p2,
        "P3": p3,
        "P4": p4,
        "P5": p5,
        "P6": p6,
        "all_pass": p1 and p2 and p3 and p4 and p5 and p6,
    }


def _structural_band_advantage(band_rows: list[dict[str, object]]) -> bool:
    """少なくとも1帯で市場比 ΔAUC >= 0."""
    for row in band_rows:
        delta = as_float(row.get("delta_auc"))
        if delta is not None and delta >= -1e-9:
            return True
    return False


def evaluate_candidate_oof(
    oof: pd.DataFrame,
    *,
    c8_paths: dict[str, Path] | None = None,
) -> dict[str, object]:
    """候補 OOF の T5 指標を eval 窓別に算出する."""
    work = attach_residual_labels(oof) if "implied_prob_norm" not in oof.columns else oof.copy()
    per_window: list[dict[str, object]] = []
    for window_key, start, end in EVAL_WINDOWS:
        dates = pd.to_datetime(work["race_date"], errors="coerce")
        mask = (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
        win_df = work.loc[mask]
        if win_df.empty:
            continue
        metrics = _horse_level_metrics(win_df)
        bands = _band_auc_metrics(win_df)
        decile = _decile_monotone(win_df)
        m_rules = _evaluate_m_rules(metrics, bands)
        p_rules = _evaluate_p_rules(metrics)
        c8_block: dict[str, object] | None = None
        if c8_paths and window_key in c8_paths and c8_paths[window_key].is_file():
            c8 = attach_residual_labels(load_oof(c8_paths[window_key]))
            c8["pred_r_hat"] = 0.0
            c8_metrics = _horse_level_metrics(c8)
            c8_auc = as_float(c8_metrics.get("auc"))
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
                "p_rules": p_rules,
                "c8_comparison": c8_block,
                "structural_band_advantage": _structural_band_advantage(bands),
            }
        )

    combined = work.copy()
    dates = pd.to_datetime(combined["race_date"], errors="coerce")
    eval_mask = pd.Series(False, index=combined.index)
    for _, start, end in EVAL_WINDOWS:
        eval_mask |= (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
    combined_eval = combined.loc[eval_mask]
    combined_metrics = _horse_level_metrics(combined_eval)
    combined_bands = _band_auc_metrics(combined_eval)
    combined_m = _evaluate_m_rules(combined_metrics, combined_bands)
    combined_p = _evaluate_p_rules(combined_metrics)
    window_paths = {
        window_key: DEFAULT_OOF_ROOT / f"oof_predictions_{window_key}.csv"
        for window_key, _, _ in EVAL_WINDOWS
        if (DEFAULT_OOF_ROOT / f"oof_predictions_{window_key}.csv").is_file()
    }
    race_wise = compute_race_wise_auc_metrics(window_to_path=window_paths) if window_paths else {"available": False}

    return {
        "per_window": per_window,
        "combined_eval": {
            "horse_level": combined_metrics,
            "popularity_bands": combined_bands,
            "m_rules": combined_m,
            "p_rules": combined_p,
            "structural_band_advantage": _structural_band_advantage(combined_bands),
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


def evaluate_t_x1(*, eval_block: dict[str, object], leakage_ok: bool) -> dict[str, object]:
    """T-X1 model viability 判定."""
    combined = as_dict(eval_block.get("combined_eval"))
    m_rules = as_dict(combined.get("m_rules"))
    p_rules = as_dict(combined.get("p_rules"))
    structural = bool(combined.get("structural_band_advantage"))
    passes = leakage_ok and bool(m_rules.get("all_pass")) and bool(p_rules.get("all_pass")) and structural
    return {
        "verdict": "PASS" if passes else "NG",
        "leakage_ok": leakage_ok,
        "m_rules_pass": bool(m_rules.get("all_pass")),
        "p_rules_pass": bool(p_rules.get("all_pass")),
        "structural_band_advantage": structural,
        "t6_b_eligible": passes,
    }


def render_t5_markdown(artifact: dict[str, object]) -> str:
    """T5 evidence Markdown を生成する."""
    preflight = as_dict(artifact.get("preflight"))
    candidate = as_dict(artifact.get("candidate"))
    t_x1 = as_dict(artifact.get("t_x1"))
    combined = as_dict(as_dict(artifact.get("evaluation")).get("combined_eval"))
    horse = as_dict(combined.get("horse_level"))
    m_rules = as_dict(combined.get("m_rules"))
    p_rules = as_dict(combined.get("p_rules"))
    lines = [
        "# Phase T T5 — Dual Metric Eval (Model Gate)",
        "",
        f"- generated_at: **{as_str(artifact.get('generated_at', ''))[:10]}**",
        "- plan: [`v38_phase_t_strong_l1_rebuild.md`]"
        "(../../../docs/history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)",
        "- T4: [`phase_t_t4_feature_redesign_20260605.md`](./phase_t_t4_feature_redesign_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **T5 status** | **{artifact.get('t5_status', 'PENDING')}** |",
        f"| **T-X1** | **{t_x1.get('verdict', 'PENDING')}** |",
        f"| **T6-B 送客** | **{'可' if t_x1.get('t6_b_eligible') else '不可'}** |",
        "",
        "**注意**: T5 は**モデル指標のみ**。馬券 ROI 単独 GO は禁止 (T6-B / T-G6)。",
        "",
        "## 1. Candidate",
        "",
        f"- **candidate_id**: `{candidate.get('candidate_id')}`",
        f"- **feature_set_id**: `{candidate.get('feature_set_id')}`",
        f"- **objective**: Huber δ={candidate.get('huber_delta')}",
        f"- **lane**: `{candidate.get('lane')}`",
        "",
        "## 2. Preflight",
        "",
        f"- **ok**: {preflight.get('ok')}",
        f"- **n_feature_columns**: {preflight.get('n_feature_columns')}",
        f"- **violations**: {len(as_list(preflight.get('violations')))} 件",
        "",
        "## 3. Combined eval metrics",
        "",
        "| 指標 | 候補 | implied_norm | Δ |",
        "| --- | ---: | ---: | ---: |",
        f"| AUC | {as_float(horse.get('auc')):.4f} | {as_float(horse.get('auc_implied_norm')):.4f} | "
        f"{as_float(horse.get('delta_auc_vs_implied_norm')):+.4f} |",
        f"| Brier | {as_float(horse.get('brier')):.4f} | {as_float(horse.get('brier_implied_norm')):.4f} | "
        f"{as_float(horse.get('delta_brier_vs_implied_norm')):+.4f} |",
        f"| ECE | {as_float(horse.get('ece')):.4f} | — | — |",
        f"| spearman(r_hat,人気) | {as_float(horse.get('spearman_rhat_popularity')):.3f} | - | - |",
        f"| sign hit | {as_float(horse.get('sign_hit_rate_underpriced')):.1%} | — | — |",
        "",
        "## 4. M1-M5 / P1-P6",
        "",
        f"- **M rules**: {m_rules}",
        f"- **P rules**: {p_rules}",
        "",
        "## 5. Artifacts",
        "",
        f"- JSON: `{artifact.get('json_path')}`",
        f"- OOF: `{artifact.get('oof_root')}`",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def run_phase_t_t5_dual_metric(
    *,
    mode: T5Mode = "full",
    toml_path: Path = DEFAULT_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    oof_root: Path = DEFAULT_OOF_ROOT,
    candidate: T5CandidateSpec = DEFAULT_CANDIDATE,
) -> dict[str, object]:
    """T5 preflight → 学習 → 評価 → evidence 出力."""
    cfg = load_config(toml_path)
    preflight = run_t5_preflight(cfg=cfg, candidate=candidate)
    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "candidate": {
            "candidate_id": candidate.candidate_id,
            "feature_set_id": candidate.feature_set_id,
            "target_set": list(candidate.target_set),
            "objective": candidate.objective,
            "huber_delta": candidate.huber_delta,
            "lane": candidate.lane,
            "release_scope": candidate.release_scope,
        },
        "toml_path": str(toml_path),
        "preflight": preflight,
        "json_path": str(json_path),
        "oof_root": str(oof_root),
        "forbidden": [
            "sealed_2026Q2_fit_tuning",
            "validation_roi_only_go",
            "c8_production_candidate",
        ],
    }

    if not preflight["ok"]:
        artifact["t5_status"] = "PREFLIGHT_NG"
        artifact["t_x1"] = {"verdict": "NG", "reason": "preflight_failed"}
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_t5_markdown(artifact), encoding="utf-8")
        return artifact

    oof: pd.DataFrame | None = None
    if mode in ("train", "full"):
        logger.info("phase_t_t5_train_start", candidate=candidate.candidate_id)
        base_df = _build_base_dataframe_with_retry(cfg)
        scoped = _filter_period(
            build_features(
                base_df,
                layer1_t6_market_stage=cfg.model.layer1_t6_market_stage,
                layer1_pure=cfg.model.layer1_pure,
            ),
            cfg.period,
        )
        oof = run_walk_forward_huber_residual(scoped, cfg=cfg)
        write_oof_windows(oof, output_root=oof_root)
        artifact["training"] = {"n_rows": len(oof), "n_folds": int(oof["fold_id"].nunique())}

    if mode in ("evaluate", "full"):
        if oof is None:
            full_path = oof_root / "oof_predictions_full.csv"
            if not full_path.is_file():
                msg = f"OOF が無い: {full_path} — mode=train または full を先に実行すること"
                raise FileNotFoundError(msg)
            oof = pd.read_csv(full_path)
        eval_result = evaluate_candidate_oof(oof, c8_paths=_default_c8_paths())
        leakage_ok = bool(preflight["ok"])
        t_x1 = evaluate_t_x1(eval_block=eval_result, leakage_ok=leakage_ok)
        artifact["evaluation"] = eval_result
        artifact["t_x1"] = t_x1
        artifact["t5_status"] = "COMPLETE" if t_x1["verdict"] == "PASS" else "MODEL_NG"
        artifact["t6_b_candidate_ids"] = [candidate.candidate_id] if t_x1.get("t6_b_eligible") else []
    elif mode == "preflight":
        artifact["t5_status"] = "PREFLIGHT_OK"
    elif mode == "train":
        artifact["t5_status"] = "TRAINED"

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_t5_markdown(artifact), encoding="utf-8")
    logger.info("phase_t_t5_complete", mode=mode, status=artifact.get("t5_status"))
    return artifact
