"""Phase T T5 v2c - v2a promoted candidate への post-hoc 校正."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
import structlog
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss

from vanguard.analysis.layer1_t6_i3_calibration import (
    _compute_ece,
    _popularity_band_series,
    _safe_roc_auc,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_t_t5_dual_metric import (
    EVAL_WINDOWS,
    FEATURE_SET_ID,
    M4_ECE_MAX,
    _band_auc_metrics,
    _evaluate_m_rules,
)
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    DEFAULT_OOF_ROOT as V2A_OOF_ROOT,
)
from vanguard.analysis.phase_t_t5_v2a_threshold_topk_policy import (
    PolicySpec,
    evaluate_policy,
)

TOP2_POLICY = PolicySpec("top2_per_race", "各レース score 上位2頭", top_k=2)

logger = structlog.get_logger()

APPROACH = "phase_t_t5_v2c_calibration"
CANDIDATE_ID = "t5_ft_pure_core_positive_residual_v2a_top2_calibrated_v2c"
PROMOTED_BASE_ID = "t5_ft_pure_core_positive_residual_v2a"
FIXED_POLICY_ID = "top2_per_race"
DETECTION_SCORE_COL = "detection_score_raw"
CALIBRATED_SCORE_COL = "calibrated_score"

V2A_PILOT_JSON = Path("artifacts/monitoring/phase_t_t5_v2a_positive_residual_pilot_20260605.json")
V2A_POLICY_JSON = Path("artifacts/monitoring/phase_t_t5_v2a_threshold_topk_policy_20260605.json")

DEFAULT_OOF = V2A_OOF_ROOT / "oof_predictions_full.csv"
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t5_v2c_calibration_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t5_v2c_calibration_20260605.md")
DEFAULT_CALIBRATED_OOF_ROOT = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_core_positive_residual_v2a_top2_calibrated_v2c"
)

TOP2_METRIC_TOLERANCE_PP = 1.0
TOP2_OVERLAP_MIN = 0.85
AUC_DELTA_TOLERANCE = 0.01
BRIER_DEGRADE_MAX = 0.005
ECE_IMPROVE_RATIO = 0.7

CalibrationMethod = Literal["platt", "isotonic"]


@dataclass(frozen=True)
class V2cSpec:
    candidate_id: str
    promoted_base_id: str
    feature_set_id: str
    policy_id: str
    primary_method: CalibrationMethod
    calibration_target: str
    calibration_input: str


DEFAULT_SPEC = V2cSpec(
    candidate_id=CANDIDATE_ID,
    promoted_base_id=PROMOTED_BASE_ID,
    feature_set_id=FEATURE_SET_ID,
    policy_id=FIXED_POLICY_ID,
    primary_method="platt",
    calibration_target="target_win",
    calibration_input="pred_proba",
)


def _fit_platt(x: np.ndarray, y: np.ndarray) -> LogisticRegression:
    lr = LogisticRegression(C=1e10, solver="lbfgs", max_iter=1000)
    lr.fit(x.reshape(-1, 1), y)
    return lr


def _apply_platt(model: LogisticRegression, x: np.ndarray) -> np.ndarray:
    return model.predict_proba(x.reshape(-1, 1))[:, 1].clip(1e-6, 1.0 - 1e-6)


def _fit_isotonic(x: np.ndarray, y: np.ndarray) -> IsotonicRegression:
    iso = IsotonicRegression(y_min=0.001, y_max=0.999, out_of_bounds="clip")
    iso.fit(x, y)
    return iso


def _apply_isotonic(model: IsotonicRegression, x: np.ndarray) -> np.ndarray:
    return model.predict(x).clip(1e-6, 1.0 - 1e-6)


def apply_foldwise_oof_calibration(
    oof: pd.DataFrame,
    *,
    method: CalibrationMethod = "platt",
    input_col: str = "pred_proba",
    target_col: str = "target_win",
) -> pd.DataFrame:
    """fold 単位 OOF 校正。detection_score_raw は pred_score を維持する."""
    work = oof.copy()
    if "pred_score" not in work.columns:
        msg = "pred_score 列が必要"
        raise ValueError(msg)
    if input_col not in work.columns:
        msg = f"{input_col} 列が必要"
        raise ValueError(msg)

    work[DETECTION_SCORE_COL] = pd.to_numeric(work["pred_score"], errors="coerce").fillna(0.0)
    calibrated = np.full(len(work), np.nan, dtype=float)

    for fold_id in sorted(work["fold_id"].dropna().unique()):
        train_mask = work["fold_id"] != fold_id
        test_mask = work["fold_id"] == fold_id
        x_train = pd.to_numeric(work.loc[train_mask, input_col], errors="coerce").fillna(0.0).to_numpy()
        y_train = pd.to_numeric(work.loc[train_mask, target_col], errors="coerce").fillna(0).astype(int).to_numpy()
        x_test = pd.to_numeric(work.loc[test_mask, input_col], errors="coerce").fillna(0.0).to_numpy()
        if len(x_train) < 50 or len(x_test) == 0:
            continue
        if method == "platt":
            model = _fit_platt(x_train, y_train)
            calibrated[test_mask.to_numpy()] = _apply_platt(model, x_test)
        elif method == "isotonic":
            model = _fit_isotonic(x_train, y_train)
            calibrated[test_mask.to_numpy()] = _apply_isotonic(model, x_test)
        else:
            msg = f"未知の校正方式: {method}"
            raise ValueError(msg)

    work[CALIBRATED_SCORE_COL] = np.where(np.isnan(calibrated), work[input_col], calibrated)
    work["pred_proba_calibrated"] = work[CALIBRATED_SCORE_COL]
    return work


def _eval_slice(frame: pd.DataFrame) -> pd.DataFrame:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    mask = pd.Series(False, index=frame.index)
    for _, start, end in EVAL_WINDOWS:
        mask |= (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
    return frame.loc[mask]


def _calibration_metrics(
    frame: pd.DataFrame,
    *,
    score_col: str,
    target_col: str = "target_win",
) -> dict[str, object]:
    y = pd.to_numeric(frame[target_col], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(frame[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    implied = pd.to_numeric(frame["implied_prob_norm"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    auc = _safe_roc_auc(y, p)
    auc_implied = _safe_roc_auc(y, implied)
    return {
        "auc": auc,
        "auc_implied_norm": auc_implied,
        "delta_auc_vs_implied_norm": (auc - auc_implied) if auc is not None and auc_implied is not None else None,
        "brier": float(brier_score_loss(y, p)),
        "brier_implied_norm": float(brier_score_loss(y, implied)),
        "delta_brier_vs_implied_norm": float(brier_score_loss(y, p)) - float(brier_score_loss(y, implied)),
        "ece": _compute_ece(y, p),
        "n_rows": len(frame),
    }


def _band_ece_gap(frame: pd.DataFrame, *, score_col: str) -> list[dict[str, object]]:
    work = frame.copy()
    work["popularity_band"] = _popularity_band_series(work)
    y = pd.to_numeric(work["target_win"], errors="coerce").fillna(0).astype(int)
    rows: list[dict[str, object]] = []
    for band, grp in work.groupby("popularity_band", observed=True):
        p = pd.to_numeric(grp[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
        yy = y.loc[grp.index]
        ece = _compute_ece(yy, p)
        rows.append(
            {
                "band": str(band),
                "n": len(grp),
                "ece": ece,
                "mean_pred": float(p.mean()),
                "mean_actual": float(yy.mean()),
            }
        )
    return rows


def _top2_race_sets(frame: pd.DataFrame, *, score_col: str) -> dict[str, set[int]]:
    sets: dict[str, set[int]] = {}
    for race_id, group in frame.groupby("race_id", observed=True):
        top = group.nlargest(2, score_col)
        sets[str(race_id)] = set(top["horse_number"].astype(int).tolist())
    return sets


def _top2_overlap(raw_sets: dict[str, set[int]], cal_sets: dict[str, set[int]]) -> dict[str, object]:
    overlaps: list[float] = []
    identical = 0
    for race_id in raw_sets:
        if race_id not in cal_sets:
            continue
        raw = raw_sets[race_id]
        cal = cal_sets[race_id]
        union = raw | cal
        inter = raw & cal
        overlaps.append(len(inter) / len(union) if union else 1.0)
        if raw == cal:
            identical += 1
    n = len(overlaps)
    return {
        "mean_jaccard_overlap": float(np.mean(overlaps)) if overlaps else None,
        "identical_race_rate": float(identical / n) if n > 0 else None,
        "n_races": n,
    }


def _load_v2a_raw_baselines() -> dict[str, object]:
    defaults: dict[str, object] = {
        "ece": 0.055275129878451935,
        "brier": 0.06115070211249726,
        "delta_auc_vs_implied_norm": 0.01076235754411825,
        "top2_precision": 0.25,
        "top2_race_recall": 0.5,
        "top2_lift": 3.400689819219791,
    }
    if V2A_POLICY_JSON.is_file():
        data = json.loads(V2A_POLICY_JSON.read_text(encoding="utf-8"))
        sweep = as_dict(data.get("policy_sweep"))
        cal = as_dict(sweep.get("calibration_inherited"))
        for row in as_list(sweep.get("policies")):
            r = as_dict(row)
            if r.get("policy_id") == FIXED_POLICY_ID:
                defaults.update(
                    {
                        "top2_precision": r.get("precision"),
                        "top2_race_recall": r.get("race_recall"),
                        "top2_lift": r.get("lift_vs_base_rate"),
                        "ece": cal.get("ece"),
                        "brier": cal.get("brier"),
                        "delta_auc_vs_implied_norm": cal.get("delta_auc_vs_implied_norm"),
                    }
                )
                break
    return defaults


def evaluate_v2c_calibration(
    calibrated_oof: pd.DataFrame,
    *,
    v2a_raw_baseline: dict[str, object] | None = None,
) -> dict[str, object]:
    """raw vs calibrated の校正評価と top2 品質比較."""
    baseline = v2a_raw_baseline or _load_v2a_raw_baselines()
    eval_df = _eval_slice(calibrated_oof)

    raw_metrics = _calibration_metrics(eval_df, score_col="pred_proba")
    cal_metrics = _calibration_metrics(eval_df, score_col=CALIBRATED_SCORE_COL)

    raw_policy = evaluate_policy(
        eval_df.assign(pred_score=eval_df[DETECTION_SCORE_COL]),
        TOP2_POLICY,
    )
    cal_policy_diag = evaluate_policy(
        eval_df.assign(pred_score=eval_df[CALIBRATED_SCORE_COL]),
        TOP2_POLICY,
    )

    raw_sets = _top2_race_sets(eval_df, score_col=DETECTION_SCORE_COL)
    cal_sets = _top2_race_sets(eval_df, score_col=CALIBRATED_SCORE_COL)
    overlap = _top2_overlap(raw_sets, cal_sets)

    raw_score = pd.to_numeric(eval_df[DETECTION_SCORE_COL], errors="coerce")
    cal_score = pd.to_numeric(eval_df[CALIBRATED_SCORE_COL], errors="coerce")
    rank_corr = float(raw_score.corr(cal_score, method="spearman")) if len(eval_df) > 10 else None

    band_ece_raw = _band_ece_gap(eval_df, score_col="pred_proba")
    band_ece_cal = _band_ece_gap(eval_df, score_col=CALIBRATED_SCORE_COL)

    cal_for_auc = eval_df.assign(pred_proba=eval_df[CALIBRATED_SCORE_COL])
    m_rules = _evaluate_m_rules(cal_metrics, _band_auc_metrics(cal_for_auc))

    return {
        "fixed_policy_id": FIXED_POLICY_ID,
        "detection_score_col": DETECTION_SCORE_COL,
        "calibrated_score_col": CALIBRATED_SCORE_COL,
        "v2a_raw_baseline": baseline,
        "raw_calibration_metrics": raw_metrics,
        "calibrated_metrics": cal_metrics,
        "top2_policy_raw_detection": raw_policy,
        "top2_policy_calibrated_diagnostic": cal_policy_diag,
        "rank_correlation_raw_vs_calibrated": rank_corr,
        "top2_candidate_overlap": overlap,
        "band_ece_raw": band_ece_raw,
        "band_ece_calibrated": band_ece_cal,
        "m_rules_calibrated": m_rules,
    }


def evaluate_v2c_verdict(evaluation: dict[str, object]) -> dict[str, object]:
    """v2c PASS / 不採用 判定と T-X1 再判定."""
    baseline = as_dict(evaluation.get("v2a_raw_baseline"))
    raw_cal = as_dict(evaluation.get("raw_calibration_metrics"))
    cal = as_dict(evaluation.get("calibrated_metrics"))
    raw_top2 = as_dict(evaluation.get("top2_policy_raw_detection"))
    overlap = as_dict(evaluation.get("top2_candidate_overlap"))
    m_rules = as_dict(evaluation.get("m_rules_calibrated"))

    raw_ece = as_float(baseline.get("ece"), default=as_float(raw_cal.get("ece"), default=1.0))
    cal_ece = as_float(cal.get("ece"))
    raw_brier = as_float(baseline.get("brier"), default=as_float(raw_cal.get("brier"), default=1.0))
    cal_brier = as_float(cal.get("brier"))
    raw_delta_auc = as_float(baseline.get("delta_auc_vs_implied_norm"))
    cal_delta_auc = as_float(cal.get("delta_auc_vs_implied_norm"))

    base_prec = as_float(baseline.get("top2_precision"))
    base_recall = as_float(baseline.get("top2_race_recall"))
    base_lift = as_float(baseline.get("top2_lift"))
    det_prec = as_float(raw_top2.get("precision"))
    det_recall = as_float(raw_top2.get("race_recall"))
    det_lift = as_float(raw_top2.get("lift_vs_base_rate"))

    ece_improved = cal_ece is not None and cal_ece < raw_ece * ECE_IMPROVE_RATIO
    ece_m4_pass = cal_ece is not None and cal_ece <= M4_ECE_MAX + 1e-9
    brier_ok = (
        cal_brier is not None
        and raw_brier is not None
        and cal_brier <= raw_brier + BRIER_DEGRADE_MAX + 1e-9
    )
    auc_ok = (
        cal_delta_auc is not None
        and raw_delta_auc is not None
        and cal_delta_auc >= raw_delta_auc - AUC_DELTA_TOLERANCE
    )
    top2_ok = (
        det_prec is not None
        and base_prec is not None
        and det_recall is not None
        and base_recall is not None
        and det_prec >= base_prec - TOP2_METRIC_TOLERANCE_PP / 100.0
        and det_recall >= base_recall - TOP2_METRIC_TOLERANCE_PP / 100.0
        and (det_lift is None or base_lift is None or det_lift >= base_lift - 0.05)
    )
    overlap_ok = as_float(overlap.get("mean_jaccard_overlap"), default=0.0) >= TOP2_OVERLAP_MIN - 1e-9

    v2c_pass = ece_improved and brier_ok and top2_ok and auc_ok
    # 候補抽出は detection_score_raw 固定のため overlap は診断のみ
    t_x1_pass = v2c_pass and bool(m_rules.get("all_pass"))

    if t_x1_pass:
        verdict = "v2c_pass_t_x1_ready"
        next_actions = ["ext_a_preflight", "t6_b_preflight_after_t_x1"]
    elif v2c_pass:
        verdict = "v2c_pass_partial"
        next_actions = ["document_dual_stream_policy", "ext_a_preflight"]
    else:
        verdict = "v2c_revisit"
        next_actions = ["isotonic_calibration", "dual_stream_rank_only_release_b"]

    return {
        "verdict": verdict,
        "v2c_pass": v2c_pass,
        "ece_improved": ece_improved,
        "ece_m4_pass": ece_m4_pass,
        "brier_ok": brier_ok,
        "auc_ok": auc_ok,
        "top2_detection_ok": top2_ok,
        "top2_overlap_ok": overlap_ok,
        "t_x1_re_eval": {
            "verdict": "PASS" if t_x1_pass else "NG",
            "m_rules_pass": bool(m_rules.get("all_pass")),
            "t6_b_eligible": t_x1_pass,
        },
        "next_actions": next_actions,
    }


def write_calibrated_oof(oof: pd.DataFrame, *, output_root: Path = DEFAULT_CALIBRATED_OOF_ROOT) -> dict[str, Path]:
    """校正済み OOF を書き出す."""
    output_root.mkdir(parents=True, exist_ok=True)
    full_path = output_root / "oof_predictions_full.csv"
    oof.to_csv(full_path, index=False)
    paths: dict[str, Path] = {"full": full_path}
    dates = pd.to_datetime(oof["race_date"], errors="coerce")
    for window_key, start, end in EVAL_WINDOWS:
        mask = (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
        path = output_root / f"oof_predictions_{window_key}.csv"
        oof.loc[mask].to_csv(path, index=False)
        paths[window_key] = path
    return paths


def render_v2c_markdown(artifact: dict[str, object]) -> str:
    """v2c evidence Markdown."""
    spec = as_dict(artifact.get("spec"))
    evaluation = as_dict(artifact.get("evaluation"))
    verdict = as_dict(artifact.get("v2c_verdict"))
    baseline = as_dict(evaluation.get("v2a_raw_baseline"))
    raw_cal = as_dict(evaluation.get("raw_calibration_metrics"))
    cal = as_dict(evaluation.get("calibrated_metrics"))
    raw_top2 = as_dict(evaluation.get("top2_policy_raw_detection"))
    overlap = as_dict(evaluation.get("top2_candidate_overlap"))
    t_x1 = as_dict(verdict.get("t_x1_re_eval"))

    lines = [
        "# Phase T T5-v2c — Calibration (v2a promoted)",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- v2a pilot: [`phase_t_t5_v2a_positive_residual_pilot_20260605.md`]"
        "(./phase_t_t5_v2a_positive_residual_pilot_20260605.md)",
        "- policy: [`phase_t_t5_v2a_threshold_topk_policy_20260605.md`]"
        "(./phase_t_t5_v2a_threshold_topk_policy_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **v2c verdict** | **{verdict.get('verdict', 'PENDING')}** |",
        f"| **candidate** | `{spec.get('candidate_id', CANDIDATE_ID)}` |",
        f"| **method** | {spec.get('primary_method', 'platt')} |",
        f"| **T-X1 再判定** | **{t_x1.get('verdict', 'PENDING')}** |",
        "| **T6-B** | **保留** |",
        "",
        "**要点**: 候補抽出は **detection_score_raw (top2)** を維持し、"
        "**calibrated_score** で ECE/Brier を改善する。",
        "",
        "## 1. Calibration metrics",
        "",
        "| 指標 | raw | calibrated |",
        "| --- | ---: | ---: |",
        f"| ECE | {as_float(raw_cal.get('ece')):.4f} | **{as_float(cal.get('ece')):.4f}** |",
        f"| Brier | {as_float(raw_cal.get('brier')):.4f} | {as_float(cal.get('brier')):.4f} |",
        f"| AUC delta | {as_float(raw_cal.get('delta_auc_vs_implied_norm')):+.4f} | "
        f"{as_float(cal.get('delta_auc_vs_implied_norm')):+.4f} |",
        "",
        "## 2. Top2 detection (raw score 維持)",
        "",
        f"- precision: **{as_float(raw_top2.get('precision')):.2%}** "
        f"(baseline {as_float(baseline.get('top2_precision')):.2%})",
        f"- race recall: **{as_float(raw_top2.get('race_recall')):.1%}**",
        f"- lift: **{as_float(raw_top2.get('lift_vs_base_rate')):.2f}x**",
        "",
        "## 3. Rank / overlap diagnostic",
        "",
        f"- spearman(raw, calibrated): **{as_float(evaluation.get('rank_correlation_raw_vs_calibrated')):.3f}**",
        f"- top2 Jaccard overlap: **{as_float(overlap.get('mean_jaccard_overlap')):.1%}**",
        f"- identical races: **{as_float(overlap.get('identical_race_rate')):.1%}**",
        "",
        "## 4. Gates",
        "",
        f"- ece_improved: **{verdict.get('ece_improved')}** · m4: **{verdict.get('ece_m4_pass')}**",
        f"- top2_ok: **{verdict.get('top2_detection_ok')}** · overlap_ok: **{verdict.get('top2_overlap_ok')}**",
        f"- next: {verdict.get('next_actions')}",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def run_and_save_v2c_calibration(
    *,
    oof_path: Path = DEFAULT_OOF,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    output_root: Path = DEFAULT_CALIBRATED_OOF_ROOT,
    spec: V2cSpec = DEFAULT_SPEC,
    method: CalibrationMethod = "platt",
) -> dict[str, object]:
    """v2a OOF に fold-wise Platt 校正を適用し evidence を保存する."""
    if not oof_path.is_file():
        msg = f"OOF が無い: {oof_path}"
        raise FileNotFoundError(msg)

    raw_oof = pd.read_csv(oof_path)
    if "fold_id" not in raw_oof.columns:
        msg = "fold_id 列が必要 (v2a OOF)"
        raise ValueError(msg)

    calibrated = apply_foldwise_oof_calibration(
        raw_oof,
        method=method,
        input_col=spec.calibration_input,
        target_col=spec.calibration_target,
    )
    write_calibrated_oof(calibrated, output_root=output_root)
    evaluation = evaluate_v2c_calibration(calibrated)
    v2c_verdict = evaluate_v2c_verdict(evaluation)

    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "spec": {
            "candidate_id": spec.candidate_id,
            "promoted_base_id": spec.promoted_base_id,
            "feature_set_id": spec.feature_set_id,
            "policy_id": spec.policy_id,
            "primary_method": method,
            "calibration_target": spec.calibration_target,
            "calibration_input": spec.calibration_input,
            "detection_score_col": DETECTION_SCORE_COL,
            "calibrated_score_col": CALIBRATED_SCORE_COL,
        },
        "input_oof_path": str(oof_path),
        "output_oof_root": str(output_root),
        "evaluation": evaluation,
        "v2c_verdict": v2c_verdict,
        "json_path": str(json_path),
        "forbidden": ["sealed_2026Q2_fit_tuning", "t6_b_from_calibration_only"],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_v2c_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t5_v2c_complete",
        verdict=v2c_verdict.get("verdict"),
        t_x1=as_dict(v2c_verdict.get("t_x1_re_eval")).get("verdict"),
        ece=as_dict(evaluation.get("calibrated_metrics")).get("ece"),
    )
    return artifact
