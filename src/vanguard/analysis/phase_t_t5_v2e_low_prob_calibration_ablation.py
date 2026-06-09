"""Phase T T5 v2e — 低確率帯のみの局所校正 (detection_score_raw 維持 · v2c 上乗せ)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
import structlog
from sklearn.calibration import calibration_curve

from vanguard.analysis.layer1_t6_i3_calibration import (
    BAND_SCALE_CLIP,
    _apply_band_scales,
    _compute_ece,
    _fit_band_scales,
    _odds_band_series,
    _popularity_band_series,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN, PRE_RACE_POPULARITY_T6_COLUMN
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_t5_dual_metric import EVAL_WINDOWS, _band_auc_metrics, _evaluate_m_rules
from vanguard.analysis.phase_t_t5_v2a_threshold_topk_policy import PolicySpec, evaluate_policy
from vanguard.analysis.phase_t_t5_v2c_calibration import (
    CALIBRATED_SCORE_COL,
    DETECTION_SCORE_COL,
    TOP2_METRIC_TOLERANCE_PP,
    apply_foldwise_oof_calibration,
    write_calibrated_oof,
)
from vanguard.analysis.phase_t_t6_q_asset_reconnect import PRESET_KEY_STANDARD
from vanguard.analysis.pro_preset_quint_backtest_review import build_pro_quint_backtest_review_artifact
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig

PRESET_KEY_CONSERVATIVE = "conservative"

logger = structlog.get_logger()

APPROACH = "phase_t_t5_v2e_low_prob_calibration_ablation"
SHOW_TOP3_CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c"
V2E_CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2d_show_top3_low_prob_cal_v2e"
FIXED_POLICY_ID = "top2_per_race"
TOP2_POLICY = PolicySpec("top2_per_race", "各レース score 上位2頭", top_k=2)

SHOW_TOP3_RAW_OOF = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3/oof_predictions_full.csv"
)
BASELINE_CALIBRATED_OOF = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c"
    "/oof_predictions_full.csv"
)

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t5_v2e_low_prob_calibration_ablation_20260609.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t5_v2e_low_prob_calibration_ablation_20260609.md")
DEFAULT_CALIBRATED_OOF_ROOT = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3_low_prob_cal_v2e"
)
DEFAULT_BT_JSON = Path("artifacts/monitoring/phase_t_t5_v2e_pro_quint_bt_eval_20260609.json")

LOW_PROB_THRESHOLD = 0.04
MIN_LOW_PROB_ROWS = 80
CALIBRATION_BIN_COUNT = 5
LOW_BIN_INDICES = (1, 2)
ROI_TOLERANCE_RATIO = 0.02
"""pro_quint ROI (比率) の許容低下幅 — 0.02 = 回収率 2 ポイント."""


def _with_market_band_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """odds_band / popularity_band 用に t6 契約列を補完する."""
    if PRE_RACE_ODDS_T6_COLUMN in frame.columns and PRE_RACE_POPULARITY_T6_COLUMN in frame.columns:
        return frame
    work = frame.copy()
    if PRE_RACE_ODDS_T6_COLUMN not in work.columns and "odds" in work.columns:
        work[PRE_RACE_ODDS_T6_COLUMN] = pd.to_numeric(work["odds"], errors="coerce")
    if PRE_RACE_POPULARITY_T6_COLUMN not in work.columns and "popularity" in work.columns:
        work[PRE_RACE_POPULARITY_T6_COLUMN] = pd.to_numeric(work["popularity"], errors="coerce")
    return work


def _optional_float(value: object) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).strip())
    except ValueError:
        return None


LowProbCalibMethod = Literal[
    "v2c_foldwise_platt",
    "low_prob_global_scale",
    "low_prob_quantile_bin12_scale",
    "low_prob_odds_band_scale",
    "low_prob_popularity_band_scale",
]
LowProbMode = Literal["preflight", "evaluate", "full"]

CALIBRATION_METHODS: tuple[LowProbCalibMethod, ...] = (
    "v2c_foldwise_platt",
    "low_prob_global_scale",
    "low_prob_quantile_bin12_scale",
    "low_prob_odds_band_scale",
    "low_prob_popularity_band_scale",
)


@dataclass(frozen=True)
class LowProbMethodSpec:
    method_id: LowProbCalibMethod
    label: str


METHOD_SPECS: dict[LowProbCalibMethod, LowProbMethodSpec] = {
    "v2c_foldwise_platt": LowProbMethodSpec("v2c_foldwise_platt", "v2c fold-wise Platt (baseline)"),
    "low_prob_global_scale": LowProbMethodSpec("low_prob_global_scale", "低確率帯のみ global scale"),
    "low_prob_quantile_bin12_scale": LowProbMethodSpec("low_prob_quantile_bin12_scale", "quantile bin 1-2 のみ scale"),
    "low_prob_odds_band_scale": LowProbMethodSpec("low_prob_odds_band_scale", "低確率 x odds_band scale"),
    "low_prob_popularity_band_scale": LowProbMethodSpec(
        "low_prob_popularity_band_scale", "低確率 x popularity_band scale"
    ),
}


def _eval_slice(frame: pd.DataFrame) -> pd.DataFrame:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    mask = pd.Series(False, index=frame.index)
    for _, start, end in EVAL_WINDOWS:
        mask |= (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
    return frame.loc[mask]


def _clip_proba(values: np.ndarray) -> np.ndarray:
    return np.clip(values, 1e-6, 1.0 - 1e-6)


def _low_prob_mask(proba: np.ndarray, threshold: float = LOW_PROB_THRESHOLD) -> np.ndarray:
    return proba < threshold


def _fit_global_low_prob_scale(
    proba: np.ndarray,
    y: np.ndarray,
    *,
    threshold: float = LOW_PROB_THRESHOLD,
    min_rows: int = MIN_LOW_PROB_ROWS,
) -> float:
    mask = _low_prob_mask(proba, threshold)
    if int(mask.sum()) < min_rows:
        return 1.0
    mean_p = float(proba[mask].mean())
    actual = float(y[mask].mean())
    if mean_p <= 1e-9:
        return 1.0
    return float(np.clip(actual / mean_p, *BAND_SCALE_CLIP))


def _fit_quantile_bin12_scale(
    proba: np.ndarray,
    y: np.ndarray,
    *,
    n_bins: int = CALIBRATION_BIN_COUNT,
    min_rows: int = MIN_LOW_PROB_ROWS,
) -> tuple[np.ndarray, np.ndarray]:
    """train 上の quantile 境界と bin1-2 用 scale を返す."""
    if len(proba) < n_bins * 10:
        return np.array([0.0, 1.0]), np.array([1.0])
    _, bin_edges = np.histogram(proba, bins=n_bins)
    edges = _clip_proba(bin_edges.astype(float))
    if edges[0] > 0.0:
        edges[0] = 0.0
    edges[-1] = 1.0
    bin_idx = np.digitize(proba, edges[1:-1], right=True) + 1
    scales = np.ones(n_bins, dtype=float)
    for b in LOW_BIN_INDICES:
        mask = bin_idx == b
        if int(mask.sum()) < min_rows // 2:
            continue
        mean_p = float(proba[mask].mean())
        actual = float(y[mask].mean())
        if mean_p > 1e-9:
            scales[b - 1] = float(np.clip(actual / mean_p, *BAND_SCALE_CLIP))
    return edges, scales


def _apply_quantile_bin_scales(
    proba: np.ndarray,
    edges: np.ndarray,
    scales: np.ndarray,
    *,
    low_bin_indices: tuple[int, ...] = LOW_BIN_INDICES,
) -> np.ndarray:
    out = proba.copy()
    bin_idx = np.digitize(proba, edges[1:-1], right=True) + 1
    for b in low_bin_indices:
        mask = bin_idx == b
        if mask.any():
            out[mask] = _clip_proba(out[mask] * scales[b - 1])
    return out


def apply_low_prob_local_correction(
    raw_oof: pd.DataFrame,
    method: LowProbCalibMethod,
    *,
    low_prob_threshold: float = LOW_PROB_THRESHOLD,
) -> pd.DataFrame:
    """raw OOF に v2c Platt + 低確率帯のみの事後補正を適用する."""
    base = apply_foldwise_oof_calibration(raw_oof, method="platt")
    if method == "v2c_foldwise_platt":
        return base

    work = base.copy()
    calibrated = pd.to_numeric(work[CALIBRATED_SCORE_COL], errors="coerce").fillna(0.0).to_numpy(dtype=float, copy=True)

    for fold_id in sorted(work["fold_id"].dropna().unique()):
        train_mask = work["fold_id"] != fold_id
        test_mask = work["fold_id"] == fold_id
        train_cal = pd.to_numeric(work.loc[train_mask, CALIBRATED_SCORE_COL], errors="coerce").fillna(0.0).to_numpy()
        train_y = pd.to_numeric(work.loc[train_mask, "target_win"], errors="coerce").fillna(0).astype(int).to_numpy()
        test_cal = pd.to_numeric(work.loc[test_mask, CALIBRATED_SCORE_COL], errors="coerce").fillna(0.0).to_numpy()
        test_idx = np.flatnonzero(np.asarray(test_mask, dtype=bool))

        if method == "low_prob_global_scale":
            scale = _fit_global_low_prob_scale(train_cal, train_y, threshold=low_prob_threshold)
            low_test = _low_prob_mask(test_cal, low_prob_threshold)
            adjusted = test_cal.copy()
            adjusted[low_test] = _clip_proba(test_cal[low_test] * scale)
            calibrated[test_idx] = adjusted

        elif method == "low_prob_quantile_bin12_scale":
            edges, scales = _fit_quantile_bin12_scale(train_cal, train_y)
            adjusted = _apply_quantile_bin_scales(test_cal, edges, scales)
            calibrated[test_idx] = adjusted

        elif method == "low_prob_odds_band_scale":
            train_df = _with_market_band_columns(work.loc[train_mask])
            test_df = _with_market_band_columns(work.loc[test_mask])
            odds_bands_train = _odds_band_series(train_df)
            low_train = _low_prob_mask(train_cal, low_prob_threshold)
            scales = _fit_band_scales(
                train_cal[low_train],
                odds_bands_train[low_train],
                train_y[low_train],
                min_count=30,
            )
            odds_bands_test = _odds_band_series(test_df)
            low_test = _low_prob_mask(test_cal, low_prob_threshold)
            adjusted = test_cal.copy()
            if low_test.any():
                scaled = _apply_band_scales(test_cal[low_test], odds_bands_test[low_test], scales)
                adjusted[low_test] = scaled
            calibrated[test_idx] = adjusted

        elif method == "low_prob_popularity_band_scale":
            train_df = _with_market_band_columns(work.loc[train_mask])
            test_df = _with_market_band_columns(work.loc[test_mask])
            pop_bands_train = _popularity_band_series(train_df)
            low_train = _low_prob_mask(train_cal, low_prob_threshold)
            scales = _fit_band_scales(
                train_cal[low_train],
                pop_bands_train[low_train],
                train_y[low_train],
                min_count=30,
            )
            pop_bands_test = _popularity_band_series(test_df)
            low_test = _low_prob_mask(test_cal, low_prob_threshold)
            adjusted = test_cal.copy()
            if low_test.any():
                scaled = _apply_band_scales(test_cal[low_test], pop_bands_test[low_test], scales)
                adjusted[low_test] = scaled
            calibrated[test_idx] = adjusted
        else:
            msg = f"未知の校正方式: {method}"
            raise ValueError(msg)

    work[CALIBRATED_SCORE_COL] = calibrated
    work["pred_proba_calibrated"] = work[CALIBRATED_SCORE_COL]
    return work


def _quantile_bin_table(
    frame: pd.DataFrame,
    *,
    score_col: str,
    n_bins: int = CALIBRATION_BIN_COUNT,
) -> list[dict[str, object]]:
    y = pd.to_numeric(frame["target_win"], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(frame[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    if y.nunique() < 2 or len(p) < n_bins * 5:
        return []
    fraction_pos, mean_pred = calibration_curve(y, p, n_bins=n_bins, strategy="quantile")
    rows: list[dict[str, object]] = []
    for idx, (actual, pred) in enumerate(zip(fraction_pos, mean_pred, strict=True), start=1):
        rows.append(
            {
                "bin": idx,
                "mean_pred_pct": round(float(pred) * 100.0, 2),
                "actual_pct": round(float(actual) * 100.0, 2),
                "gap_pt": round((float(actual) - float(pred)) * 100.0, 2),
            }
        )
    return rows


def _low_bin_mean_gap_pt(bin_rows: list[dict[str, object]]) -> float | None:
    gaps = [as_float(r.get("gap_pt")) for r in bin_rows if r.get("bin") in LOW_BIN_INDICES]
    valid = [g for g in gaps if g is not None]
    if not valid:
        return None
    return float(np.mean([abs(g) for g in valid]))


def _calibration_block(frame: pd.DataFrame, *, score_col: str) -> dict[str, object]:
    y = pd.to_numeric(frame["target_win"], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(frame[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    implied = pd.to_numeric(frame["implied_prob_norm"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    from vanguard.analysis.layer1_t6_i3_calibration import _safe_roc_auc

    auc = _safe_roc_auc(y, p)
    auc_implied = _safe_roc_auc(y, implied)
    from sklearn.metrics import brier_score_loss

    bin_rows = _quantile_bin_table(frame, score_col=score_col)
    return {
        "auc": auc,
        "auc_implied_norm": auc_implied,
        "delta_auc_vs_implied_norm": (auc - auc_implied) if auc is not None and auc_implied is not None else None,
        "brier": float(brier_score_loss(y, p)),
        "ece": _compute_ece(y, p),
        "low_bin_mean_abs_gap_pt": _low_bin_mean_gap_pt(bin_rows),
        "quantile_bins": bin_rows,
        "n_rows": len(frame),
    }


def evaluate_low_prob_method(
    calibrated_oof: pd.DataFrame,
    *,
    method: LowProbCalibMethod,
    baseline_metrics: dict[str, object] | None = None,
    baseline_top2: dict[str, object] | None = None,
) -> dict[str, object]:
    """detection_score_raw で top2 · calibrated で校正指標を評価する."""
    eval_df = _eval_slice(calibrated_oof)
    top2 = evaluate_policy(
        eval_df.assign(pred_score=eval_df[DETECTION_SCORE_COL]),
        TOP2_POLICY,
    )
    cal_metrics = _calibration_block(eval_df, score_col=CALIBRATED_SCORE_COL)
    cal_for_auc = eval_df.assign(pred_proba=eval_df[CALIBRATED_SCORE_COL])
    m_rules = _evaluate_m_rules(cal_metrics, _band_auc_metrics(cal_for_auc))

    base_metrics_dict = as_dict(baseline_metrics or {})
    base_top2_dict = as_dict(baseline_top2 or {})
    base_ece = _optional_float(base_metrics_dict.get("ece"))
    base_low_gap = _optional_float(base_metrics_dict.get("low_bin_mean_abs_gap_pt"))
    base_prec = _optional_float(base_top2_dict.get("precision"))
    base_recall = _optional_float(base_top2_dict.get("race_recall"))

    ece = _optional_float(cal_metrics.get("ece"))
    low_gap = _optional_float(cal_metrics.get("low_bin_mean_abs_gap_pt"))
    precision = _optional_float(top2.get("precision"))
    race_recall = _optional_float(top2.get("race_recall"))

    ece_improved = ece is not None and base_ece is not None and ece < base_ece - 1e-9
    low_bin_improved = low_gap is not None and base_low_gap is not None and low_gap < base_low_gap - 1e-9
    ece_ok = base_ece is None or (ece is not None and ece <= base_ece + 1e-9)
    prec_ok = base_prec is None or precision is None or precision >= base_prec - 1e-9
    recall_ok = (
        base_recall is None or race_recall is None or race_recall >= base_recall - TOP2_METRIC_TOLERANCE_PP / 100.0
    )
    m_rules_ok = bool(m_rules.get("all_pass"))
    method_pass = ece_ok and prec_ok and recall_ok and m_rules_ok

    detection_identical = True
    if DETECTION_SCORE_COL in calibrated_oof.columns and "pred_score" in calibrated_oof.columns:
        det = pd.to_numeric(calibrated_oof[DETECTION_SCORE_COL], errors="coerce")
        raw = pd.to_numeric(calibrated_oof["pred_score"], errors="coerce")
        detection_identical = bool(np.allclose(det.fillna(0), raw.fillna(0), rtol=0, atol=1e-9))

    return {
        "method": method,
        "label": METHOD_SPECS[method].label,
        "calibrated_metrics_eval": cal_metrics,
        "top2_policy_eval": top2,
        "m_rules_eval": m_rules,
        "detection_score_preserved": detection_identical,
        "gates": {
            "ece_not_worse_than_baseline": ece_ok,
            "ece_improved_vs_baseline": ece_improved,
            "low_bin_gap_improved": low_bin_improved,
            "precision_not_degraded": prec_ok,
            "recall_not_degraded": recall_ok,
            "m_rules_pass": m_rules_ok,
            "method_pass": method_pass,
        },
        "comparison_vs_baseline": {
            "ece_delta": (ece - base_ece) if ece is not None and base_ece is not None else None,
            "low_bin_gap_delta_pt": (
                (low_gap - base_low_gap) if low_gap is not None and base_low_gap is not None else None
            ),
        },
    }


def _prepare_pro_quint_oof(oof: pd.DataFrame) -> pd.DataFrame:
    work = oof.copy()
    work["pred_proba"] = pd.to_numeric(work[CALIBRATED_SCORE_COL], errors="coerce").clip(1e-6, 1.0 - 1e-6)
    if "pred_score" in work.columns:
        work["pred_score"] = pd.to_numeric(work["pred_score"], errors="coerce")
    return work


def _run_eval_pro_quint_bt(oof: pd.DataFrame, *, label: str, output_path: Path) -> dict[str, object]:
    prepared = _prepare_pro_quint_oof(oof)
    window_paths = write_calibrated_oof(prepared, output_root=Path(f"artifacts/baseline_phase_t/t6_v2e_{label}"))
    supplements = resolve_settlement_supplements(
        window_to_path=window_paths,
        settlement_dir=Path(f"artifacts/settlement_supplements/t6_v2e_{label}"),
        export_missing=True,
    )
    cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
    artifact = build_pro_quint_backtest_review_artifact(
        window_to_path=window_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=cfg,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    presets: dict[str, float | None] = {}
    lt = as_dict(artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        key = str(block.get("key", ""))
        roi = block.get("roi")
        presets[key] = float(roi) if isinstance(roi, (int, float)) else None
    return {
        "output_path": str(output_path),
        "standard_roi": presets.get(PRESET_KEY_STANDARD),
        "conservative_roi": presets.get(PRESET_KEY_CONSERVATIVE),
        "presets": presets,
    }


def _pick_best_method(results: list[dict[str, object]]) -> dict[str, object]:
    passing = [r for r in results if bool(as_dict(r.get("gates")).get("method_pass"))]
    pool = passing if passing else results

    def _sort_key(row: dict[str, object]) -> tuple[float, float, float]:
        gates = as_dict(row.get("gates"))
        metrics = as_dict(row.get("calibrated_metrics_eval"))
        low_gap = as_float(metrics.get("low_bin_mean_abs_gap_pt"), default=999.0)
        ece = as_float(metrics.get("ece"), default=999.0)
        improved = 0.0 if bool(gates.get("low_bin_gap_improved")) else 1.0
        return (improved, low_gap if low_gap is not None else 999.0, ece if ece is not None else 999.0)

    return min(pool, key=_sort_key)


def evaluate_v2e_verdict(
    *,
    results: list[dict[str, object]],
    best: dict[str, object],
    bt_by_method: dict[str, dict[str, object]],
    baseline_method: LowProbCalibMethod = "v2c_foldwise_platt",
) -> dict[str, object]:
    """v2e promoted 判定."""
    best_method = str(best.get("method"))
    best_gates = as_dict(best.get("gates"))
    baseline_bt = as_dict(bt_by_method.get(baseline_method))
    best_bt = as_dict(bt_by_method.get(best_method))

    base_std = _optional_float(baseline_bt.get("standard_roi"))
    best_std = _optional_float(best_bt.get("standard_roi"))
    base_cons = _optional_float(baseline_bt.get("conservative_roi"))
    best_cons = _optional_float(best_bt.get("conservative_roi"))

    roi_data_available = (
        best_method in bt_by_method
        and baseline_method in bt_by_method
        and best_std is not None
        and base_std is not None
    )
    std_ok = not roi_data_available or best_method == baseline_method or best_std >= base_std - ROI_TOLERANCE_RATIO
    cons_ok = (
        not roi_data_available
        or best_method == baseline_method
        or (best_cons is not None and base_cons is not None and best_cons >= base_cons - ROI_TOLERANCE_RATIO)
    )
    roi_ok = roi_data_available and std_ok and cons_ok

    if (
        best_method != baseline_method
        and bool(best_gates.get("method_pass"))
        and bool(best_gates.get("low_bin_gap_improved"))
        and roi_ok
    ):
        verdict = "v2e_promoted"
        promoted_id = V2E_CANDIDATE_ID
        next_actions = ["document_v2e_promotion", "optional_proxy_recheck"]
    elif bool(best_gates.get("method_pass")) and best_method == baseline_method:
        verdict = "v2c_baseline_retained"
        promoted_id = SHOW_TOP3_CANDIDATE_ID
        next_actions = ["document_v2e_no_gain"]
    else:
        verdict = "v2c_baseline_retained_v2e_fail"
        promoted_id = SHOW_TOP3_CANDIDATE_ID
        next_actions = ["document_v2e_fail"]

    return {
        "verdict": verdict,
        "promoted_candidate_id": promoted_id,
        "promoted_calibration_method": best_method,
        "baseline_method": baseline_method,
        "roi_gate_pass": roi_ok,
        "standard_roi_delta_pp": (best_std - base_std) if best_std is not None and base_std is not None else None,
        "conservative_roi_delta_pp": (
            (best_cons - base_cons) if best_cons is not None and base_cons is not None else None
        ),
        "next_actions": next_actions,
    }


def run_v2e_preflight() -> dict[str, object]:
    violations: list[str] = []
    if not SHOW_TOP3_RAW_OOF.is_file():
        violations.append(f"show_top3_raw_oof_missing:{SHOW_TOP3_RAW_OOF}")
    return {
        "ok": len(violations) == 0,
        "violations": violations,
        "checks": {"show_top3_raw_oof_present": SHOW_TOP3_RAW_OOF.is_file()},
    }


def render_v2e_markdown(artifact: dict[str, object]) -> str:
    verdict_block = as_dict(artifact.get("ablation_verdict"))
    results = [as_dict(r) for r in as_list(artifact.get("method_results"))]
    best = as_dict(artifact.get("best_method"))
    best_metrics = as_dict(best.get("calibrated_metrics_eval"))
    best_gates = as_dict(best.get("gates"))
    bt_map = as_dict(artifact.get("pro_quint_bt_by_method"))

    method_lines: list[str] = []
    for row in results:
        metrics = as_dict(row.get("calibrated_metrics_eval"))
        gates = as_dict(row.get("gates"))
        cmp_ = as_dict(row.get("comparison_vs_baseline"))
        bt = as_dict(bt_map.get(str(row.get("method"))))
        method_lines.append(
            f"| {row.get('method')} | {as_float(metrics.get('ece')):.4f} | "
            f"{as_float(metrics.get('low_bin_mean_abs_gap_pt')):.2f} | "
            f"{as_float(cmp_.get('low_bin_gap_delta_pt')):+.2f} | "
            f"{as_float(bt.get('standard_roi')) * 100.0:.1f}% | "
            f"{as_float(bt.get('conservative_roi')) * 100.0:.1f}% | {gates.get('method_pass')} |"
        )

    return f"""# Phase T T5-v2e — 低確率帯局所校正 Ablation

- generated_at: **{str(artifact.get("generated_at", ""))[:10]}**
- base raw OOF: **`{SHOW_TOP3_CANDIDATE_ID}`** の raw 系
- 方針: **detection_score_raw 維持** · v2c Platt 上に低確率帯のみ補正

## 0. Verdict

| 項目 | 結果 |
| --- | --- |
| **verdict** | **{verdict_block.get("verdict", "PENDING")}** |
| **promoted method** | **`{verdict_block.get("promoted_calibration_method", "")}`** |
| **promoted candidate** | `{verdict_block.get("promoted_candidate_id", "")}` |
| **ROI gate** | {verdict_block.get("roi_gate_pass")} |

## 1. 方式比較 (eval)

| method | ECE | low_bin gap pt | Δlow_bin | std ROI | cons ROI | pass |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
{chr(10).join(method_lines) if method_lines else "| — | — | — | — | — | — | — |"}

**best**: `{best.get("method")}` · ECE **{as_float(best_metrics.get("ece")):.4f}**
· low_bin **{as_float(best_metrics.get("low_bin_mean_abs_gap_pt")):.2f} pt**

## 2. Gates (best)

- method_pass: **{best_gates.get("method_pass")}**
- low_bin improved: **{best_gates.get("low_bin_gap_improved")}**
- detection preserved: **{best.get("detection_score_preserved")}**

## 3. Next

- next: {verdict_block.get("next_actions")}

JSON 正本: `{artifact.get("json_path")}`
"""


def run_phase_t_t5_v2e_low_prob_calibration_ablation(
    *,
    mode: LowProbMode = "full",
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    calibrated_oof_root: Path = DEFAULT_CALIBRATED_OOF_ROOT,
    bt_json_path: Path = DEFAULT_BT_JSON,
) -> dict[str, object]:
    """v2e 低確率帯局所校正 ablation."""
    preflight = run_v2e_preflight()
    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "base_candidate_id": SHOW_TOP3_CANDIDATE_ID,
        "v2e_candidate_id": V2E_CANDIDATE_ID,
        "raw_oof_path": str(SHOW_TOP3_RAW_OOF),
        "low_prob_threshold": LOW_PROB_THRESHOLD,
        "methods": list(CALIBRATION_METHODS),
        "preflight": preflight,
        "json_path": str(json_path),
        "forbidden": ["model_retrain", "holdout_adaptation", "production_toml_change"],
    }

    if not preflight["ok"]:
        artifact["ablation_status"] = "PREFLIGHT_NG"
        artifact["ablation_verdict"] = {"verdict": "preflight_ng"}
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_v2e_markdown(artifact), encoding="utf-8")
        return artifact

    if mode in ("evaluate", "full"):
        raw_oof = pd.read_csv(SHOW_TOP3_RAW_OOF)
        results: list[dict[str, object]] = []
        calibrated_by_method: dict[str, pd.DataFrame] = {}
        bt_by_method: dict[str, dict[str, object]] = {}

        for method in CALIBRATION_METHODS:
            logger.info("phase_t_v2e_method_start", method=method)
            cal_oof = apply_low_prob_local_correction(raw_oof, method)
            calibrated_by_method[method] = cal_oof
            if method == "v2c_foldwise_platt":
                baseline_result = evaluate_low_prob_method(cal_oof, method=method)
                baseline_metrics = as_dict(baseline_result.get("calibrated_metrics_eval"))
                baseline_top2 = as_dict(baseline_result.get("top2_policy_eval"))
                results.append(baseline_result)
            else:
                results.append(
                    evaluate_low_prob_method(
                        cal_oof,
                        method=method,
                        baseline_metrics=baseline_metrics,
                        baseline_top2=baseline_top2,
                    )
                )

        best = _pick_best_method(results)
        bt_candidates: set[str] = {str(best.get("method")), "v2c_foldwise_platt"}
        for row in results:
            gates = as_dict(row.get("gates"))
            if bool(gates.get("low_bin_gap_improved")) and bool(gates.get("method_pass")):
                bt_candidates.add(str(row.get("method")))

        if mode == "full":
            for method in sorted(bt_candidates):
                if method not in calibrated_by_method:
                    continue
                logger.info("phase_t_v2e_pro_quint_bt_start", method=method)
                bt_path = bt_json_path.parent / f"phase_t_t5_v2e_pro_quint_bt_{method}_20260609.json"
                bt_by_method[method] = _run_eval_pro_quint_bt(
                    calibrated_by_method[method],
                    label=method,
                    output_path=bt_path,
                )
        else:
            artifact["pro_quint_bt_skipped"] = True
            artifact["pro_quint_bt_candidates"] = sorted(bt_candidates)
        verdict = evaluate_v2e_verdict(results=results, best=best, bt_by_method=bt_by_method)
        best_method = str(best.get("method"))
        write_calibrated_oof(calibrated_by_method[best_method], output_root=calibrated_oof_root)

        artifact["method_results"] = results
        artifact["best_method"] = best
        artifact["pro_quint_bt_by_method"] = bt_by_method
        artifact["ablation_verdict"] = verdict
        artifact["calibrated_oof_root"] = str(calibrated_oof_root)
        artifact["ablation_status"] = "COMPLETE"
    elif mode == "preflight":
        artifact["ablation_status"] = "PREFLIGHT_OK"

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_v2e_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_v2e_complete",
        mode=mode,
        status=artifact.get("ablation_status"),
        verdict=as_dict(artifact.get("ablation_verdict")).get("verdict"),
        best_method=as_dict(artifact.get("best_method")).get("method"),
    )
    return artifact
