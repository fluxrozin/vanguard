"""Phase T T5 v2d — calibration drift guard (eval 窓 Platt 再 fit ablation)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.layer1_t6_i3_calibration import (
    _compute_ece,
    _popularity_band_series,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_t_t0_proxy_holdout_design import PROXY_END, PROXY_START
from vanguard.analysis.phase_t_t5_dual_metric import (
    EVAL_WINDOWS,
    M4_ECE_MAX,
    _band_auc_metrics,
    _evaluate_m_rules,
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
    TOP2_METRIC_TOLERANCE_PP,
    _apply_platt,
    _fit_platt,
    apply_foldwise_oof_calibration,
    write_calibrated_oof,
)

logger = structlog.get_logger()

APPROACH = "phase_t_t5_v2d_calibration_drift_guard_ablation"
SHOW_TOP3_CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c"
DRIFT_GUARD_CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2d_show_top3_cal_drift_guard_top2_calibrated_v2d"
FIXED_POLICY_ID = "top2_per_race"
TOP2_POLICY = PolicySpec("top2_per_race", "各レース score 上位2頭", top_k=2)
MIN_BAND_PLATT_ROWS = 150

SHOW_TOP3_ABLATION_JSON = Path("artifacts/monitoring/phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.json")
SHOW_TOP3_RAW_OOF = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3/oof_predictions_full.csv"
)
BASELINE_CALIBRATED_OOF = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c"
    "/oof_predictions_full.csv"
)

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.md")
DEFAULT_CALIBRATED_OOF_ROOT = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3_cal_drift_guard_top2_calibrated_v2c"
)

CalibrationDriftMethod = Literal["foldwise_platt", "eval_lomo_platt", "band_foldwise_platt"]
DriftGuardMode = Literal["preflight", "evaluate", "full"]

CALIBRATION_METHODS: tuple[CalibrationDriftMethod, ...] = (
    "foldwise_platt",
    "eval_lomo_platt",
    "band_foldwise_platt",
)


@dataclass(frozen=True)
class CalibrationMethodSpec:
    method_id: CalibrationDriftMethod
    label: str
    eval_only_refit: bool


METHOD_SPECS: dict[CalibrationDriftMethod, CalibrationMethodSpec] = {
    "foldwise_platt": CalibrationMethodSpec("foldwise_platt", "fold-wise Platt (v2c baseline)", False),
    "eval_lomo_platt": CalibrationMethodSpec("eval_lomo_platt", "eval 窓 leave-one-month-out Platt", True),
    "band_foldwise_platt": CalibrationMethodSpec(
        "band_foldwise_platt", "popularity-band conditional fold-wise Platt", False
    ),
}


def _eval_mask(frame: pd.DataFrame) -> pd.Series:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    mask = pd.Series(False, index=frame.index)
    for _, start, end in EVAL_WINDOWS:
        mask |= (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
    return mask


def _proxy_mask(frame: pd.DataFrame) -> pd.Series:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    return (dates >= pd.Timestamp(PROXY_START)) & (dates <= pd.Timestamp(PROXY_END))


def _monthly_ece_rows(frame: pd.DataFrame, *, score_col: str) -> list[dict[str, object]]:
    work = frame.copy()
    work["month"] = pd.to_datetime(work["race_date"], errors="coerce").dt.strftime("%Y-%m")
    rows: list[dict[str, object]] = []
    for month, group in work.groupby("month", observed=True):
        y = pd.to_numeric(group["target_win"], errors="coerce").fillna(0).astype(int)
        p = pd.to_numeric(group[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
        ece = _compute_ece(y, p)
        rows.append(
            {
                "month": str(month),
                "n": len(group),
                "ece": ece,
                "m4_pass": ece is not None and ece <= M4_ECE_MAX + 1e-9,
            }
        )
    return rows


def apply_eval_lomo_platt(
    oof: pd.DataFrame,
    *,
    input_col: str = "pred_proba",
    target_col: str = "target_win",
) -> pd.DataFrame:
    """eval 窓内のみ leave-one-month-out Platt。eval 外は fold-wise Platt。"""
    work = oof.copy()
    work[DETECTION_SCORE_COL] = pd.to_numeric(work["pred_score"], errors="coerce").fillna(0.0)
    eval_m = _eval_mask(work)
    calibrated = pd.to_numeric(work[input_col], errors="coerce").fillna(0.0).to_numpy(dtype=float).copy()

    eval_work = work.loc[eval_m].copy()
    eval_work["month"] = pd.to_datetime(eval_work["race_date"], errors="coerce").dt.strftime("%Y-%m")
    months = sorted(eval_work["month"].dropna().unique())

    for month in months:
        month_mask = eval_m & (pd.to_datetime(work["race_date"], errors="coerce").dt.strftime("%Y-%m") == month)
        train_mask = eval_m & ~month_mask
        x_train = pd.to_numeric(work.loc[train_mask, input_col], errors="coerce").fillna(0.0).to_numpy()
        y_train = pd.to_numeric(work.loc[train_mask, target_col], errors="coerce").fillna(0).astype(int).to_numpy()
        x_test = pd.to_numeric(work.loc[month_mask, input_col], errors="coerce").fillna(0.0).to_numpy()
        if len(x_train) < 100 or len(x_test) == 0:
            continue
        model = _fit_platt(x_train, y_train)
        calibrated[month_mask.to_numpy()] = _apply_platt(model, x_test)

    non_eval = work.loc[~eval_m]
    if not non_eval.empty:
        non_cal = apply_foldwise_oof_calibration(non_eval, method="platt", input_col=input_col, target_col=target_col)
        calibrated[~eval_m.to_numpy()] = pd.to_numeric(non_cal[CALIBRATED_SCORE_COL], errors="coerce").to_numpy()

    work[CALIBRATED_SCORE_COL] = calibrated
    work["pred_proba_calibrated"] = work[CALIBRATED_SCORE_COL]
    return work


def apply_band_foldwise_platt(
    oof: pd.DataFrame,
    *,
    input_col: str = "pred_proba",
    target_col: str = "target_win",
    min_band_rows: int = MIN_BAND_PLATT_ROWS,
) -> pd.DataFrame:
    """fold x popularity band 別 Platt。帯データ不足時は fold 統合 Platt に fallback。"""
    work = oof.copy()
    work["popularity_band"] = _popularity_band_series(work)
    work[DETECTION_SCORE_COL] = pd.to_numeric(work["pred_score"], errors="coerce").fillna(0.0)
    calibrated = np.full(len(work), np.nan, dtype=float)

    for fold_id in sorted(work["fold_id"].dropna().unique()):
        train_mask = work["fold_id"] != fold_id
        test_mask = work["fold_id"] == fold_id
        train_df = work[train_mask]
        test_df = work[test_mask]

        pooled_x = pd.to_numeric(train_df[input_col], errors="coerce").fillna(0.0).to_numpy()
        pooled_y = pd.to_numeric(train_df[target_col], errors="coerce").fillna(0).astype(int).to_numpy()
        pooled_model = _fit_platt(pooled_x, pooled_y) if len(pooled_x) >= 50 else None

        test_scores = np.full(len(test_df), np.nan, dtype=float)
        for band in sorted(test_df["popularity_band"].dropna().unique()):
            band_train = train_df[train_df["popularity_band"] == band]
            band_test = test_df["popularity_band"] == band
            if len(band_train) < min_band_rows:
                if pooled_model is not None:
                    x_band = pd.to_numeric(test_df.loc[band_test, input_col], errors="coerce").fillna(0.0).to_numpy()
                    test_scores[band_test.to_numpy()] = _apply_platt(pooled_model, x_band)
                continue
            x_train = pd.to_numeric(band_train[input_col], errors="coerce").fillna(0.0).to_numpy()
            y_train = pd.to_numeric(band_train[target_col], errors="coerce").fillna(0).astype(int).to_numpy()
            x_test = pd.to_numeric(test_df.loc[band_test, input_col], errors="coerce").fillna(0.0).to_numpy()
            model = _fit_platt(x_train, y_train)
            test_scores[band_test.to_numpy()] = _apply_platt(model, x_test)

        if pooled_model is not None:
            fallback_x = pd.to_numeric(test_df[input_col], errors="coerce").fillna(0.0).to_numpy()
            test_scores = np.where(np.isnan(test_scores), _apply_platt(pooled_model, fallback_x), test_scores)

        calibrated[test_mask.to_numpy()] = test_scores

    input_vals = pd.to_numeric(work[input_col], errors="coerce").fillna(0.0).to_numpy()
    work[CALIBRATED_SCORE_COL] = np.where(np.isnan(calibrated), input_vals, calibrated)
    work["pred_proba_calibrated"] = work[CALIBRATED_SCORE_COL]
    return work


def apply_calibration_method(
    raw_oof: pd.DataFrame,
    method: CalibrationDriftMethod,
) -> pd.DataFrame:
    """校正方式を raw OOF に適用する."""
    if method == "foldwise_platt":
        return apply_foldwise_oof_calibration(raw_oof, method="platt")
    if method == "eval_lomo_platt":
        return apply_eval_lomo_platt(raw_oof)
    if method == "band_foldwise_platt":
        return apply_band_foldwise_platt(raw_oof)
    msg = f"未知の校正方式: {method}"
    raise ValueError(msg)


def run_drift_guard_preflight() -> dict[str, object]:
    """drift guard ablation 事前チェック."""
    violations: list[str] = []
    if not SHOW_TOP3_RAW_OOF.is_file():
        violations.append(f"show_top3_raw_oof_missing:{SHOW_TOP3_RAW_OOF}")
    if not SHOW_TOP3_ABLATION_JSON.is_file():
        violations.append(f"show_top3_ablation_missing:{SHOW_TOP3_ABLATION_JSON}")
    else:
        payload = json.loads(SHOW_TOP3_ABLATION_JSON.read_text(encoding="utf-8"))
        verdict = as_dict(payload.get("ablation_verdict"))
        if verdict.get("verdict") != "show_top3_promoted":
            violations.append(f"show_top3_not_promoted:{verdict.get('verdict')}")
    checks = {
        "show_top3_raw_oof_present": SHOW_TOP3_RAW_OOF.is_file(),
        "show_top3_promoted": SHOW_TOP3_ABLATION_JSON.is_file(),
        "holdout_monthly_recalibration_forbidden": True,
        "eval_only_refit_allowed": True,
        "no_model_retrain": True,
    }
    return {"ok": len(violations) == 0, "violations": violations, "checks": checks}


def _load_baseline_cal_metrics() -> dict[str, object]:
    if not SHOW_TOP3_ABLATION_JSON.is_file():
        return {}
    payload = json.loads(SHOW_TOP3_ABLATION_JSON.read_text(encoding="utf-8"))
    ablation = as_dict(payload.get("ablation"))
    return as_dict(ablation.get("show_top3_calibrated_metrics"))


def evaluate_calibration_method(
    calibrated_oof: pd.DataFrame,
    *,
    method: CalibrationDriftMethod,
    baseline_metrics: dict[str, object] | None = None,
    baseline_top2: dict[str, object] | None = None,
) -> dict[str, object]:
    """単一校正方式の eval / proxy 監視指標。"""
    baseline_metrics = baseline_metrics or _load_baseline_cal_metrics()
    eval_df = _eval_slice(calibrated_oof)
    proxy_df = calibrated_oof.loc[_proxy_mask(calibrated_oof)]

    top2 = evaluate_policy(
        eval_df.assign(pred_score=eval_df[CALIBRATED_SCORE_COL]),
        TOP2_POLICY,
    )
    cal_metrics = _calibration_block(eval_df.assign(pred_proba=eval_df[CALIBRATED_SCORE_COL]))
    cal_for_auc = eval_df.assign(pred_proba=eval_df[CALIBRATED_SCORE_COL])
    m_rules = _evaluate_m_rules(cal_metrics, _band_auc_metrics(cal_for_auc))

    base_ece = as_float(baseline_metrics.get("ece"))
    base_prec = as_float(as_dict(baseline_top2 or {}).get("precision"))
    base_recall = as_float(as_dict(baseline_top2 or {}).get("race_recall"))
    ece = as_float(cal_metrics.get("ece"))
    precision = as_float(top2.get("precision"))
    race_recall = as_float(top2.get("race_recall"))

    ece_improved = ece is not None and base_ece is not None and ece < base_ece - 1e-9
    ece_ok = ece is not None and base_ece is not None and ece <= base_ece + 1e-9
    prec_ok = precision is None or base_prec is None or precision >= base_prec - 1e-9
    recall_ok = (
        race_recall is None or base_recall is None or race_recall >= base_recall - TOP2_METRIC_TOLERANCE_PP / 100.0
    )
    m_rules_ok = bool(m_rules.get("all_pass"))
    method_pass = ece_ok and prec_ok and recall_ok and m_rules_ok

    eval_monthly = _monthly_ece_rows(eval_df, score_col=CALIBRATED_SCORE_COL)
    proxy_monthly = _monthly_ece_rows(proxy_df, score_col=CALIBRATED_SCORE_COL) if not proxy_df.empty else []
    eval_m4_fail = sum(1 for r in eval_monthly if not bool(r.get("m4_pass")))
    proxy_m4_fail = sum(1 for r in proxy_monthly if not bool(r.get("m4_pass")))

    return {
        "method": method,
        "label": METHOD_SPECS[method].label,
        "eval_only_refit": METHOD_SPECS[method].eval_only_refit,
        "calibrated_metrics_eval": cal_metrics,
        "top2_policy_eval": top2,
        "m_rules_eval": m_rules,
        "eval_monthly_ece": eval_monthly,
        "proxy_monthly_ece_monitoring": proxy_monthly,
        "eval_m4_fail_months": eval_m4_fail,
        "proxy_m4_fail_months": proxy_m4_fail,
        "gates": {
            "ece_not_worse_than_baseline": ece_ok,
            "ece_improved_vs_baseline": ece_improved,
            "precision_not_degraded": prec_ok,
            "recall_not_degraded": recall_ok,
            "m_rules_pass": m_rules_ok,
            "method_pass": method_pass,
        },
        "comparison_vs_foldwise_baseline": {
            "ece_delta": (ece - base_ece) if ece is not None and base_ece is not None else None,
            "precision_delta_pp": (precision - base_prec) * 100.0 if precision and base_prec else None,
            "race_recall_delta_pp": (race_recall - base_recall) * 100.0 if race_recall and base_recall else None,
        },
    }


def _pick_best_method(results: list[dict[str, object]]) -> dict[str, object]:
    """eval ECE 最小 · gates pass を優先して最良方式を選ぶ."""
    passing = [r for r in results if bool(as_dict(r.get("gates")).get("method_pass"))]
    pool = passing if passing else results

    def _sort_key(row: dict[str, object]) -> tuple[float, float]:
        gates = as_dict(row.get("gates"))
        metrics = as_dict(row.get("calibrated_metrics_eval"))
        ece = as_float(metrics.get("ece"), default=999.0)
        improved = 0.0 if bool(gates.get("ece_improved_vs_baseline")) else 1.0
        return (improved, ece if ece is not None else 999.0)

    return min(pool, key=_sort_key)


def evaluate_drift_guard_verdict(
    *,
    results: list[dict[str, object]],
    best: dict[str, object],
    baseline_method: CalibrationDriftMethod = "foldwise_platt",
) -> dict[str, object]:
    """promoted 校正方式を決定する."""
    best_method = str(best.get("method"))
    best_gates = as_dict(best.get("gates"))
    baseline = next((r for r in results if r.get("method") == baseline_method), best)
    baseline_gates = as_dict(baseline.get("gates"))

    if (
        best_method != baseline_method
        and bool(best_gates.get("method_pass"))
        and bool(best_gates.get("ece_improved_vs_baseline"))
    ):
        promoted = DRIFT_GUARD_CANDIDATE_ID
        verdict = "drift_guard_promoted"
        next_actions = ["t6_proxy_show_top3_recheck_with_drift_guard_cal", "document_drift_guard_promotion"]
    elif bool(best_gates.get("method_pass")) and best_method == baseline_method:
        promoted = SHOW_TOP3_CANDIDATE_ID
        verdict = "show_top3_foldwise_platt_retained"
        next_actions = ["document_drift_guard_no_gain", "sealed_2026Q3_wait"]
    elif bool(best_gates.get("method_pass")):
        promoted = SHOW_TOP3_CANDIDATE_ID
        verdict = "show_top3_foldwise_platt_retained_weak_drift_guard"
        next_actions = ["document_drift_guard_marginal", "sealed_2026Q3_wait"]
    else:
        promoted = SHOW_TOP3_CANDIDATE_ID
        verdict = "show_top3_foldwise_platt_retained_drift_guard_fail"
        next_actions = ["document_drift_guard_fail", "sealed_2026Q3_wait"]

    return {
        "verdict": verdict,
        "promoted_candidate_id": promoted,
        "promoted_calibration_method": best_method,
        "baseline_method": baseline_method,
        "baseline_method_pass": bool(baseline_gates.get("method_pass")),
        "best_ece_improved": bool(best_gates.get("ece_improved_vs_baseline")),
        "next_actions": next_actions,
    }


def render_drift_guard_markdown(artifact: dict[str, object]) -> str:
    """drift guard ablation evidence Markdown."""
    verdict_block = as_dict(artifact.get("ablation_verdict"))
    results = [as_dict(r) for r in as_list(artifact.get("method_results"))]
    best = as_dict(artifact.get("best_method"))
    best_metrics = as_dict(best.get("calibrated_metrics_eval"))
    best_gates = as_dict(best.get("gates"))

    method_lines: list[str] = []
    for row in results:
        metrics = as_dict(row.get("calibrated_metrics_eval"))
        gates = as_dict(row.get("gates"))
        cmp_ = as_dict(row.get("comparison_vs_foldwise_baseline"))
        method_lines.append(
            f"| {row.get('method')} | {as_float(metrics.get('ece')):.4f} | "
            f"{as_float(cmp_.get('ece_delta')):+.4f} | {gates.get('method_pass')} | "
            f"{gates.get('ece_improved_vs_baseline')} |"
        )

    proxy_lines: list[str] = []
    for row in as_list(best.get("proxy_monthly_ece_monitoring")):
        block = as_dict(row)
        proxy_lines.append(f"| {block.get('month')} | {as_float(block.get('ece')):.4f} | {block.get('m4_pass')} |")

    return f"""# Phase T T5-v2d — Calibration Drift Guard Ablation

- generated_at: **{str(artifact.get("generated_at", ""))[:10]}**
- base model: **`{SHOW_TOP3_CANDIDATE_ID}`** (raw OOF 固定 · 再学習なし)
- show/top3 ablation:
  [`phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.md`](./phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.md)

## 0. Verdict

| 項目 | 結果 |
| --- | --- |
| **ablation verdict** | **{verdict_block.get("verdict", "PENDING")}** |
| **promoted calibration** | **`{verdict_block.get("promoted_calibration_method", "")}`** |
| **promoted candidate** | `{verdict_block.get("promoted_candidate_id", "")}` |
| **scope** | eval 窓 Platt 再 fit のみ · proxy 月次再校正禁止 |

**要点**: show/top3 raw OOF に対し、校正レイヤだけを ablation する。
proxy 月次 ECE は**監視のみ** (holdout 適応禁止)。

## 1. 校正方式比較 (eval 結合)

| method | ECE | ΔECE vs baseline | pass | ECE改善 |
| --- | ---: | ---: | --- | --- |
{chr(10).join(method_lines) if method_lines else "| — | — | — | — | — |"}

**best method**: `{best.get("method")}` · ECE **{as_float(best_metrics.get("ece")):.4f}**

## 2. proxy 月次 ECE 監視 (best · 参考のみ)

| 月 | ECE | M4 |
| --- | ---: | --- |
{chr(10).join(proxy_lines) if proxy_lines else "| — | — | — |"}

## 3. Gates (best)

- method_pass: **{best_gates.get("method_pass")}**
- ece_improved: **{best_gates.get("ece_improved_vs_baseline")}**
- m_rules_pass: **{best_gates.get("m_rules_pass")}**

## 4. Next

- next: {verdict_block.get("next_actions")}

JSON 正本: `{artifact.get("json_path")}`
"""


def run_phase_t_t5_v2d_calibration_drift_guard_ablation(
    *,
    mode: DriftGuardMode = "full",
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    calibrated_oof_root: Path = DEFAULT_CALIBRATED_OOF_ROOT,
) -> dict[str, object]:
    """drift guard preflight → 校正 ablation → evidence 出力."""
    preflight = run_drift_guard_preflight()
    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "base_candidate_id": SHOW_TOP3_CANDIDATE_ID,
        "drift_guard_candidate_id": DRIFT_GUARD_CANDIDATE_ID,
        "raw_oof_path": str(SHOW_TOP3_RAW_OOF),
        "baseline_calibrated_oof_path": str(BASELINE_CALIBRATED_OOF),
        "methods": list(CALIBRATION_METHODS),
        "preflight": preflight,
        "json_path": str(json_path),
        "forbidden": [
            "proxy_monthly_recalibration_on_holdout",
            "holdout_adaptation",
            "model_retrain",
            "production_toml_change",
        ],
    }

    if not preflight["ok"]:
        artifact["ablation_status"] = "PREFLIGHT_NG"
        artifact["ablation_verdict"] = {"verdict": "preflight_ng"}
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_drift_guard_markdown(artifact), encoding="utf-8")
        return artifact

    if mode in ("evaluate", "full"):
        raw_oof = pd.read_csv(SHOW_TOP3_RAW_OOF)
        baseline_payload = json.loads(SHOW_TOP3_ABLATION_JSON.read_text(encoding="utf-8"))
        ablation = as_dict(baseline_payload.get("ablation"))
        baseline_metrics = as_dict(ablation.get("show_top3_calibrated_metrics"))
        baseline_top2 = as_dict(ablation.get("show_top3_top2_policy"))

        results: list[dict[str, object]] = []
        calibrated_by_method: dict[str, pd.DataFrame] = {}
        for method in CALIBRATION_METHODS:
            logger.info("phase_t_t5_drift_guard_method_start", method=method)
            cal_oof = apply_calibration_method(raw_oof, method)
            calibrated_by_method[method] = cal_oof
            results.append(
                evaluate_calibration_method(
                    cal_oof,
                    method=method,
                    baseline_metrics=baseline_metrics,
                    baseline_top2=baseline_top2,
                )
            )

        best = _pick_best_method(results)
        verdict = evaluate_drift_guard_verdict(results=results, best=best)
        best_method = str(best.get("method"))
        write_calibrated_oof(calibrated_by_method[best_method], output_root=calibrated_oof_root)

        artifact["method_results"] = results
        artifact["best_method"] = best
        artifact["ablation_verdict"] = verdict
        artifact["calibrated_oof_root"] = str(calibrated_oof_root)
        artifact["ablation_status"] = "COMPLETE"
    elif mode == "preflight":
        artifact["ablation_status"] = "PREFLIGHT_OK"

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_drift_guard_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t5_drift_guard_complete",
        mode=mode,
        status=artifact.get("ablation_status"),
        verdict=as_dict(artifact.get("ablation_verdict")).get("verdict"),
        best_method=as_dict(artifact.get("best_method")).get("method"),
    )
    return artifact
