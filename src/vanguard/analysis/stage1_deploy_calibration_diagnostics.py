"""deploy Stage1 校正 (L4) の期間別診断 — ドリフト · EV/オッズ帯 · 再学習窓."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.stage1_deploy_calibration import (
    DEFAULT_COMPARISON_END,
    DEFAULT_COMPARISON_START,
    DEPLOY_CALIBRATED_COLUMN,
    DeployCalibrationMethod,
    _filter_by_date,
    apply_foldwise_deploy_calibration,
    apply_full_deploy_calibrator,
    evaluate_deploy_score_column,
    fit_full_deploy_calibrator,
)

logger = structlog.get_logger()

DEFAULT_INPUT_PATH = Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv")
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_calibration_diagnostics")

PERIOD_SLICES: tuple[tuple[str, str | None, str | None], ...] = (
    ("comparison_full", DEFAULT_COMPARISON_START, DEFAULT_COMPARISON_END),
    ("year_2025", "2025-01-01", "2025-12-31"),
    ("year_2026_ytd", "2026-01-01", DEFAULT_COMPARISON_END),
)

EV_BAND_EDGES: tuple[float, ...] = (1.0, 1.10, 1.25, 999.0)
EV_BAND_LABELS: tuple[str, ...] = ("1.00-1.10", "1.10-1.25", "1.25+")

ODDS_BAND_EDGES: tuple[float, ...] = (0.0, 3.0, 5.0, 10.0, 20.0, 9999.0)
ODDS_BAND_LABELS: tuple[str, ...] = ("〜3.0", "3.0-5.0", "5.0-10", "10-20", "20+")


@dataclass(frozen=True, slots=True)
class RecalibrationScenario:
    """再学習窓シナリオ."""

    key: str
    label: str
    train_start: str | None
    train_end: str | None


RECALIBRATION_SCENARIOS: tuple[RecalibrationScenario, ...] = (
    RecalibrationScenario(
        key="train_pre2025",
        label="2025年より前のみで fit",
        train_start=None,
        train_end="2024-12-31",
    ),
    RecalibrationScenario(
        key="train_2025_only",
        label="2025年通年のみで fit",
        train_start="2025-01-01",
        train_end="2025-12-31",
    ),
    RecalibrationScenario(
        key="train_pre2026",
        label="2026年より前 (〜2025) で fit",
        train_start=None,
        train_end="2025-12-31",
    ),
)


def _require_columns(frame: pd.DataFrame, *, columns: tuple[str, ...]) -> None:
    missing = [col for col in columns if col not in frame.columns]
    if missing:
        msg = f"必須列が不足: {missing}"
        raise ValueError(msg)


def load_deploy_rescore_frame(path: Path) -> pd.DataFrame:
    """deploy 再スコア CSV を読み込む."""
    if not path.is_file():
        msg = f"入力 CSV が無い: {path}"
        raise FileNotFoundError(msg)
    frame = pd.read_csv(path)
    _require_columns(frame, columns=("fold_id", "race_date", DEPLOY_PROBA_COLUMN, "target_win", "odds"))
    frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
    return frame


def slice_frame(
    frame: pd.DataFrame,
    *,
    start: str | None,
    end: str | None,
) -> pd.DataFrame:
    """日付範囲で行を絞る."""
    return _filter_by_date(frame, start=start, end=end)


def _score_column_metrics(frame: pd.DataFrame, score_col: str) -> dict[str, Any]:
    if frame.empty:
        return {"n_rows": 0, "score_col": score_col}
    return evaluate_deploy_score_column(frame, score_col=score_col)


def evaluate_period_calibration_drift(
    frame: pd.DataFrame,
    *,
    score_cols: tuple[str, ...] = (DEPLOY_PROBA_COLUMN, DEPLOY_CALIBRATED_COLUMN),
) -> dict[str, Any]:
    """期間スライスごとの校正品質 (ECE · bins · AUC) を比較する."""
    slices: list[dict[str, Any]] = []
    for label, start, end in PERIOD_SLICES:
        subset = slice_frame(frame, start=start, end=end)
        metrics_by_col: dict[str, Any] = {}
        for col in score_cols:
            if col not in subset.columns:
                continue
            metrics_by_col[col] = _score_column_metrics(subset, col)
        slices.append(
            {
                "slice": label,
                "period": {"start": start, "end": end},
                "n_rows": len(subset),
                "n_races": int(subset["race_id"].nunique()) if "race_id" in subset.columns and not subset.empty else 0,
                "metrics_by_score_col": metrics_by_col,
            }
        )

    year_2025 = next(s for s in slices if s["slice"] == "year_2025")
    year_2026 = next(s for s in slices if s["slice"] == "year_2026_ytd")
    drift_col = DEPLOY_CALIBRATED_COLUMN if DEPLOY_CALIBRATED_COLUMN in score_cols else score_cols[-1]
    cal_2025 = year_2025["metrics_by_score_col"].get(drift_col, {})
    cal_2026 = year_2026["metrics_by_score_col"].get(drift_col, {})
    drift_summary = {
        "ece_pt_delta_2026_minus_2025": _delta(cal_2026.get("ece_pt"), cal_2025.get("ece_pt")),
        "win_auc_delta_2026_minus_2025": _delta(cal_2026.get("win_auc"), cal_2025.get("win_auc")),
        "high_bin_gap_pt_2025": _high_bin_gap(cal_2025.get("calibration_bins")),
        "high_bin_gap_pt_2026": _high_bin_gap(cal_2026.get("calibration_bins")),
    }
    return {"slices": slices, "drift_summary": drift_summary}


def _delta(new: object, old: object) -> float | None:
    if not isinstance(new, (int, float)) or not isinstance(old, (int, float)):
        return None
    return float(new) - float(old)


def _high_bin_gap(bins: object) -> float | None:
    if not isinstance(bins, list) or not bins:
        return None
    last = bins[-1]
    if not isinstance(last, dict):
        return None
    row = cast(dict[str, Any], last)
    gap = row.get("gap_pt")
    return float(gap) if isinstance(gap, (int, float)) else None


def _assign_band(values: pd.Series, edges: tuple[float, ...], labels: tuple[str, ...]) -> pd.Series:
    cut = pd.cut(values, bins=list(edges), labels=list(labels), include_lowest=True, right=False)
    return cut.astype(str)


def evaluate_ev_odds_band_bias(
    frame: pd.DataFrame,
    *,
    score_col: str = DEPLOY_CALIBRATED_COLUMN,
    bet_amount: int = 100,
) -> dict[str, Any]:
    """EV 帯 · オッズ帯ごとの過大/過小評価とフラット買い ROI を出す."""
    if frame.empty:
        return {"slices": []}
    work = frame.copy()
    p = pd.to_numeric(work[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    odds = pd.to_numeric(work["odds"], errors="coerce").fillna(0.0)
    y = pd.to_numeric(work["target_win"], errors="coerce").fillna(0).astype(int)
    payout = pd.to_numeric(work.get("win_payout"), errors="coerce").fillna(0.0)
    work["_p"] = p
    work["_odds"] = odds
    work["_y"] = y
    work["_ev_plus_one"] = p * odds
    work["_ev_adj"] = work["_ev_plus_one"] - 1.0
    work["_bet"] = float(bet_amount)
    work["_profit"] = np.where(y == 1, payout * (bet_amount / 100.0) - bet_amount, -bet_amount)
    work["_ev_band"] = _assign_band(work["_ev_plus_one"], EV_BAND_EDGES, EV_BAND_LABELS)
    work["_odds_band"] = _assign_band(work["_odds"], ODDS_BAND_EDGES, ODDS_BAND_LABELS)

    slice_rows: list[dict[str, Any]] = []
    for label, start, end in PERIOD_SLICES:
        subset = slice_frame(work, start=start, end=end)
        if subset.empty:
            continue
        slice_rows.append(
            {
                "slice": label,
                "period": {"start": start, "end": end},
                "ev_bands": _band_table(subset, band_col="_ev_band"),
                "odds_bands": _band_table(subset, band_col="_odds_band"),
                "ev_positive_subset": _subset_summary(
                    subset.loc[subset["_ev_adj"] > 0.0],
                    label=f"{label}_ev_gt_0",
                ),
            }
        )
    return {"score_col": score_col, "bet_amount_jpy": bet_amount, "slices": slice_rows}


def _band_table(frame: pd.DataFrame, *, band_col: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for band, grp in frame.groupby(band_col, observed=True):
        if grp.empty:
            continue
        p_mean = float(grp["_p"].mean())
        actual = float(grp["_y"].mean())
        bet_sum = float(grp["_bet"].sum())
        profit_sum = float(grp["_profit"].sum())
        roi_pct = (profit_sum + bet_sum) / bet_sum * 100.0 if bet_sum else None
        rows.append(
            {
                "band": str(band),
                "n_bets": len(grp),
                "mean_pred_pct": p_mean * 100.0,
                "actual_win_rate_pct": actual * 100.0,
                "calibration_gap_pt": (actual - p_mean) * 100.0,
                "mean_ev_plus_one": float(grp["_ev_plus_one"].mean()),
                "flat_bet_roi_pct": roi_pct,
                "flat_bet_profit_jpy": int(profit_sum),
            }
        )
    return rows


def _subset_summary(frame: pd.DataFrame, *, label: str) -> dict[str, Any]:
    if frame.empty:
        return {"label": label, "n_bets": 0}
    bet_sum = float(frame["_bet"].sum())
    profit_sum = float(frame["_profit"].sum())
    return {
        "label": label,
        "n_bets": len(frame),
        "mean_ev_adj": float(frame["_ev_adj"].mean()),
        "flat_bet_roi_pct": (profit_sum + bet_sum) / bet_sum * 100.0 if bet_sum else None,
        "flat_bet_profit_jpy": int(profit_sum),
    }


def _apply_recalibration_scenario(
    frame: pd.DataFrame,
    scenario: RecalibrationScenario,
    *,
    method: DeployCalibrationMethod = "isotonic",
) -> pd.DataFrame:
    """学習窓で fit した校正器を全行へ適用する (カウンターファクト)."""
    train = slice_frame(frame, start=scenario.train_start, end=scenario.train_end)
    if len(train) < 50:
        msg = f"再学習窓 {scenario.key} の行数が不足: {len(train)}"
        raise ValueError(msg)
    model = fit_full_deploy_calibrator(train, method=method)
    raw = pd.to_numeric(frame[DEPLOY_PROBA_COLUMN], errors="coerce").fillna(0.0).to_numpy()
    out_col = f"pred_proba_deploy_recal_{scenario.key}"
    calibrated = apply_full_deploy_calibrator(raw, calibrator=model, method=method)
    work = frame.copy()
    work[out_col] = calibrated
    return work


def evaluate_recalibration_scenarios(
    full_frame: pd.DataFrame,
    *,
    eval_start: str = DEFAULT_COMPARISON_START,
    eval_end: str = DEFAULT_COMPARISON_END,
    method: DeployCalibrationMethod = "isotonic",
) -> dict[str, Any]:
    """再学習窓別カウンターファクト校正を評価期間 (2025-2026) で評価する."""
    eval_frame = slice_frame(full_frame, start=eval_start, end=eval_end)
    baseline = apply_foldwise_deploy_calibration(eval_frame, method=method)
    scenarios: list[dict[str, Any]] = []

    baseline_entry: dict[str, Any] = {
        "key": "baseline_foldwise_v2",
        "label": "現行 v2 (fold-wise LOO · isotonic)",
        "train_window": "fold-wise",
        "evaluation_slices": _evaluate_slices(baseline, DEPLOY_CALIBRATED_COLUMN),
    }
    scenarios.append(baseline_entry)

    for scenario in RECALIBRATION_SCENARIOS:
        try:
            recalibrated = _apply_recalibration_scenario(full_frame, scenario, method=method)
        except ValueError as exc:
            scenarios.append(
                {
                    "key": scenario.key,
                    "label": scenario.label,
                    "train_window": {"start": scenario.train_start, "end": scenario.train_end},
                    "error": str(exc),
                }
            )
            continue
        out_col = f"pred_proba_deploy_recal_{scenario.key}"
        eval_subset = slice_frame(recalibrated, start=eval_start, end=eval_end)
        scenarios.append(
            {
                "key": scenario.key,
                "label": scenario.label,
                "train_window": {"start": scenario.train_start, "end": scenario.train_end},
                "train_rows": len(slice_frame(full_frame, start=scenario.train_start, end=scenario.train_end)),
                "evaluation_slices": _evaluate_slices(eval_subset, out_col),
            }
        )

    ranked = [s for s in scenarios if "evaluation_slices" in s and isinstance(s["evaluation_slices"], list)]
    best_2025 = _best_scenario_for_slice(ranked, slice_key="year_2025", metric="ece_pt", minimize=True)
    best_2026 = _best_scenario_for_slice(ranked, slice_key="year_2026_ytd", metric="ece_pt", minimize=True)
    return {
        "method": method,
        "scenarios": scenarios,
        "best_ece_scenario_year_2025": best_2025,
        "best_ece_scenario_year_2026_ytd": best_2026,
    }


def _evaluate_slices(frame: pd.DataFrame, score_col: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for label, start, end in PERIOD_SLICES:
        subset = slice_frame(frame, start=start, end=end)
        metrics = _score_column_metrics(subset, score_col)
        ev_bias = evaluate_ev_odds_band_bias(subset, score_col=score_col)
        high_ev = next((s for s in ev_bias.get("slices", []) if s.get("slice") == label), {})
        ev_125 = _band_lookup(high_ev.get("ev_bands"), "1.25+")
        rows.append(
            {
                "slice": label,
                "period": {"start": start, "end": end},
                "metrics": metrics,
                "ev_band_125_plus": ev_125,
            }
        )
    return rows


def _band_lookup(bands: object, label: str) -> dict[str, Any] | None:
    if not isinstance(bands, list):
        return None
    for row in bands:
        if not isinstance(row, dict):
            continue
        band_row = cast(dict[str, Any], row)
        if band_row.get("band") == label:
            return band_row
    return None


def _best_scenario_for_slice(
    scenarios: list[dict[str, Any]],
    *,
    slice_key: str,
    metric: str,
    minimize: bool,
) -> dict[str, Any] | None:
    best: dict[str, Any] | None = None
    best_val: float | None = None
    for scenario in scenarios:
        for sl in scenario.get("evaluation_slices", []):
            if not isinstance(sl, dict) or sl.get("slice") != slice_key:
                continue
            metrics = sl.get("metrics")
            if not isinstance(metrics, dict):
                continue
            val = metrics.get(metric)
            if not isinstance(val, (int, float)):
                continue
            if best_val is None:
                best_val = float(val)
                best = {"key": scenario.get("key"), "label": scenario.get("label"), metric: best_val}
                continue
            if minimize and float(val) < best_val:
                best_val = float(val)
                best = {"key": scenario.get("key"), "label": scenario.get("label"), metric: best_val}
            if not minimize and float(val) > best_val:
                best_val = float(val)
                best = {"key": scenario.get("key"), "label": scenario.get("label"), metric: best_val}
    return best


def run_deploy_calibration_diagnostics(
    *,
    input_path: Path = DEFAULT_INPUT_PATH,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    comparison_start: str = DEFAULT_COMPARISON_START,
    comparison_end: str = DEFAULT_COMPARISON_END,
    method: DeployCalibrationMethod = "isotonic",
) -> dict[str, Any]:
    """L4 期間別診断を実行し JSON を保存する."""
    frame = load_deploy_rescore_frame(input_path)
    performance = slice_frame(frame, start=comparison_start, end=comparison_end)
    calibrated = apply_foldwise_deploy_calibration(performance, method=method)

    period_drift = evaluate_period_calibration_drift(calibrated)
    ev_odds_bias = evaluate_ev_odds_band_bias(calibrated, score_col=DEPLOY_CALIBRATED_COLUMN)
    recalibration = evaluate_recalibration_scenarios(
        frame,
        eval_start=comparison_start,
        eval_end=comparison_end,
        method=method,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "input_path": str(input_path),
        "comparison_period": {"start": comparison_start, "end": comparison_end},
        "method": method,
        "period_calibration_drift": period_drift,
        "ev_odds_band_bias": ev_odds_bias,
        "recalibration_scenarios": recalibration,
        "conclusions": _build_conclusions(period_drift, ev_odds_bias, recalibration),
    }

    output_root.mkdir(parents=True, exist_ok=True)
    json_path = output_root / "stage1_deploy_l4_period_diagnostics.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info("deploy_l4_diagnostics_complete", json_path=str(json_path))
    artifact["json_path"] = str(json_path)
    return artifact


def _build_conclusions(
    period_drift: dict[str, Any],
    ev_odds_bias: dict[str, Any],
    recalibration: dict[str, Any],
) -> dict[str, Any]:
    raw_drift = period_drift.get("drift_summary")
    drift_summary: dict[str, Any] = raw_drift if isinstance(raw_drift, dict) else {}
    best_2025 = recalibration.get("best_ece_scenario_year_2025")
    best_2026 = recalibration.get("best_ece_scenario_year_2026_ytd")

    ev_2025 = _slice_ev_band(ev_odds_bias, "year_2025", "1.25+")
    ev_2026 = _slice_ev_band(ev_odds_bias, "year_2026_ytd", "1.25+")

    return {
        "period_drift_detected": _is_significant_drift(drift_summary),
        "drift_summary": drift_summary,
        "ev_band_125_roi_year_2025_pct": ev_2025.get("flat_bet_roi_pct") if ev_2025 else None,
        "ev_band_125_roi_year_2026_ytd_pct": ev_2026.get("flat_bet_roi_pct") if ev_2026 else None,
        "recalibration_improves_2025_ece": (best_2025 is not None and best_2025.get("key") != "baseline_foldwise_v2"),
        "recalibration_best_2025": best_2025,
        "recalibration_best_2026_ytd": best_2026,
        "recommended_next_step": (
            "deploy 校正の再 fit 窓見直し (pre-2026 学習) と L4 再監査"
            if best_2025 and best_2025.get("key") != "baseline_foldwise_v2"
            else "校正器単独では 2025 回収率 100% 超は非現実的。特徴量/モデル側 (L3) の期間別劣化を疑う"
        ),
    }


def _slice_ev_band(ev_odds_bias: dict[str, Any], slice_key: str, band: str) -> dict[str, Any] | None:
    for sl in ev_odds_bias.get("slices", []):
        if not isinstance(sl, dict) or sl.get("slice") != slice_key:
            continue
        return _band_lookup(sl.get("ev_bands"), band)
    return None


def _is_significant_drift(drift: dict[str, Any]) -> bool:
    ece_delta = drift.get("ece_pt_delta_2026_minus_2025")
    gap_2025 = drift.get("high_bin_gap_pt_2025")
    if isinstance(ece_delta, (int, float)) and abs(float(ece_delta)) >= 0.5:
        return True
    return isinstance(gap_2025, (int, float)) and float(gap_2025) <= -2.0
