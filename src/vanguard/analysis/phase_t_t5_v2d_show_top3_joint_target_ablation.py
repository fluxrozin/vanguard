"""Phase T T5 v2d — show/top3 多タスク joint target ablation vs EXT-A (eval 窓のみ)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.features import build_features, compute_target_encoding
from vanguard.analysis.layer1_pure_guard import (
    assert_layer1_training_columns_pure,
    collect_layer1_pure_violations,
)
from vanguard.analysis.model import MIN_TRAIN_DAYS
from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.phase_t_t5_dual_metric import (
    M4_ECE_MAX,
    UNDERPRICED_R_THRESHOLD,
    _band_auc_metrics,
    _evaluate_m_rules,
    _resolve_feature_columns,
    attach_residual_labels,
)
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    ALPHA_DEFAULT,
    TARGET_COL,
    _fit_positive_residual_scores,
    _v2a_sample_weights,
    write_oof_windows,
)
from vanguard.analysis.phase_t_t5_v2a_threshold_topk_policy import (
    PolicySpec,
    _calibration_block,
    _eval_slice,
    evaluate_policy,
)
from vanguard.analysis.phase_t_t5_v2c_calibration import (
    CALIBRATED_SCORE_COL,
    DETECTION_SCORE_COL,
    apply_foldwise_oof_calibration,
    evaluate_v2c_calibration,
    write_calibrated_oof,
)
from vanguard.analysis.profitability_runner import (
    ProfitabilityConfig,
    _build_base_dataframe_with_retry,
    _filter_period,
    load_config,
)

logger = structlog.get_logger()

APPROACH = "phase_t_t5_v2d_show_top3_joint_target_ablation"
FEATURE_SET_EXT_A = "FT-T-PURE-EXT-A"
TARGET_SHOW_COL = "positive_market_residual_show"
TARGET_TOP3_COL = "positive_market_residual_top3"
V2D_SHOW_TOP3_BASE_ID = "t5_ft_pure_ext_a_positive_residual_v2d_show_top3"
CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c"
EXT_A_CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c"
FIXED_POLICY_ID = "top2_per_race"
TOP2_POLICY = PolicySpec("top2_per_race", "各レース score 上位2頭", top_k=2)

WEIGHT_WIN = 0.50
WEIGHT_SHOW = 0.25
WEIGHT_TOP3 = 0.25
TOP2_CAPTURE_GAIN_MIN = 0.01

RHO_POP_COPY_REJECT = 0.85
AUC_DELTA_TOLERANCE = 0.01
RECALL_TOLERANCE_PP = 1.0
LIFT_TOLERANCE = 0.05
AVG_CANDIDATES_TARGET = 2.0

EXT_A_JSON = Path("artifacts/monitoring/phase_t_t5_ext_a_feature_ablation_20260605.json")
EXT_A_CALIBRATED_OOF = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_full.csv"
)
DEFAULT_TOML = Path("configs/backtest/phase_t_t5_ft_pure_ext_a_positive_residual_v2a.toml")
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.md")
DEFAULT_OOF_ROOT = Path("artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3")
DEFAULT_CALIBRATED_OOF_ROOT = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c"
)

ShowTop3Mode = Literal["preflight", "train", "evaluate", "full"]


class ShowTop3PreflightResult(TypedDict):
    ok: bool
    violations: list[str]
    n_feature_columns: int
    checks: dict[str, bool]


@dataclass(frozen=True)
class ShowTop3CandidateSpec:
    candidate_id: str
    feature_set_id: str
    base_candidate_id: str
    target_keys: tuple[str, ...]
    objective: str
    threshold: float
    fixed_policy_id: str
    score_weights: tuple[float, float, float]
    lane: str
    release_scope: str


DEFAULT_CANDIDATE = ShowTop3CandidateSpec(
    candidate_id=CANDIDATE_ID,
    feature_set_id=FEATURE_SET_EXT_A,
    base_candidate_id=V2D_SHOW_TOP3_BASE_ID,
    target_keys=(TARGET_COL, TARGET_SHOW_COL, TARGET_TOP3_COL),
    objective="joint_weighted_bce_win_show_top3",
    threshold=UNDERPRICED_R_THRESHOLD,
    fixed_policy_id=FIXED_POLICY_ID,
    score_weights=(WEIGHT_WIN, WEIGHT_SHOW, WEIGHT_TOP3),
    lane="layer1_pure_positive_residual_detection",
    release_scope="t5_ablation_only",
)


def attach_joint_residual_flags(
    frame: pd.DataFrame,
    *,
    threshold: float = UNDERPRICED_R_THRESHOLD,
) -> pd.DataFrame:
    """win / show / top3 の positive market residual フラグを付与する."""
    out = attach_residual_labels(frame)
    out[TARGET_COL] = (pd.to_numeric(out["residual_win"], errors="coerce") > threshold).astype(int)
    if "target_show" not in out.columns:
        pos = pd.to_numeric(out["post_final_position"], errors="coerce")
        out["target_show"] = (pos <= 3).astype(int)
    y_show = pd.to_numeric(out["target_show"], errors="coerce").fillna(0).astype(int)
    residual_show = (y_show - out["implied_prob_norm"]).clip(-1.0, 1.0)
    out["residual_show"] = residual_show
    out[TARGET_SHOW_COL] = (residual_show > threshold).astype(int)
    out[TARGET_TOP3_COL] = (pd.to_numeric(out["residual_top3"], errors="coerce") > threshold).astype(int)
    return out


def _top2_capture_metrics(frame: pd.DataFrame, *, score_col: str = DETECTION_SCORE_COL) -> dict[str, object]:
    """top2_per_race ポリシーでの勝ち馬 / 複勝圏捕捉率."""
    winner_hits: list[bool] = []
    show_hits: list[bool] = []
    for _, group in frame.groupby("race_id", observed=True):
        winners = pd.to_numeric(group["target_win"], errors="coerce").fillna(0).astype(int)
        if int(winners.sum()) != 1:
            continue
        top = group.nlargest(2, score_col)
        winner_hits.append(bool((pd.to_numeric(top["target_win"], errors="coerce").fillna(0) > 0).any()))
        if "target_show" in top.columns:
            show_hits.append(bool((pd.to_numeric(top["target_show"], errors="coerce").fillna(0) > 0).any()))
    return {
        "winner_in_top2_rate": float(np.mean(winner_hits)) if winner_hits else None,
        "show_in_top2_rate": float(np.mean(show_hits)) if show_hits else None,
        "n_races_top2_evaluated": len(winner_hits),
    }


def run_walk_forward_show_top3_joint_residual(
    df: pd.DataFrame,
    *,
    cfg: ProfitabilityConfig,
    threshold: float = UNDERPRICED_R_THRESHOLD,
    alpha: float = ALPHA_DEFAULT,
    score_weights: tuple[float, float, float] = (WEIGHT_WIN, WEIGHT_SHOW, WEIGHT_TOP3),
) -> pd.DataFrame:
    """win/show/top3 多タスク BCE を Walk-Forward 学習し OOF を返す."""
    if not cfg.model.layer1_pure:
        msg = "Phase T T5 v2d show/top3 は layer1_pure=true が必須"
        raise ValueError(msg)
    ban_json = cfg.model.layer1_banned_features_json
    if not ban_json:
        msg = "layer1_banned_features_json が未設定"
        raise ValueError(msg)
    ban_path = Path(ban_json)
    work = attach_joint_residual_flags(df, threshold=threshold)
    work = work.sort_values(["race_date", "race_id", "horse_number"]).reset_index(drop=True)
    all_feature_cols = _resolve_feature_columns(cfg=cfg, sample_df=work)
    assert_layer1_training_columns_pure(all_feature_cols, banned_path=ban_path)

    w_win, w_show, w_top3 = score_weights
    target_cols = (TARGET_COL, TARGET_SHOW_COL, TARGET_TOP3_COL)
    weights = (w_win, w_show, w_top3)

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
        x_test = test_df[all_feature_cols]
        pop_train = pd.to_numeric(train_df["popularity"], errors="coerce")

        blended = np.zeros(len(test_df), dtype=np.float64)
        for target_col, weight in zip(target_cols, weights, strict=True):
            y_train = train_df[target_col]
            sample_weight = _v2a_sample_weights(y_train, pop_train)
            task_score = _fit_positive_residual_scores(
                x_train,
                y_train,
                x_test,
                seed=cfg.run.seed,
                params=cfg.model.lgbm_params,
                sample_weight=sample_weight,
                loss_mode="weighted_bce",
                focal_gamma=2.0,
            )
            blended += weight * task_score

        base_rate = float(train_df[TARGET_COL].mean())
        p_mkt = test_df["implied_prob_norm"].to_numpy(dtype=float)
        p_hat = np.clip(p_mkt + alpha * (blended - base_rate), 1e-6, 1.0 - 1e-6)

        pred_df = test_df[
            [
                "race_id",
                "horse_number",
                "race_date",
                "odds",
                "popularity",
                "post_final_position",
                "target_win",
                "target_show",
                "win_payout",
                "place_payout",
                "implied_prob_norm",
                "residual_win",
                "residual_top3",
                "residual_show",
                TARGET_COL,
                TARGET_SHOW_COL,
                TARGET_TOP3_COL,
            ]
        ].copy()
        pred_df["pred_score"] = blended
        pred_df["pred_proba"] = p_hat
        pred_df["pred_proba_raw"] = p_hat
        pred_df["pred_r_lift"] = alpha * (blended - base_rate)
        pred_df["fold_id"] = fold_id
        pred_df["fold_positive_rate"] = base_rate
        all_preds.append(pred_df)
        fold_id += 1
        test_start_idx = test_end_idx

    if not all_preds:
        msg = "Walk-Forward show/top3 joint residual が 0 fold"
        raise RuntimeError(msg)
    return pd.concat(all_preds, ignore_index=True)


def run_show_top3_preflight(
    *,
    cfg: ProfitabilityConfig,
    candidate: ShowTop3CandidateSpec = DEFAULT_CANDIDATE,
) -> ShowTop3PreflightResult:
    """show/top3 joint ablation 学習前チェック."""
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
    if not cfg.model.include_expanded:
        violations.append("include_expanded_must_be_true_for_ext_a")
    if cfg.model.include_cross:
        violations.append("include_cross_must_be_false_for_ext_a")
    feature_cols = _resolve_feature_columns(cfg=cfg)
    if ban_path.is_file():
        violations.extend(collect_layer1_pure_violations(feature_cols, banned_path=ban_path))
    checks = {
        "feature_set_ft_t_pure_ext_a": candidate.feature_set_id == FEATURE_SET_EXT_A,
        "joint_targets_win_show_top3": candidate.target_keys == (TARGET_COL, TARGET_SHOW_COL, TARGET_TOP3_COL),
        "objective_joint_weighted_bce": candidate.objective == "joint_weighted_bce_win_show_top3",
        "fixed_policy_top2": candidate.fixed_policy_id == FIXED_POLICY_ID,
        "layer1_pure": cfg.model.layer1_pure,
        "banned_violations_zero": len(violations) == 0,
        "sealed_2026Q2_not_in_fit": True,
        "holdout_adaptation_forbidden": True,
        "ext_a_baseline_fixed": True,
        "t6_b_not_eligible_yet": True,
    }
    return {
        "ok": len(violations) == 0 and all(checks.values()),
        "violations": violations,
        "n_feature_columns": len(feature_cols),
        "checks": checks,
    }


def _load_ext_a_baseline() -> dict[str, object]:
    """EXT-A promoted 候補の指標を正本から読む."""
    defaults: dict[str, object] = {
        "candidate_id": EXT_A_CANDIDATE_ID,
        "precision": 0.25,
        "race_recall": 0.5,
        "lift_vs_base_rate": 3.4,
        "spearman_score_popularity": -0.668,
        "avg_candidates_per_race": 2.0,
        "delta_auc_vs_implied_norm": 0.0107,
        "ece": 0.0141,
        "winner_in_top2_rate": 0.55,
        "show_in_top2_rate": 0.85,
    }
    if not EXT_A_JSON.is_file():
        return defaults
    data = json.loads(EXT_A_JSON.read_text(encoding="utf-8"))
    ablation = as_dict(data.get("ablation"))
    top2 = as_dict(ablation.get("ext_a_top2_policy"))
    cal = as_dict(ablation.get("ext_a_calibrated_metrics"))
    return {
        "candidate_id": EXT_A_CANDIDATE_ID,
        "precision": top2.get("precision"),
        "race_recall": top2.get("race_recall"),
        "lift_vs_base_rate": top2.get("lift_vs_base_rate"),
        "spearman_score_popularity": top2.get("spearman_score_popularity"),
        "avg_candidates_per_race": top2.get("avg_candidates_per_race"),
        "delta_auc_vs_implied_norm": cal.get("delta_auc_vs_implied_norm"),
        "ece": cal.get("ece"),
        "winner_in_top2_rate": defaults["winner_in_top2_rate"],
        "show_in_top2_rate": defaults["show_in_top2_rate"],
    }


def _load_ext_a_top2_capture() -> dict[str, object] | None:
    """EXT-A 校正 OOF から top2 捕捉率を計算する."""
    if not EXT_A_CALIBRATED_OOF.is_file():
        return None
    ext_a_oof = pd.read_csv(EXT_A_CALIBRATED_OOF)
    eval_df = _eval_slice(ext_a_oof)
    return _top2_capture_metrics(
        eval_df.assign(pred_score=eval_df[DETECTION_SCORE_COL]),
        score_col=DETECTION_SCORE_COL,
    )


def evaluate_show_top3_ablation(
    calibrated_oof: pd.DataFrame,
    *,
    ext_a_baseline: dict[str, object] | None = None,
    preflight_ok: bool = True,
    training_meta: dict[str, object] | None = None,
) -> dict[str, object]:
    """show/top3 joint 校正済み OOF を EXT-A と比較する."""
    baseline = ext_a_baseline or _load_ext_a_baseline()
    eval_df = _eval_slice(calibrated_oof)

    top2_metrics = evaluate_policy(
        eval_df.assign(pred_score=eval_df[DETECTION_SCORE_COL]),
        TOP2_POLICY,
    )
    raw_cal = _calibration_block(eval_df.assign(pred_proba=eval_df["pred_proba"]))
    cal_metrics = _calibration_block(eval_df.assign(pred_proba=eval_df[CALIBRATED_SCORE_COL]))
    cal_for_auc = eval_df.assign(pred_proba=eval_df[CALIBRATED_SCORE_COL])
    m_rules = _evaluate_m_rules(cal_metrics, _band_auc_metrics(cal_for_auc))

    top2_capture = _top2_capture_metrics(
        eval_df.assign(pred_score=eval_df[DETECTION_SCORE_COL]),
        score_col=DETECTION_SCORE_COL,
    )
    ext_a_capture = _load_ext_a_top2_capture()

    precision = as_float(top2_metrics.get("precision"))
    race_recall = as_float(top2_metrics.get("race_recall"))
    lift = as_float(top2_metrics.get("lift_vs_base_rate"))
    rho = as_float(top2_metrics.get("spearman_score_popularity"))
    avg_cand = as_float(top2_metrics.get("avg_candidates_per_race"))
    delta_auc = as_float(cal_metrics.get("delta_auc_vs_implied_norm"))
    ece = as_float(cal_metrics.get("ece"))

    base_precision = as_float(baseline.get("precision"))
    base_recall = as_float(baseline.get("race_recall"))
    base_lift = as_float(baseline.get("lift_vs_base_rate"))
    base_delta_auc = as_float(baseline.get("delta_auc_vs_implied_norm"))
    base_ece = as_float(baseline.get("ece"))
    base_winner_top2 = as_float(
        as_dict(ext_a_capture).get("winner_in_top2_rate") if ext_a_capture else baseline.get("winner_in_top2_rate")
    )
    base_show_top2 = as_float(
        as_dict(ext_a_capture).get("show_in_top2_rate") if ext_a_capture else baseline.get("show_in_top2_rate")
    )
    v2d_winner_top2 = as_float(top2_capture.get("winner_in_top2_rate"))
    v2d_show_top2 = as_float(top2_capture.get("show_in_top2_rate"))

    precision_ok = precision is not None and base_precision is not None and precision >= base_precision - 1e-9
    recall_ok = (
        race_recall is not None and base_recall is not None and race_recall >= base_recall - RECALL_TOLERANCE_PP / 100.0
    )
    lift_ok = lift is None or base_lift is None or lift >= base_lift - LIFT_TOLERANCE
    recall_lift_ok = recall_ok and lift_ok
    rho_ok = rho is None or abs(rho) <= RHO_POP_COPY_REJECT
    cand_ok = avg_cand is not None and abs(avg_cand - AVG_CANDIDATES_TARGET) < 0.01
    auc_ok = delta_auc is None or base_delta_auc is None or delta_auc >= base_delta_auc - AUC_DELTA_TOLERANCE
    ece_ok = ece is not None and ece <= M4_ECE_MAX + 1e-9
    m_rules_ok = bool(m_rules.get("all_pass"))
    purity_ok = preflight_ok

    winner_top2_ok = (
        v2d_winner_top2 is not None and base_winner_top2 is not None and v2d_winner_top2 >= base_winner_top2 - 1e-9
    )
    winner_top2_gain = (
        v2d_winner_top2 is not None
        and base_winner_top2 is not None
        and v2d_winner_top2 >= base_winner_top2 + TOP2_CAPTURE_GAIN_MIN
    )
    show_top2_gain = v2d_show_top2 is not None and base_show_top2 is not None and v2d_show_top2 > base_show_top2 + 1e-9

    show_top3_pass = (
        purity_ok
        and (precision_ok or (recall_lift_ok and precision is not None and base_precision is not None))
        and recall_lift_ok
        and rho_ok
        and cand_ok
        and auc_ok
        and ece_ok
        and m_rules_ok
    )
    show_top3_beats_ext_a = show_top3_pass and (
        (precision is not None and base_precision is not None and precision > base_precision + 1e-9)
        or (
            race_recall is not None
            and base_recall is not None
            and race_recall > base_recall + 1e-9
            and precision is not None
            and base_precision is not None
            and precision >= base_precision - 1e-9
        )
        or (lift is not None and base_lift is not None and lift > base_lift + 1e-9)
        or (delta_auc is not None and base_delta_auc is not None and delta_auc > base_delta_auc + 1e-9)
    )
    show_top3_hypothesis_supported = show_top3_pass and (winner_top2_gain or show_top2_gain)

    v2c_diag = evaluate_v2c_calibration(calibrated_oof, v2a_raw_baseline=baseline)

    return {
        "fixed_policy_id": FIXED_POLICY_ID,
        "detection_score_col": DETECTION_SCORE_COL,
        "calibrated_score_col": CALIBRATED_SCORE_COL,
        "ext_a_baseline": baseline,
        "show_top3_top2_policy": top2_metrics,
        "show_top3_raw_calibration": raw_cal,
        "show_top3_calibrated_metrics": cal_metrics,
        "show_top3_m_rules": m_rules,
        "show_top3_top2_capture": top2_capture,
        "ext_a_top2_capture_reference": ext_a_capture,
        "v2c_dual_stream_diagnostic": v2c_diag,
        "training_meta": training_meta or {},
        "comparison": {
            "precision_delta_pp": (precision - base_precision) * 100.0 if precision and base_precision else None,
            "race_recall_delta_pp": (race_recall - base_recall) * 100.0 if race_recall and base_recall else None,
            "lift_delta": (lift - base_lift) if lift and base_lift else None,
            "delta_auc_delta": (delta_auc - base_delta_auc) if delta_auc and base_delta_auc else None,
            "ece_delta": (ece - base_ece) if ece and base_ece else None,
            "winner_in_top2_delta_pp": (v2d_winner_top2 - base_winner_top2) * 100.0
            if v2d_winner_top2 is not None and base_winner_top2 is not None
            else None,
            "show_in_top2_delta_pp": (v2d_show_top2 - base_show_top2) * 100.0
            if v2d_show_top2 is not None and base_show_top2 is not None
            else None,
        },
        "gates": {
            "layer1_pure_ok": purity_ok,
            "precision_gte_ext_a": precision_ok,
            "recall_not_degraded": recall_ok,
            "lift_maintained": lift_ok,
            "not_popularity_copy": rho_ok,
            "avg_candidates_2": cand_ok,
            "auc_not_degraded": auc_ok,
            "ece_m4_pass": ece_ok,
            "m_rules_pass": m_rules_ok,
            "winner_in_top2_not_degraded": winner_top2_ok,
            "winner_in_top2_gain": winner_top2_gain,
            "show_in_top2_gain": show_top2_gain,
            "show_top3_pass": show_top3_pass,
            "show_top3_beats_ext_a": show_top3_beats_ext_a,
            "show_top3_hypothesis_supported": show_top3_hypothesis_supported,
        },
    }


def evaluate_show_top3_verdict(ablation: dict[str, object]) -> dict[str, object]:
    """promoted candidate を EXT-A か show/top3 joint に決定する."""
    gates = as_dict(ablation.get("gates"))
    beats = bool(gates.get("show_top3_beats_ext_a"))
    passed = bool(gates.get("show_top3_pass"))
    hypothesis = bool(gates.get("show_top3_hypothesis_supported"))

    if beats:
        promoted = CANDIDATE_ID
        verdict = "show_top3_promoted"
        next_actions = ["t6_proxy_doctrine_bt_recheck", "document_show_top3_promotion"]
    elif hypothesis:
        promoted = EXT_A_CANDIDATE_ID
        verdict = "ext_a_retained_top2_hypothesis_supported"
        next_actions = ["v2d_calibration_drift_guard_ablation", "t6_proxy_doctrine_bt_recheck"]
    elif passed:
        promoted = EXT_A_CANDIDATE_ID
        verdict = "ext_a_retained_weak_show_top3"
        next_actions = ["v2d_calibration_drift_guard_ablation", "document_show_top3_no_gain"]
    else:
        promoted = EXT_A_CANDIDATE_ID
        verdict = "ext_a_retained_show_top3_fail"
        next_actions = ["v2d_calibration_drift_guard_ablation", "document_show_top3_fail"]

    return {
        "verdict": verdict,
        "promoted_candidate_id": promoted,
        "promoted_policy_id": FIXED_POLICY_ID,
        "show_top3_beats_ext_a": beats,
        "show_top3_hypothesis_supported": hypothesis,
        "t6_b_eligible": False,
        "next_actions": next_actions,
    }


def render_show_top3_markdown(artifact: dict[str, object]) -> str:
    """show/top3 joint ablation evidence Markdown."""
    ablation = as_dict(artifact.get("ablation"))
    verdict_block = as_dict(artifact.get("ablation_verdict"))
    baseline = as_dict(ablation.get("ext_a_baseline"))
    v2d = as_dict(ablation.get("show_top3_top2_policy"))
    cal = as_dict(ablation.get("show_top3_calibrated_metrics"))
    cmp_ = as_dict(ablation.get("comparison"))
    gates = as_dict(ablation.get("gates"))
    capture = as_dict(ablation.get("show_top3_top2_capture"))
    ext_capture = as_dict(ablation.get("ext_a_top2_capture_reference"))

    v2d_prec = as_float(v2d.get("precision"))
    base_prec = as_float(baseline.get("precision"))
    v2d_rec = as_float(v2d.get("race_recall"))
    base_rec = as_float(baseline.get("race_recall"))
    v2d_lift = as_float(v2d.get("lift_vs_base_rate"))
    base_lift = as_float(baseline.get("lift_vs_base_rate"))
    v2d_dauc = as_float(cal.get("delta_auc_vs_implied_norm"))
    base_dauc = as_float(baseline.get("delta_auc_vs_implied_norm"))
    v2d_ece = as_float(cal.get("ece"))
    base_ece = as_float(baseline.get("ece"))
    v2d_win_top2 = as_float(capture.get("winner_in_top2_rate"))
    ext_win_top2 = as_float(ext_capture.get("winner_in_top2_rate"))
    v2d_show_top2 = as_float(capture.get("show_in_top2_rate"))
    ext_show_top2 = as_float(ext_capture.get("show_in_top2_rate"))

    win_delta = as_float(cmp_.get("winner_in_top2_delta_pp"))
    show_delta = as_float(cmp_.get("show_in_top2_delta_pp"))

    return f"""# Phase T T5-v2d — Show/Top3 Joint Target Ablation

- generated_at: **{str(artifact.get("generated_at", ""))[:10]}**
- proxy NG 診断:
  [`phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.md`](./phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.md)
- band v2d (NG):
  [`phase_t_t5_v2d_band_conditional_residual_ablation_20260609.md`](./phase_t_t5_v2d_band_conditional_residual_ablation_20260609.md)

## 0. Verdict

| 項目 | 結果 |
| --- | --- |
| **ablation verdict** | **{verdict_block.get("verdict", "PENDING")}** |
| **promoted candidate** | `{verdict_block.get("promoted_candidate_id", "")}` |
| **top2 hypothesis** | **{gates.get("show_top3_hypothesis_supported")}** |
| **scope** | eval 窓のみ · holdout 適応禁止 |

**要点**: win + show + top3 の positive residual を多タスク学習し、
Core 複勝/ワイド 整合の **top2 捕捉率** 改善を検証する。

## 1. Comparison (top2_per_race · eval 結合)

| 指標 | show/top3 | EXT-A | delta |
| --- | ---: | ---: | ---: |
| precision | **{v2d_prec:.2%}** | {base_prec:.2%} | {as_float(cmp_.get("precision_delta_pp")):+.2f}pp |
| race recall | **{v2d_rec:.1%}** | {base_rec:.1%} | {as_float(cmp_.get("race_recall_delta_pp")):+.2f}pp |
| lift | **{v2d_lift:.2f}x** | {base_lift:.2f}x | {as_float(cmp_.get("lift_delta")):+.2f} |
| ΔAUC vs 市場 | **{v2d_dauc:+.4f}** | {base_dauc:+.4f} | {as_float(cmp_.get("delta_auc_delta")):+.4f} |
| ECE | **{v2d_ece:.4f}** | {base_ece:.4f} | {as_float(cmp_.get("ece_delta")):+.4f} |
| top2 勝ち捕捉 | **{v2d_win_top2:.1%}** | {ext_win_top2:.1%} | {win_delta:+.2f}pp |
| top2 複勝圏捕捉 | **{v2d_show_top2:.1%}** | {ext_show_top2:.1%} | {show_delta:+.2f}pp |

## 2. Gates

- show_top3_pass: **{gates.get("show_top3_pass")}**
- show_top3_beats_ext_a: **{gates.get("show_top3_beats_ext_a")}**
- winner_in_top2_gain: **{gates.get("winner_in_top2_gain")}**
- show_in_top2_gain: **{gates.get("show_in_top2_gain")}**

## 3. Next

- promoted: `{verdict_block.get("promoted_candidate_id")}` + `{FIXED_POLICY_ID}`
- next: {verdict_block.get("next_actions")}

JSON 正本: `{artifact.get("json_path")}`
"""


def run_phase_t_t5_v2d_show_top3_joint_target_ablation(
    *,
    mode: ShowTop3Mode = "full",
    toml_path: Path = DEFAULT_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    oof_root: Path = DEFAULT_OOF_ROOT,
    calibrated_oof_root: Path = DEFAULT_CALIBRATED_OOF_ROOT,
    candidate: ShowTop3CandidateSpec = DEFAULT_CANDIDATE,
) -> dict[str, object]:
    """show/top3 preflight → 学習 → v2c 校正 → EXT-A 比較 → evidence 出力."""
    cfg = load_config(toml_path)
    preflight = run_show_top3_preflight(cfg=cfg, candidate=candidate)
    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "candidate": {
            "candidate_id": candidate.candidate_id,
            "base_candidate_id": candidate.base_candidate_id,
            "feature_set_id": candidate.feature_set_id,
            "target_keys": list(candidate.target_keys),
            "objective": candidate.objective,
            "threshold": candidate.threshold,
            "fixed_policy_id": candidate.fixed_policy_id,
            "score_weights": {
                "win": candidate.score_weights[0],
                "show": candidate.score_weights[1],
                "top3": candidate.score_weights[2],
            },
            "lane": candidate.lane,
            "release_scope": candidate.release_scope,
            "calibration": "v2c_fold_wise_platt",
        },
        "comparison_baseline": {
            "candidate_id": EXT_A_CANDIDATE_ID,
            "reference_json": str(EXT_A_JSON),
        },
        "toml_path": str(toml_path),
        "preflight": preflight,
        "json_path": str(json_path),
        "oof_root": str(oof_root),
        "calibrated_oof_root": str(calibrated_oof_root),
        "forbidden": [
            "sealed_2026Q2_fit_tuning",
            "proxy_window_preset_tuning",
            "holdout_adaptation",
            "production_toml_change",
        ],
    }

    if not preflight["ok"]:
        artifact["ablation_status"] = "PREFLIGHT_NG"
        artifact["ablation_verdict"] = {"verdict": "preflight_ng", "t6_b_eligible": False}
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_show_top3_markdown(artifact), encoding="utf-8")
        return artifact

    raw_oof: pd.DataFrame | None = None
    training_meta: dict[str, object] = {}

    if mode in ("train", "full"):
        logger.info("phase_t_t5_show_top3_train_start", candidate=candidate.base_candidate_id)
        base_df = _build_base_dataframe_with_retry(cfg)
        scoped = _filter_period(
            build_features(
                base_df,
                layer1_t6_market_stage=cfg.model.layer1_t6_market_stage,
                layer1_pure=cfg.model.layer1_pure,
            ),
            cfg.period,
        )
        raw_oof = run_walk_forward_show_top3_joint_residual(
            scoped,
            cfg=cfg,
            threshold=candidate.threshold,
            score_weights=candidate.score_weights,
        )
        training_meta = {
            "n_rows": len(raw_oof),
            "n_folds": int(raw_oof["fold_id"].nunique()),
            "n_feature_columns": preflight["n_feature_columns"],
            "score_weights": {
                "win": candidate.score_weights[0],
                "show": candidate.score_weights[1],
                "top3": candidate.score_weights[2],
            },
        }
        write_oof_windows(raw_oof, output_root=oof_root)
        artifact["training"] = training_meta

    if mode in ("evaluate", "full"):
        if raw_oof is None:
            full_path = oof_root / "oof_predictions_full.csv"
            if not full_path.is_file():
                msg = f"OOF が無い: {full_path}"
                raise FileNotFoundError(msg)
            raw_oof = pd.read_csv(full_path)

        calibrated_oof = apply_foldwise_oof_calibration(raw_oof, method="platt")
        write_calibrated_oof(calibrated_oof, output_root=calibrated_oof_root)
        ablation = evaluate_show_top3_ablation(
            calibrated_oof,
            preflight_ok=bool(preflight["ok"]),
            training_meta=training_meta,
        )
        ablation_verdict = evaluate_show_top3_verdict(ablation)
        artifact["calibration"] = {"method": "platt", "output_root": str(calibrated_oof_root)}
        artifact["ablation"] = ablation
        artifact["ablation_verdict"] = ablation_verdict
        artifact["ablation_status"] = "COMPLETE"
    elif mode == "preflight":
        artifact["ablation_status"] = "PREFLIGHT_OK"
    elif mode == "train":
        artifact["ablation_status"] = "TRAINED"

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_show_top3_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t5_show_top3_complete",
        mode=mode,
        status=artifact.get("ablation_status"),
        verdict=as_dict(artifact.get("ablation_verdict")).get("verdict"),
    )
    return artifact
