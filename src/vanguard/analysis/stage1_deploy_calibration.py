"""deploy Stage1 勝率向け post-hoc 校正 (DL-C1 派生)."""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import joblib
import numpy as np
import pandas as pd
import structlog
from sklearn.calibration import calibration_curve
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss

from vanguard.analysis.layer1_t6_i3_calibration import _compute_ece, _safe_roc_auc
from vanguard.analysis.phase_t_t5_v2c_calibration import (
    _apply_isotonic,
    _apply_platt,
    _fit_isotonic,
    _fit_platt,
)
from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.standard_v3_backtest_review import (
    _compute_ece_from_calibration_bins,
    compute_race_wise_auc_metrics,
)

logger = structlog.get_logger()

DEPLOY_CALIBRATED_COLUMN = "pred_proba_deploy_calibrated"
DEFAULT_COMPARISON_START = "2025-01-01"
DEFAULT_COMPARISON_END = "2026-06-07"
PRE2026_TRAIN_END = "2025-12-31"
CALIBRATION_BIN_COUNT = 5
AUC_DROP_TOLERANCE = 0.02

DeployCalibrationMethod = Literal["platt", "isotonic"]


@dataclass(frozen=True, slots=True)
class DeployCalibrationSpec:
    """deploy 校正の識別子."""

    calibrator_id: str
    input_col: str
    output_col: str
    target_col: str
    method: DeployCalibrationMethod


DEFAULT_SPEC = DeployCalibrationSpec(
    calibrator_id="stage1_deploy_calibrator_v1",
    input_col=DEPLOY_PROBA_COLUMN,
    output_col=DEPLOY_CALIBRATED_COLUMN,
    target_col="target_win",
    method="isotonic",
)

PRE2026_V3_SPEC = DeployCalibrationSpec(
    calibrator_id="stage1_deploy_calibrator_v3_pre2026",
    input_col=DEPLOY_PROBA_COLUMN,
    output_col=DEPLOY_CALIBRATED_COLUMN,
    target_col="target_win",
    method="isotonic",
)


def _require_columns(frame: pd.DataFrame, *, columns: tuple[str, ...]) -> None:
    missing = [col for col in columns if col not in frame.columns]
    if missing:
        msg = f"必須列が不足: {missing}"
        raise ValueError(msg)


def apply_foldwise_deploy_calibration(
    frame: pd.DataFrame,
    *,
    method: DeployCalibrationMethod = "isotonic",
    input_col: str = DEPLOY_PROBA_COLUMN,
    output_col: str = DEPLOY_CALIBRATED_COLUMN,
    target_col: str = "target_win",
) -> pd.DataFrame:
    """fold 単位 leave-one-fold-out で deploy 勝率を校正する."""
    work = frame.copy()
    _require_columns(work, columns=("fold_id", input_col, target_col))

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
        else:
            model = _fit_isotonic(x_train, y_train)
            calibrated[test_mask.to_numpy()] = _apply_isotonic(model, x_test)

    raw = pd.to_numeric(work[input_col], errors="coerce")
    work[output_col] = np.where(np.isnan(calibrated), raw, calibrated)
    return work


def fit_full_deploy_calibrator(
    frame: pd.DataFrame,
    *,
    method: DeployCalibrationMethod = "isotonic",
    input_col: str = DEPLOY_PROBA_COLUMN,
    target_col: str = "target_win",
) -> object:
    """比較全期間で deploy 校正器を 1 本 fit する (本番適用候補)."""
    _require_columns(frame, columns=(input_col, target_col))
    x = pd.to_numeric(frame[input_col], errors="coerce").fillna(0.0).to_numpy()
    y = pd.to_numeric(frame[target_col], errors="coerce").fillna(0).astype(int).to_numpy()
    if len(x) < 50:
        msg = "校正 fit に必要な行数が不足"
        raise ValueError(msg)
    if method == "platt":
        return _fit_platt(x, y)
    return _fit_isotonic(x, y)


def apply_full_deploy_calibrator(
    scores: np.ndarray,
    *,
    calibrator: object,
    method: DeployCalibrationMethod,
) -> np.ndarray:
    """保存済み deploy 校正器を生スコアへ適用する."""
    x = np.asarray(scores, dtype=float)
    if method == "platt":
        from sklearn.linear_model import LogisticRegression

        if not isinstance(calibrator, LogisticRegression):
            msg = "Platt 校正器の型が不正"
            raise TypeError(msg)
        return _apply_platt(calibrator, x)
    from sklearn.isotonic import IsotonicRegression

    if not isinstance(calibrator, IsotonicRegression):
        msg = "Isotonic 校正器の型が不正"
        raise TypeError(msg)
    return _apply_isotonic(calibrator, x)


def apply_train_window_deploy_calibration(
    frame: pd.DataFrame,
    *,
    train_start: str | None = None,
    train_end: str = PRE2026_TRAIN_END,
    method: DeployCalibrationMethod = "isotonic",
    input_col: str = DEPLOY_PROBA_COLUMN,
    output_col: str = DEPLOY_CALIBRATED_COLUMN,
    target_col: str = "target_win",
) -> pd.DataFrame:
    """指定学習窓で fit した校正器を全行へ適用する (pre-2026 v3 用)."""
    _require_columns(frame, columns=("race_date", input_col, target_col))
    train = _filter_by_date(frame, start=train_start, end=train_end)
    if len(train) < 50:
        msg = f"学習窓の行数が不足: {len(train)}"
        raise ValueError(msg)
    model = fit_full_deploy_calibrator(
        train,
        method=method,
        input_col=input_col,
        target_col=target_col,
    )
    raw = pd.to_numeric(frame[input_col], errors="coerce").fillna(0.0).to_numpy()
    calibrated = apply_full_deploy_calibrator(raw, calibrator=model, method=method)
    work = frame.copy()
    work[output_col] = calibrated
    return work


def _filter_by_date(
    frame: pd.DataFrame,
    *,
    start: str | None,
    end: str | None,
) -> pd.DataFrame:
    if start is None and end is None:
        return frame
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    mask = pd.Series(True, index=frame.index)
    if start is not None:
        mask &= dates >= pd.Timestamp(start)
    if end is not None:
        mask &= dates <= pd.Timestamp(end)
    return frame.loc[mask]


def _calibration_bins(frame: pd.DataFrame, *, score_col: str, target_col: str) -> list[dict[str, Any]]:
    y = pd.to_numeric(frame[target_col], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(frame[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    if y.nunique() < 2 or len(p) < CALIBRATION_BIN_COUNT * 5:
        return []
    fraction_pos, mean_pred = calibration_curve(
        y,
        p,
        n_bins=CALIBRATION_BIN_COUNT,
        strategy="quantile",
    )
    return [
        {
            "bin": idx,
            "mean_pred_pct": float(pred) * 100.0,
            "actual_rate_pct": float(actual) * 100.0,
            "gap_pt": (float(actual) - float(pred)) * 100.0,
        }
        for idx, (actual, pred) in enumerate(zip(fraction_pos, mean_pred, strict=True), start=1)
    ]


def evaluate_deploy_score_column(
    frame: pd.DataFrame,
    *,
    score_col: str,
    target_col: str = "target_win",
) -> dict[str, Any]:
    """単一スコア列の L1 品質指標を返す."""
    y = pd.to_numeric(frame[target_col], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(frame[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    bins = _calibration_bins(frame, score_col=score_col, target_col=target_col)
    ece_obj = _compute_ece_from_calibration_bins(
        [
            {
                "bin": b["bin"],
                "mean_pred": b["mean_pred_pct"] / 100.0,
                "actual_rate": b["actual_rate_pct"] / 100.0,
            }
            for b in bins
        ]
    )
    ece = ece_obj.get("ece")
    race_wise = None
    race_wise_required = {"race_id", target_col, "odds", "win_payout", "place_payout"}
    if race_wise_required.issubset(frame.columns):
        tmp = frame.copy()
        tmp["pred_proba"] = p
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp.to_csv(tmp_path, index=False)
        rw = compute_race_wise_auc_metrics(window_to_path={"window": tmp_path})
        tmp_path.unlink(missing_ok=True)
        if rw.get("available"):
            race_wise = rw.get("race_wise_auc_mean")
    return {
        "score_col": score_col,
        "n_rows": len(frame),
        "win_auc": _safe_roc_auc(y, p),
        "pr_auc": float(average_precision_score(y, p)) if y.nunique() >= 2 else None,
        "log_loss": float(log_loss(y, p)),
        "brier_score": float(brier_score_loss(y, p)),
        "ece_pt": float(ece) * 100.0 if isinstance(ece, (int, float)) else _compute_ece(y, p),
        "race_wise_auc": race_wise,
        "calibration_bins": bins,
    }


def _method_candidate_metrics(
    frame: pd.DataFrame,
    *,
    method: DeployCalibrationMethod,
    comparison_start: str,
    comparison_end: str,
) -> dict[str, Any]:
    calibrated = apply_foldwise_deploy_calibration(frame, method=method)
    comparison = _filter_by_date(
        calibrated,
        start=comparison_start,
        end=comparison_end,
    )
    raw_metrics = evaluate_deploy_score_column(comparison, score_col=DEPLOY_PROBA_COLUMN)
    cal_metrics = evaluate_deploy_score_column(comparison, score_col=DEPLOY_CALIBRATED_COLUMN)
    delta_auc = None
    if raw_metrics["win_auc"] is not None and cal_metrics["win_auc"] is not None:
        delta_auc = float(cal_metrics["win_auc"]) - float(raw_metrics["win_auc"])
    delta_ece = None
    if raw_metrics["ece_pt"] is not None and cal_metrics["ece_pt"] is not None:
        delta_ece = float(cal_metrics["ece_pt"]) - float(raw_metrics["ece_pt"])
    return {
        "method": method,
        "comparison_period": {"start": comparison_start, "end": comparison_end},
        "raw_deploy": raw_metrics,
        "foldwise_calibrated": cal_metrics,
        "delta_auc": delta_auc,
        "delta_ece_pt": delta_ece,
        "calibrated_frame": calibrated,
    }


def select_deploy_calibration_method(
    frame: pd.DataFrame,
    *,
    comparison_start: str = DEFAULT_COMPARISON_START,
    comparison_end: str = DEFAULT_COMPARISON_END,
) -> dict[str, Any]:
    """Platt / Isotonic を比較し、比較窓 ECE 最小の方式を選ぶ."""
    candidates = [
        _method_candidate_metrics(
            frame,
            method="isotonic",
            comparison_start=comparison_start,
            comparison_end=comparison_end,
        ),
        _method_candidate_metrics(
            frame,
            method="platt",
            comparison_start=comparison_start,
            comparison_end=comparison_end,
        ),
    ]
    eligible = [c for c in candidates if c["delta_auc"] is None or c["delta_auc"] >= -AUC_DROP_TOLERANCE]
    pool = eligible if eligible else candidates
    selected = min(
        pool,
        key=lambda c: (
            c["foldwise_calibrated"]["ece_pt"] if c["foldwise_calibrated"]["ece_pt"] is not None else float("inf")
        ),
    )
    return {
        "selected_method": selected["method"],
        "auc_guard_applied": bool(eligible),
        "candidates": [{k: v for k, v in c.items() if k != "calibrated_frame"} for c in candidates],
        "selected": {k: v for k, v in selected.items() if k != "calibrated_frame"},
        "selected_calibrated_frame": selected["calibrated_frame"],
    }


def save_deploy_calibrator_artifact(
    *,
    calibrator: object,
    method: DeployCalibrationMethod,
    output_path: Path,
    spec: DeployCalibrationSpec = DEFAULT_SPEC,
    fit_rows: int,
) -> Path:
    """本番適用候補の deploy 校正器を joblib 保存する."""
    payload = {
        "calibrator_id": spec.calibrator_id,
        "calibrator": calibrator,
        "method": method,
        "input_col": spec.input_col,
        "output_col": spec.output_col,
        "target_col": spec.target_col,
        "fit_rows": fit_rows,
        "fitted_at": datetime.now(UTC).isoformat(),
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(payload, output_path)
    return output_path


def run_deploy_calibration_fit(
    *,
    input_path: Path,
    output_root: Path,
    json_path: Path,
    comparison_start: str = DEFAULT_COMPARISON_START,
    comparison_end: str = DEFAULT_COMPARISON_END,
    fit_full_data: bool = True,
) -> dict[str, Any]:
    """deploy 専用校正器を fit し、CSV / joblib / JSON を出力する."""
    if not input_path.is_file():
        msg = f"入力 CSV が無い: {input_path}"
        raise FileNotFoundError(msg)

    frame = pd.read_csv(input_path)
    _require_columns(frame, columns=("fold_id", "race_date", DEPLOY_PROBA_COLUMN, "target_win"))

    selection = select_deploy_calibration_method(
        frame,
        comparison_start=comparison_start,
        comparison_end=comparison_end,
    )
    method = selection["selected_method"]
    calibrated = selection["selected_calibrated_frame"]

    output_root.mkdir(parents=True, exist_ok=True)
    calibrated_csv = output_root / "oof_deploy_rescore_calibrated.csv"
    calibrated.to_csv(calibrated_csv, index=False)

    calibrator_path = output_root / "stage1_deploy_calibrator.joblib"
    full_calibrator = None
    if fit_full_data:
        full_calibrator = fit_full_deploy_calibrator(frame, method=method)
        save_deploy_calibrator_artifact(
            calibrator=full_calibrator,
            method=method,
            output_path=calibrator_path,
            fit_rows=len(frame),
        )

    comparison = _filter_by_date(calibrated, start=comparison_start, end=comparison_end)
    overall = evaluate_deploy_score_column(calibrated, score_col=DEPLOY_CALIBRATED_COLUMN)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "input_path": str(input_path),
        "output_root": str(output_root),
        "calibrated_csv": str(calibrated_csv),
        "calibrator_path": str(calibrator_path) if fit_full_data else None,
        "comparison_period": {"start": comparison_start, "end": comparison_end},
        "selected_method": method,
        "selection": selection,
        "overall_foldwise_calibrated": overall,
        "comparison_foldwise_calibrated": evaluate_deploy_score_column(
            comparison,
            score_col=DEPLOY_CALIBRATED_COLUMN,
        ),
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "deploy_calibration_fit_complete",
        method=method,
        calibrated_csv=str(calibrated_csv),
        json_path=str(json_path),
    )
    return artifact


def run_deploy_pre2026_calibration_fit(
    *,
    input_path: Path,
    output_root: Path,
    json_path: Path,
    comparison_start: str = DEFAULT_COMPARISON_START,
    comparison_end: str = DEFAULT_COMPARISON_END,
    train_start: str | None = None,
    train_end: str = PRE2026_TRAIN_END,
    method: DeployCalibrationMethod = "isotonic",
    audit_csv_name: str = "oof_deploy_calibrated_v3_for_audit.csv",
    calibrated_csv_name: str = "oof_deploy_rescore_calibrated_v3.csv",
    calibrator_name: str = "stage1_deploy_calibrator_v3_pre2026.joblib",
    spec: DeployCalibrationSpec = PRE2026_V3_SPEC,
) -> dict[str, Any]:
    """pre-2026 学習窓 isotonic 校正 (v3) を fit し CSV / joblib / 監査 CSV を出力する."""
    if not input_path.is_file():
        msg = f"入力 CSV が無い: {input_path}"
        raise FileNotFoundError(msg)

    frame = pd.read_csv(input_path)
    _require_columns(frame, columns=("race_date", DEPLOY_PROBA_COLUMN, "target_win"))
    if "fold_id" not in frame.columns:
        frame["fold_id"] = 0

    train = _filter_by_date(frame, start=train_start, end=train_end)
    calibrated = apply_train_window_deploy_calibration(
        frame,
        train_start=train_start,
        train_end=train_end,
        method=method,
    )
    model = fit_full_deploy_calibrator(train, method=method)

    output_root.mkdir(parents=True, exist_ok=True)
    calibrated_csv = output_root / calibrated_csv_name
    calibrated.to_csv(calibrated_csv, index=False)

    calibrator_path = output_root / calibrator_name
    save_deploy_calibrator_artifact(
        calibrator=model,
        method=method,
        output_path=calibrator_path,
        spec=spec,
        fit_rows=len(train),
    )

    audit_path = output_root / audit_csv_name
    build_deploy_calibrated_audit_csv(src_path=calibrated_csv, dst_path=audit_path)

    comparison = _filter_by_date(calibrated, start=comparison_start, end=comparison_end)
    comparison_raw = evaluate_deploy_score_column(comparison, score_col=DEPLOY_PROBA_COLUMN)
    comparison_calibrated = evaluate_deploy_score_column(comparison, score_col=DEPLOY_CALIBRATED_COLUMN)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "calibration_version": "v3_pre2026_window",
        "input_path": str(input_path),
        "output_root": str(output_root),
        "train_window": {"start": train_start, "end": train_end},
        "train_rows": len(train),
        "comparison_period": {"start": comparison_start, "end": comparison_end},
        "method": method,
        "calibrator_id": spec.calibrator_id,
        "calibrated_csv": str(calibrated_csv),
        "calibrator_path": str(calibrator_path),
        "audit_csv": str(audit_path),
        "comparison_raw_deploy": comparison_raw,
        "comparison_pre2026_calibrated": comparison_calibrated,
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "deploy_pre2026_calibration_fit_complete",
        method=method,
        audit_csv=str(audit_path),
        json_path=str(json_path),
    )
    return artifact


def build_deploy_calibrated_audit_csv(
    *,
    src_path: Path,
    dst_path: Path,
) -> dict[str, int]:
    """性能監査入力用 CSV を生成する (`calibrated_score` ← deploy 専用校正列)."""
    if not src_path.is_file():
        msg = f"校正済み CSV が無い: {src_path}"
        raise FileNotFoundError(msg)
    frame = pd.read_csv(src_path)
    _require_columns(frame, columns=(DEPLOY_CALIBRATED_COLUMN, DEPLOY_PROBA_COLUMN))
    calibrated = pd.to_numeric(frame[DEPLOY_CALIBRATED_COLUMN], errors="coerce")
    fallback = pd.to_numeric(frame[DEPLOY_PROBA_COLUMN], errors="coerce")
    frame["calibrated_score"] = calibrated.where(calibrated.notna(), fallback)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(dst_path, index=False)
    stats = {
        "rows": len(frame),
        "calibrated_rows": int(calibrated.notna().sum()),
        "fallback_rows": int(calibrated.isna().sum()),
    }
    logger.info("deploy_audit_csv_written", dst=str(dst_path), **stats)
    return stats
