"""Phase I3: Layer1 calibration 診断 (raw vs calibrated pred_proba)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss, log_loss

from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.standard_v3_backtest_review import _compute_ece_from_calibration_bins

APPROACH = "layer1_t6_calibration"
APPROACH_VERSION = "layer1_t6_calibration_v1"

CALIBRATION_BIN_COUNT = 5


def _safe_log_loss(y: pd.Series, p: pd.Series) -> float:
    y_int = y.astype(int)
    p_clip = p.clip(1e-6, 1.0 - 1e-6)
    return float(log_loss(y_int, p_clip))


def analyze_calibration_from_predictions(
    predictions: pd.DataFrame,
    *,
    raw_col: str = "pred_proba_raw",
    calibrated_col: str = "pred_proba",
    target_col: str = "target_win",
) -> dict[str, object]:
    """WF predictions.csv から raw / calibrated の calibration 指標を比較する."""
    if target_col not in predictions.columns:
        return {"available": False, "reason": "missing_target"}
    y = pd.to_numeric(predictions[target_col], errors="coerce").fillna(0).astype(int)
    blocks: dict[str, object] = {}
    for label, col in (("raw", raw_col), ("calibrated", calibrated_col)):
        if col not in predictions.columns:
            blocks[label] = {"available": False, "reason": f"missing {col}"}
            continue
        p = pd.to_numeric(predictions[col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
        cal_bins: list[dict[str, object]] = []
        if y.nunique() >= 2 and len(p) >= CALIBRATION_BIN_COUNT * 5:
            fraction_pos, mean_pred = calibration_curve(
                y,
                p,
                n_bins=CALIBRATION_BIN_COUNT,
                strategy="quantile",
            )
            for idx, (actual, predicted) in enumerate(zip(fraction_pos, mean_pred, strict=True), start=1):
                cal_bins.append(
                    {
                        "bin": idx,
                        "mean_pred": float(predicted),
                        "actual_rate": float(actual),
                    }
                )
        ece = _compute_ece_from_calibration_bins(cal_bins)
        blocks[label] = {
            "available": True,
            "n_rows": len(predictions),
            "log_loss": _safe_log_loss(y, p),
            "brier_score": float(brier_score_loss(y, p)),
            "ece": ece,
            "calibration_bins": cal_bins,
        }
    raw_block = as_dict(blocks.get("raw"))
    cal_block = as_dict(blocks.get("calibrated"))
    delta: dict[str, object] = {"available": False}
    if raw_block.get("available") and cal_block.get("available"):
        raw_ece_obj = as_dict(raw_block.get("ece")).get("ece")
        cal_ece_obj = as_dict(cal_block.get("ece")).get("ece")
        delta = {
            "available": True,
            "log_loss": float(as_float(cal_block.get("log_loss"))) - float(as_float(raw_block.get("log_loss"))),
            "brier_score": float(as_float(cal_block.get("brier_score")))
            - float(as_float(raw_block.get("brier_score"))),
            "ece": float(cal_ece_obj) - float(raw_ece_obj)
            if isinstance(raw_ece_obj, (int, float)) and isinstance(cal_ece_obj, (int, float))
            else None,
        }
    return {
        "available": True,
        "raw": raw_block,
        "calibrated": cal_block,
        "delta_calibrated_minus_raw": delta,
        "pipeline_note": (
            "目標: raw pred_proba → race-wise → odds-band → EV calibration。"
            "現行 WF は fold 内 Platt (calibration_method=platt) のみ。"
        ),
    }


def load_wf_calibration_analysis(run_dir: Path) -> dict[str, object]:
    """WF run_dir の predictions.csv から calibration 分析を返す."""
    pred_path = run_dir / "predictions.csv"
    if not pred_path.is_file():
        return {"available": False, "reason": "predictions_missing", "run_dir": str(run_dir)}
    df = pd.read_csv(pred_path)
    result = analyze_calibration_from_predictions(df)
    result["run_dir"] = str(run_dir)
    result["predictions_path"] = str(pred_path)
    return result
