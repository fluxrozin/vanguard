"""Stage1 L4 Phase 1 — 能力層 (L1〜L4) 検証バンドル."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict, cast

import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.decision_contract import LABEL_REALIZED_PROFIT_UNITS
from vanguard.analysis.decision_dataset import build_decision_dataset_from_predictions
from vanguard.analysis.decision_train import (
    _columns_for_feature_set,
    _group_train_test_indices,
    _prepare_feature_matrix,
    _race_id_group_series,
    validate_decision_frame,
)
from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    _slice_tickets,
)
from vanguard.analysis.layer1_feature_manifest_audit import build_layer1_window_manifest
from vanguard.analysis.performance_dashboard_preset_backtest import _summarize_simulation_tickets
from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.stage1_deploy_calibration import (
    DEFAULT_COMPARISON_END,
    DEFAULT_COMPARISON_START,
    DEPLOY_CALIBRATED_COLUMN,
    DeployCalibrationMethod,
    apply_full_deploy_calibrator,
    evaluate_deploy_score_column,
    fit_full_deploy_calibrator,
)
from vanguard.analysis.stage1_deploy_calibration_diagnostics import (
    ODDS_BAND_EDGES,
    ODDS_BAND_LABELS,
    evaluate_ev_odds_band_bias,
    evaluate_recalibration_scenarios,
    load_deploy_rescore_frame,
    slice_frame,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import (
    PRESET_CACHE_FILENAMES,
    PresetKey,
)
from vanguard.analysis.stage1_l4_phase0_preset_failure_dissection import PRESET_UI_LABELS

logger = structlog.get_logger()

EXPERIMENT_ID = "stage1_l4_phase1_capability"
APPROACH_VERSION = "l4_phase1_capability_v1"

DEFAULT_RESCORE_PATH = Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv")
DEFAULT_OOF_PATH = DEFAULT_CALIBRATED_V3_OOF
DEFAULT_CACHE_ROOT = Path("artifacts/monitoring/stage1_deploy_remediation")
DEFAULT_LAYER1_CONFIG = Path("configs/backtest/layer1_pure_wf_l1_1_i2_20260602.toml")
DEFAULT_L4_WF_TRAIN_CONFIG = Path("configs/backtest/layer1_pure_wf_l1_1_i2_l4_wf_shift_20260617.toml")
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_phase1")
DEFAULT_JSON = DEFAULT_OUTPUT_ROOT / "stage1_l4_phase1_capability_20260615.json"
DEFAULT_MD = Path("docs/analysis/evidence/stage1_l4_phase1_capability_20260615.md")

EXPECTED_AUDIT_RACES = 4961

PHASE0_BASELINE_2025_ROI_PCT: dict[PresetKey, float] = {
    "standard": 83.1,
    "focus": 86.0,
    "defensive": 77.0,
}

PresetProxyTrainWindow = Literal["train_pre2026", "train_2025_only", "train_pre2025"]

PRESET_PROXY_TRAIN_WINDOWS: dict[PresetProxyTrainWindow, tuple[str | None, str]] = {
    "train_pre2026": (None, "2025-12-31"),
    "train_2025_only": ("2025-01-01", "2025-12-31"),
    "train_pre2025": (None, "2024-12-31"),
}

HYPOTHESIS_ROWS: tuple[dict[str, str], ...] = (
    {
        "id": "H1",
        "title": "休養間隔・連闘負荷の再定義",
        "config_flags": "include_rest_pattern, include_interval_days",
        "ablation": "scalar_block_rest",
    },
    {
        "id": "H2",
        "title": "コース適性（距離・馬場差）の交互作用",
        "config_flags": "include_course_features, include_distance_change_signed",
        "ablation": "course_interaction",
    },
    {
        "id": "H3",
        "title": "騎手×厩舎×条件の組み合わせ",
        "config_flags": "include_optional_joins, include_expanded_stats",
        "ablation": "category_aggregate",
    },
    {
        "id": "H4",
        "title": "構造化コメント派生（未載列）",
        "config_flags": "include_structured_comment_features",
        "ablation": "structured_comment_column",
    },
    {
        "id": "H5",
        "title": "前走タイム・上がり偏差（PiT 単調）",
        "config_flags": "include_prev_time_delta, include_prev_last_3f",
        "ablation": "wf_prev_time_block",
    },
    {
        "id": "H6",
        "title": "枠別 isotonic 校正",
        "config_flags": "deploy_calibration",
        "ablation": "preset_proxy_isotonic_ab",
    },
    {
        "id": "H7",
        "title": "レース内正規化 + オッズ帯別スケール",
        "config_flags": "deploy_calibration",
        "ablation": "odds_band_scale_ab",
    },
    {
        "id": "H8",
        "title": "Decision v0_2 枠別配線",
        "config_flags": "decision_v0_2",
        "ablation": "purchased_cache_roi",
    },
    {
        "id": "H9",
        "title": "別券種専用教師",
        "config_flags": "aux_target_place",
        "ablation": "defensive_teacher_split",
    },
    {
        "id": "H10",
        "title": "2025 レジーム · 入力分布ドリフト",
        "config_flags": "monitoring",
        "ablation": "monthly_score_drift",
    },
)


class L4Phase1Artifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach_version: str
    status: str
    audit_window: dict[str, str]
    rescore_gate: dict[str, Any]
    monthly_drift_h10: dict[str, Any]
    hypothesis_inventory: dict[str, Any]
    calibration_ab_h6: dict[str, Any]
    odds_band_scale_h7: dict[str, Any]
    decision_roi_h8: dict[str, Any]
    wf_shift_design: dict[str, Any]
    exit_gates: dict[str, Any]
    notes: list[str]
    json_path: str
    md_path: str


def _safe_score_metrics(frame: pd.DataFrame, score_col: str) -> dict[str, Any]:
    if frame.empty:
        return {"n_rows": 0, "score_col": score_col}
    y = pd.to_numeric(frame.get("target_win"), errors="coerce").fillna(0).astype(int)
    if int(y.nunique()) < 2:
        p = pd.to_numeric(frame[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
        return {
            "n_rows": len(frame),
            "score_col": score_col,
            "win_auc": None,
            "ece_pt": None,
            "mean_pred_pct": float(p.mean() * 100.0),
            "actual_win_rate_pct": float(y.mean() * 100.0),
            "single_class": True,
        }
    return evaluate_deploy_score_column(frame, score_col=score_col)


def _assign_band(values: pd.Series, edges: tuple[float, ...], labels: tuple[str, ...]) -> pd.Series:
    cut = pd.cut(values, bins=list(edges), labels=list(labels), include_lowest=True, right=False)
    return cut.astype(str)


def _horse_keys_from_purchased(purchased: pd.DataFrame) -> frozenset[tuple[str, int]]:
    race_ids = purchased["race_id"].astype(str)
    horse_numbers = pd.to_numeric(purchased["horse_number"], errors="coerce").fillna(-1).astype(int)
    return frozenset(zip(race_ids, horse_numbers, strict=True))


def _filter_rows_by_horse_keys(frame: pd.DataFrame, keys: frozenset[tuple[str, int]]) -> pd.DataFrame:
    race_ids = frame["race_id"].astype(str)
    horse_numbers = pd.to_numeric(frame["horse_number"], errors="coerce").fillna(-1).astype(int)
    mask = pd.Series(
        [key in keys for key in zip(race_ids, horse_numbers, strict=True)],
        index=frame.index,
    )
    return frame.loc[mask]


def _odds_proxy_mask(frame: pd.DataFrame, preset_key: PresetKey) -> pd.Series:
    odds = pd.to_numeric(frame["odds"], errors="coerce").fillna(0.0)
    raw = pd.to_numeric(frame[DEPLOY_PROBA_COLUMN], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    ev_plus_one = raw * odds
    if preset_key == "standard":
        return odds <= 10.0
    if preset_key == "focus":
        return ev_plus_one >= 1.15
    return (odds >= 3.0) & (odds <= 15.0)


def evaluate_rescore_gate(
    frame: pd.DataFrame,
    *,
    comparison_start: str = DEFAULT_COMPARISON_START,
    comparison_end: str = DEFAULT_COMPARISON_END,
    expected_races: int = EXPECTED_AUDIT_RACES,
) -> dict[str, Any]:
    """deploy 再スコア成功率ゲート (Phase 1 出口 #1)."""
    scoped = slice_frame(frame, start=comparison_start, end=comparison_end)
    deploy = pd.to_numeric(scoped.get(DEPLOY_PROBA_COLUMN), errors="coerce")
    n_rows = len(scoped)
    n_fail = int(deploy.isna().sum()) if deploy is not None else n_rows
    n_races = int(scoped["race_id"].nunique()) if not scoped.empty else 0
    fail_rate = float(n_fail / n_rows) if n_rows else 1.0
    return {
        "n_rows": n_rows,
        "n_races": n_races,
        "expected_races": expected_races,
        "rescore_failure_rows": n_fail,
        "rescore_failure_rate_pct": fail_rate * 100.0,
        "pass": n_fail == 0 and n_races == expected_races,
    }


def evaluate_monthly_score_drift(
    frame: pd.DataFrame,
    *,
    comparison_start: str = DEFAULT_COMPARISON_START,
    comparison_end: str = DEFAULT_COMPARISON_END,
    score_cols: tuple[str, ...] = (DEPLOY_PROBA_COLUMN, DEPLOY_CALIBRATED_COLUMN),
) -> dict[str, Any]:
    """H10: 月次スコア · EV 帯ドリフト監査."""
    scoped = slice_frame(frame, start=comparison_start, end=comparison_end).copy()
    scoped["race_month"] = pd.to_datetime(scoped["race_date"], errors="coerce").dt.to_period("M").astype(str)
    months: list[dict[str, Any]] = []
    for month, grp in scoped.groupby("race_month", sort=True):
        if grp.empty:
            continue
        row: dict[str, Any] = {
            "month": str(month),
            "n_rows": len(grp),
            "n_races": int(grp["race_id"].nunique()),
        }
        for col in score_cols:
            if col not in grp.columns:
                continue
            metrics = _safe_score_metrics(grp, col)
            row[f"{col}_ece_pt"] = metrics.get("ece_pt")
            row[f"{col}_win_auc"] = metrics.get("win_auc")
        ev_bias = evaluate_ev_odds_band_bias(
            grp, score_col=DEPLOY_CALIBRATED_COLUMN if DEPLOY_CALIBRATED_COLUMN in grp.columns else score_cols[0]
        )
        slice_row = next((s for s in ev_bias.get("slices", []) if s.get("slice") == "comparison_full"), {})
        ev_bands = slice_row.get("ev_bands")
        if isinstance(ev_bands, list):
            for band_row in ev_bands:
                if not isinstance(band_row, dict):
                    continue
                if band_row.get("band") == "1.25+":
                    row["ev_125_flat_roi_pct"] = band_row.get("flat_bet_roi_pct")
                    row["ev_125_gap_pt"] = band_row.get("calibration_gap_pt")
        months.append(row)

    year_2025 = [m for m in months if str(m.get("month", "")).startswith("2025")]
    year_2026 = [m for m in months if str(m.get("month", "")).startswith("2026")]
    drift_summary = {
        "months_2025": len(year_2025),
        "months_2026": len(year_2026),
        "worst_2025_ev125_roi_pct": min(
            [m.get("ev_125_flat_roi_pct") for m in year_2025 if isinstance(m.get("ev_125_flat_roi_pct"), (int, float))],
            default=None,
        ),
        "worst_2026_ev125_roi_pct": min(
            [m.get("ev_125_flat_roi_pct") for m in year_2026 if isinstance(m.get("ev_125_flat_roi_pct"), (int, float))],
            default=None,
        ),
    }
    return {"months": months, "drift_summary": drift_summary}


def build_hypothesis_inventory(
    *,
    layer1_config_path: Path = DEFAULT_LAYER1_CONFIG,
) -> dict[str, Any]:
    """H1〜H5 · H9 の設定フラグと manifest 列数を棚卸しする."""
    if not layer1_config_path.is_file():
        msg = f"Layer1 設定が無い: {layer1_config_path}"
        raise FileNotFoundError(msg)
    manifest = build_layer1_window_manifest(window="l4_phase1", config_path=layer1_config_path)
    from vanguard.analysis.profitability_runner import load_config

    cfg = load_config(layer1_config_path)
    flag_map = {
        "include_rest_pattern": cfg.run.include_rest_pattern,
        "include_interval_days": cfg.model.include_interval_days,
        "include_course_features": cfg.run.include_course_features,
        "include_distance_change_signed": cfg.run.include_distance_change_signed,
        "include_optional_joins": cfg.run.include_optional_joins,
        "include_expanded_stats": cfg.run.include_expanded_stats,
        "include_structured_comment_features": cfg.run.include_structured_comment_features,
        "include_prev_time_delta": cfg.run.include_prev_time_delta,
        "include_prev_last_3f": cfg.model.include_prev_last_3f,
        "include_prev_scalar_block": cfg.model.include_prev_scalar_block,
    }
    rows: list[dict[str, Any]] = []
    for hypo in HYPOTHESIS_ROWS:
        flags = [f.strip() for f in hypo["config_flags"].split(",") if f.strip()]
        flag_status = {flag: flag_map.get(flag) for flag in flags if flag in flag_map}
        rows.append(
            {
                "id": hypo["id"],
                "title": hypo["title"],
                "ablation": hypo["ablation"],
                "config_flags": flag_status,
                "phase1_status": _hypothesis_phase1_status(hypo["id"]),
            }
        )
    return {
        "layer1_config_path": str(layer1_config_path),
        "manifest": manifest,
        "hypotheses": rows,
    }


def _hypothesis_phase1_status(hypothesis_id: str) -> str:
    if hypothesis_id == "H10":
        return "executed_monthly_drift"
    if hypothesis_id in {"H6", "H7"}:
        return "executed_calibration_ab"
    if hypothesis_id == "H8":
        return "executed_decision_roi"
    if hypothesis_id in {"H1", "H2", "H3", "H4", "H5", "H9"}:
        return "inventory_only_phase1"
    return "planned"


def _fit_preset_proxy_calibrator(
    full_frame: pd.DataFrame,
    purchased: pd.DataFrame,
    preset_key: PresetKey,
    *,
    train_start: str | None,
    train_end: str,
    method: DeployCalibrationMethod = "isotonic",
) -> tuple[Any, str, int]:
    """購入馬キー（不足時はオッズ帯 proxy）で isotonic を fit する."""
    train_all = slice_frame(full_frame, start=train_start, end=train_end)
    keys = _horse_keys_from_purchased(purchased)
    train = _filter_rows_by_horse_keys(train_all, keys)
    fit_mode = "purchased_horse_keys"
    if len(train) < 50:
        train = train_all.loc[_odds_proxy_mask(train_all, preset_key)]
        fit_mode = f"odds_proxy_{preset_key}"
    if len(train) < 50:
        msg = f"校正 fit 行数不足: preset={preset_key}, n={len(train)}"
        raise ValueError(msg)
    model = fit_full_deploy_calibrator(train, method=method)
    return model, fit_mode, len(train)


def evaluate_preset_calibration_ab(
    full_frame: pd.DataFrame,
    purchased_by_preset: dict[PresetKey, pd.DataFrame],
    *,
    eval_start: str = DEFAULT_COMPARISON_START,
    eval_end: str = DEFAULT_COMPARISON_END,
    method: DeployCalibrationMethod = "isotonic",
) -> dict[str, Any]:
    """H6: 枠別 proxy 校正 A/B."""
    global_recal = evaluate_recalibration_scenarios(
        full_frame,
        eval_start=eval_start,
        eval_end=eval_end,
        method=method,
    )
    preset_rows: list[dict[str, Any]] = []
    for preset_key in ("standard", "focus", "defensive"):
        purchased = purchased_by_preset[preset_key]
        preset_scenarios: list[dict[str, Any]] = []
        for window_key, (train_start, train_end) in PRESET_PROXY_TRAIN_WINDOWS.items():
            try:
                model, fit_mode, train_rows = _fit_preset_proxy_calibrator(
                    full_frame,
                    purchased,
                    preset_key,
                    train_start=train_start,
                    train_end=train_end,
                    method=method,
                )
            except ValueError as exc:
                preset_scenarios.append({"window_key": window_key, "error": str(exc)})
                continue
            raw = pd.to_numeric(full_frame[DEPLOY_PROBA_COLUMN], errors="coerce").fillna(0.0).to_numpy()
            calibrated = apply_full_deploy_calibrator(raw, calibrator=model, method=method)
            out_col = f"pred_preset_{preset_key}_{window_key}"
            work = full_frame.copy()
            work[out_col] = calibrated
            eval_subset = slice_frame(work, start=eval_start, end=eval_end)
            year_2025 = slice_frame(eval_subset, start="2025-01-01", end="2025-12-31")
            metrics_2025 = evaluate_deploy_score_column(year_2025, score_col=out_col)
            ev_bias = evaluate_ev_odds_band_bias(year_2025, score_col=out_col)
            ev_125 = _band_lookup_ev(ev_bias, "year_2025", "1.25+")
            preset_scenarios.append(
                {
                    "window_key": window_key,
                    "train_window": {"start": train_start, "end": train_end},
                    "fit_mode": fit_mode,
                    "train_rows": train_rows,
                    "score_col": out_col,
                    "year_2025_ece_pt": metrics_2025.get("ece_pt"),
                    "year_2025_ev125_roi_pct": ev_125.get("flat_bet_roi_pct") if ev_125 else None,
                    "year_2025_ev125_gap_pt": ev_125.get("calibration_gap_pt") if ev_125 else None,
                }
            )
        preset_rows.append(
            {
                "preset_key": preset_key,
                "ui_label": PRESET_UI_LABELS[preset_key],
                "scenarios": preset_scenarios,
            }
        )
    return {"global_recalibration": global_recal, "preset_proxy_scenarios": preset_rows}


def _band_lookup_ev(ev_bias: dict[str, Any], slice_key: str, band: str) -> dict[str, Any] | None:
    for sl in ev_bias.get("slices", []):
        if not isinstance(sl, dict) or sl.get("slice") != slice_key:
            continue
        bands = sl.get("ev_bands")
        if not isinstance(bands, list):
            return None
        for row in bands:
            if isinstance(row, dict) and row.get("band") == band:
                return cast(dict[str, Any], row)
    return None


def _fit_odds_band_scales(
    frame: pd.DataFrame,
    *,
    score_col: str,
    train_start: str | None,
    train_end: str,
) -> dict[str, float]:
    train = slice_frame(frame, start=train_start, end=train_end)
    p = pd.to_numeric(train[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    odds = pd.to_numeric(train["odds"], errors="coerce").fillna(0.0)
    y = pd.to_numeric(train["target_win"], errors="coerce").fillna(0).astype(int)
    bands = _assign_band(odds, ODDS_BAND_EDGES, ODDS_BAND_LABELS)
    scales: dict[str, float] = {}
    for band_label in ODDS_BAND_LABELS:
        mask = bands == band_label
        if not mask.any():
            scales[band_label] = 1.0
            continue
        pred_mean = float(p.loc[mask].mean())
        actual = float(y.loc[mask].mean())
        scales[band_label] = float(actual / pred_mean) if pred_mean > 1e-6 else 1.0
    return scales


def _apply_odds_band_scales(
    frame: pd.DataFrame,
    *,
    score_col: str,
    scales: dict[str, float],
    output_col: str,
) -> pd.DataFrame:
    work = frame.copy()
    p = pd.to_numeric(work[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    odds = pd.to_numeric(work["odds"], errors="coerce").fillna(0.0)
    bands = _assign_band(odds, ODDS_BAND_EDGES, ODDS_BAND_LABELS)
    scaled = p.copy()
    for band_label, factor in scales.items():
        mask = bands == band_label
        scaled.loc[mask] = np.clip(scaled.loc[mask] * factor, 1e-6, 1.0 - 1e-6)
    work[output_col] = scaled
    return work


def evaluate_odds_band_scale_ab(
    frame: pd.DataFrame,
    *,
    eval_start: str = DEFAULT_COMPARISON_START,
    eval_end: str = DEFAULT_COMPARISON_END,
    base_score_col: str = DEPLOY_CALIBRATED_COLUMN,
) -> dict[str, Any]:
    """H7: オッズ帯別スケール A/B（校正後スコアに帯別倍率を適用）."""
    if base_score_col not in frame.columns:
        calibrated = slice_frame(frame, start=eval_start, end=eval_end)
        work = calibrated.copy()
        if DEPLOY_CALIBRATED_COLUMN not in work.columns:
            from vanguard.analysis.stage1_deploy_calibration import apply_foldwise_deploy_calibration

            work = apply_foldwise_deploy_calibration(work)
        base_score_col = DEPLOY_CALIBRATED_COLUMN
    else:
        work = frame.copy()

    scenarios: list[dict[str, Any]] = []
    for window_key, (train_start, train_end) in PRESET_PROXY_TRAIN_WINDOWS.items():
        scales = _fit_odds_band_scales(
            work,
            score_col=base_score_col,
            train_start=train_start,
            train_end=train_end,
        )
        out_col = f"pred_odds_scaled_{window_key}"
        scaled_frame = _apply_odds_band_scales(work, score_col=base_score_col, scales=scales, output_col=out_col)
        eval_subset = slice_frame(scaled_frame, start=eval_start, end=eval_end)
        year_2025 = slice_frame(eval_subset, start="2025-01-01", end="2025-12-31")
        metrics = evaluate_deploy_score_column(year_2025, score_col=out_col)
        ev_bias = evaluate_ev_odds_band_bias(year_2025, score_col=out_col)
        ev_125 = _band_lookup_ev(ev_bias, "comparison_full", "1.25+")
        scenarios.append(
            {
                "window_key": window_key,
                "train_window": {"start": train_start, "end": train_end},
                "odds_band_scales": scales,
                "score_col": out_col,
                "year_2025_ece_pt": metrics.get("ece_pt"),
                "year_2025_ev125_roi_pct": ev_125.get("flat_bet_roi_pct") if ev_125 else None,
            }
        )
    baseline_year_2025 = slice_frame(work, start="2025-01-01", end="2025-12-31")
    baseline_metrics = evaluate_deploy_score_column(baseline_year_2025, score_col=base_score_col)
    baseline_ev = evaluate_ev_odds_band_bias(baseline_year_2025, score_col=base_score_col)
    baseline_125 = _band_lookup_ev(baseline_ev, "comparison_full", "1.25+")
    return {
        "base_score_col": base_score_col,
        "baseline_year_2025_ece_pt": baseline_metrics.get("ece_pt"),
        "baseline_year_2025_ev125_roi_pct": baseline_125.get("flat_bet_roi_pct") if baseline_125 else None,
        "scenarios": scenarios,
    }


def _train_decision_and_score_all(
    decision_df: pd.DataFrame,
    *,
    random_state: int = 42,
    feature_set: Literal["v0_2"] = "v0_2",
) -> tuple[pd.Series, dict[str, Any]]:
    """group_race_id 分割で学習し、全行に decision proba を付与する."""
    feat_cols = _columns_for_feature_set(feature_set)
    validate_decision_frame(decision_df, feature_set=feature_set)
    profit = pd.to_numeric(decision_df[LABEL_REALIZED_PROFIT_UNITS], errors="coerce")
    y = (profit > 0.0).astype(int)
    if int(y.nunique()) < 2:
        return pd.Series(0.5, index=decision_df.index), {"status": "single_class", "n_rows": len(decision_df)}

    x_mat = _prepare_feature_matrix(decision_df, feature_set=feature_set)
    groups = _race_id_group_series(decision_df).to_numpy()
    train_idx, test_idx, split_trial = _group_train_test_indices(groups, y, test_size=0.25, random_state=random_state)
    clf = lgb.LGBMClassifier(n_estimators=100, random_state=random_state, verbose=-1)
    clf.fit(x_mat.iloc[train_idx], y.iloc[train_idx])
    proba = clf.predict_proba(x_mat)[:, 1]
    train_info: dict[str, Any] = {
        "status": "ok",
        "split_trial": split_trial,
        "n_train": len(train_idx),
        "n_test": len(test_idx),
        "feature_columns": list(feat_cols),
    }
    return pd.Series(proba, index=decision_df.index), train_info


def _purchased_recovery_pct(purchased: pd.DataFrame) -> float | None:
    summary = _summarize_simulation_tickets(purchased)
    roi = summary.get("roi")
    if not isinstance(roi, (int, float)):
        return None
    return float(roi) * 100.0


def evaluate_decision_purchased_roi(
    oof_path: Path,
    purchased_by_preset: dict[PresetKey, pd.DataFrame],
    *,
    random_state: int = 42,
    decision_threshold: float = 0.5,
) -> dict[str, Any]:
    """H8: Decision v0_2 スコアを購入キャッシュにマージし ROI を比較する."""
    raw = pd.read_csv(oof_path)
    dates = pd.to_datetime(raw["race_date"], errors="coerce")
    mask = (dates >= pd.Timestamp(PERFORMANCE_TEST_START)) & (dates <= pd.Timestamp(PERFORMANCE_TEST_END))
    scoped = raw.loc[mask].copy()
    if "pred_proba_deploy_calibrated" in scoped.columns:
        scoped["pred_proba"] = pd.to_numeric(scoped["pred_proba_deploy_calibrated"], errors="coerce")
    elif "pred_proba_calibrated" in scoped.columns:
        scoped["pred_proba"] = pd.to_numeric(scoped["pred_proba_calibrated"], errors="coerce")
    else:
        scoped["pred_proba"] = pd.to_numeric(scoped.get("pred_proba"), errors="coerce")

    decision_df = build_decision_dataset_from_predictions(scoped, include_v0_2_extras=True)
    if decision_df.empty:
        msg = "Decision データセットが空"
        raise ValueError(msg)

    proba_series, train_info = _train_decision_and_score_all(decision_df, random_state=random_state)
    decision_scored = decision_df.copy()
    decision_scored["decision_proba"] = proba_series

    preset_results: list[dict[str, Any]] = []
    for preset_key in ("standard", "focus", "defensive"):
        purchased = purchased_by_preset[preset_key].copy()
        purchased["race_id"] = purchased["race_id"].astype(str)
        purchased["horse_number"] = pd.to_numeric(purchased["horse_number"], errors="coerce").astype(int)
        merge_keys = decision_scored[["race_id", "horse_number", "decision_proba"]].copy()
        merge_keys["race_id"] = merge_keys["race_id"].astype(str)
        merged = purchased.merge(merge_keys, on=["race_id", "horse_number"], how="left")
        coverage = float(merged["decision_proba"].notna().mean()) if len(merged) else 0.0
        filtered = merged.loc[
            pd.to_numeric(merged["decision_proba"], errors="coerce").fillna(0.0) >= decision_threshold
        ]
        slices: list[dict[str, Any]] = []
        for slice_def in (
            {"slice_id": "year_2025", "start": "2025-01-01", "end": "2025-12-31"},
            {"slice_id": "year_2026_ytd", "start": "2026-01-01", "end": PERFORMANCE_TEST_END},
            {"slice_id": "overall", "start": PERFORMANCE_TEST_START, "end": PERFORMANCE_TEST_END},
        ):
            base_slice = _slice_tickets(merged, start=slice_def["start"], end=slice_def["end"])
            filt_slice = _slice_tickets(filtered, start=slice_def["start"], end=slice_def["end"])
            slices.append(
                {
                    "slice_id": slice_def["slice_id"],
                    "baseline_roi_pct": _purchased_recovery_pct(base_slice),
                    "decision_filtered_roi_pct": _purchased_recovery_pct(filt_slice),
                    "baseline_n_bets": len(base_slice),
                    "decision_filtered_n_bets": len(filt_slice),
                }
            )
        preset_results.append(
            {
                "preset_key": preset_key,
                "ui_label": PRESET_UI_LABELS[preset_key],
                "decision_merge_coverage_pct": coverage * 100.0,
                "decision_threshold": decision_threshold,
                "slices": slices,
            }
        )

    return {
        "oof_path": str(oof_path),
        "decision_rows": len(decision_df),
        "train_info": train_info,
        "presets": preset_results,
    }


def build_l4_wf_shift_design(
    *,
    layer1_config_path: Path = DEFAULT_L4_WF_TRAIN_CONFIG,
) -> dict[str, Any]:
    """FPA011 とは異なる L4 WF 再学習設計を文書化する."""
    return {
        "forbidden_patterns": [
            "pre2025_single_fold_only_like_fpa011",
            "milp_focus_optuna_v5_plus_same_shape",
            "ticket_gates_before_milp",
        ],
        "validation_includes_2025": True,
        "fold_strategy": "walk_forward_multi_fold_with_2025_in_validation",
        "reference_layer1_config": str(layer1_config_path),
        "model_column_gate": {
            "deploy_column_alignment": "production_70_columns",
            "rescore_failure_rate_max_pct": 0.0,
            "audit_races": EXPECTED_AUDIT_RACES,
        },
        "adoption_criteria": [
            "2025_full_year_non_inferior_required",
            "overall_improvement_or_one_preset_plus_3pt_roi",
            "2026_ytd_degradation_within_5pt",
        ],
        "calibration_strategy": "per_preset_isotonic_ab_then_milp_reaudit",
        "cost_estimate_scenario_key": "l4_wf_shift_rescore_audit",
        "notes": [
            "Phase 1 は inventory + 校正/Decision カウンターファクト。フル WF は Phase 1 合議後。",
            "本番 TOML 自動反映禁止。",
        ],
    }


def evaluate_phase1_exit_gates(
    *,
    rescore_gate: dict[str, Any],
    decision_roi_h8: dict[str, Any],
    phase0_baseline_2025: dict[PresetKey, float] = PHASE0_BASELINE_2025_ROI_PCT,
) -> dict[str, Any]:
    """Phase 1 出口ゲートの機械判定（ROI ゲートは参考 · WF 未実施のため pass は限定的）."""
    gate1_pass = bool(rescore_gate.get("pass"))
    roi_deltas: list[dict[str, Any]] = []
    improvements: list[str] = []
    degradations_2026: list[str] = []

    for preset_block in decision_roi_h8.get("presets", []):
        if not isinstance(preset_block, dict):
            continue
        preset_key_raw = str(preset_block.get("preset_key", ""))
        if preset_key_raw not in phase0_baseline_2025:
            continue
        preset_key = cast(PresetKey, preset_key_raw)
        baseline_2025 = phase0_baseline_2025[preset_key]
        slices = preset_block.get("slices", [])
        if not isinstance(slices, list):
            continue
        year_2025 = next((s for s in slices if isinstance(s, dict) and s.get("slice_id") == "year_2025"), None)
        year_2026 = next((s for s in slices if isinstance(s, dict) and s.get("slice_id") == "year_2026_ytd"), None)
        overall = next((s for s in slices if isinstance(s, dict) and s.get("slice_id") == "overall"), None)
        if isinstance(year_2025, dict):
            dec_roi = year_2025.get("decision_filtered_roi_pct")
            if isinstance(dec_roi, (int, float)):
                delta = float(dec_roi) - baseline_2025
                roi_deltas.append(
                    {"preset_key": preset_key, "delta_vs_phase0_2025_pct": delta, "decision_roi_pct": dec_roi}
                )
                if delta >= 3.0:
                    improvements.append(preset_key)
        if isinstance(year_2026, dict) and isinstance(overall, dict):
            y6 = year_2026.get("baseline_roi_pct")
            ov = overall.get("baseline_roi_pct")
            if isinstance(y6, (int, float)) and isinstance(ov, (int, float)) and float(y6) < float(ov) - 5.0:
                degradations_2026.append(preset_key)

    gate2_pass = len(improvements) >= 1
    gate3_pass = len(degradations_2026) == 0
    avg_delta = float(np.mean([d["delta_vs_phase0_2025_pct"] for d in roi_deltas])) if roi_deltas else None
    gate2_avg_non_inferior = avg_delta is not None and avg_delta >= -1.0

    return {
        "gate1_rescore_failure_0pct": {"pass": gate1_pass, "detail": rescore_gate},
        "gate2_roi_2025": {
            "pass_one_preset_plus_3pt": gate2_pass,
            "pass_three_preset_avg_non_inferior": gate2_avg_non_inferior,
            "improved_presets": improvements,
            "roi_deltas_decision_filtered": roi_deltas,
            "note": "Decision 閾値フィルタ ROI · MILP 未配線 · 参考判定",
        },
        "gate3_2026_ytd_degradation": {
            "pass_within_5pt": gate3_pass,
            "degraded_presets": degradations_2026,
            "note": "購入キャッシュ baseline ROI の YTD vs 全体比較",
        },
        "phase1_complete": gate1_pass,
        "wf_retrain_required_for_full_pass": True,
    }


def _load_purchased_caches(cache_root: Path) -> dict[PresetKey, pd.DataFrame]:
    out: dict[PresetKey, pd.DataFrame] = {}
    for preset_key, filename in PRESET_CACHE_FILENAMES.items():
        path = cache_root / filename
        if not path.is_file():
            msg = f"購入キャッシュが無い: {path}"
            raise FileNotFoundError(msg)
        out[preset_key] = pd.read_csv(path)
    return out


def render_l4_phase1_markdown(artifact: L4Phase1Artifact) -> str:
    gates = artifact.get("exit_gates", {})
    drift = artifact.get("monthly_drift_h10", {}).get("drift_summary", {})
    lines = [
        "# Stage1 L4 Phase 1 — 能力層検証 — 2026-06-15",
        "",
        "## 要点",
        "",
        "- **目的**: L1〜L4（特徴量 · 校正 · Decision）の Phase 1 カウンターファクトを一括実行する。",
        f"- **status**: {artifact.get('status', '—')}",
        f"- **再スコアゲート**: {gates.get('gate1_rescore_failure_0pct', {}).get('pass', '—')}",
        "",
        "## H10 月次ドリフト（EV1.25+ 最悪月 ROI %）",
        "",
        f"- 2025 最悪月: {drift.get('worst_2025_ev125_roi_pct', '—')}",
        f"- 2026 最悪月: {drift.get('worst_2026_ev125_roi_pct', '—')}",
        "",
        "## 出口ゲート（参考）",
        "",
        f"- Gate2 (+3pt 枠): {gates.get('gate2_roi_2025', {}).get('improved_presets', [])}",
        f"- Gate3 (2026 -5pt): {gates.get('gate3_2026_ytd_degradation', {}).get('pass_within_5pt', '—')}",
        "",
        f"JSON: `{artifact.get('json_path', DEFAULT_JSON)}`",
    ]
    return "\n".join(lines)


def run_l4_phase1_capability(
    *,
    rescore_path: Path = DEFAULT_RESCORE_PATH,
    oof_path: Path = DEFAULT_OOF_PATH,
    cache_root: Path = DEFAULT_CACHE_ROOT,
    layer1_config_path: Path = DEFAULT_LAYER1_CONFIG,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    random_state: int = 42,
) -> L4Phase1Artifact:
    """L4 Phase 1 能力検証バンドルを実行する."""
    frame = load_deploy_rescore_frame(rescore_path)
    purchased_by_preset = _load_purchased_caches(cache_root)

    rescore_gate = evaluate_rescore_gate(frame)
    monthly_drift = evaluate_monthly_score_drift(frame)
    hypothesis_inventory = build_hypothesis_inventory(layer1_config_path=layer1_config_path)
    calibration_ab = evaluate_preset_calibration_ab(frame, purchased_by_preset)
    odds_band_scale = evaluate_odds_band_scale_ab(frame)
    decision_roi = evaluate_decision_purchased_roi(
        oof_path,
        purchased_by_preset,
        random_state=random_state,
    )
    wf_design = build_l4_wf_shift_design(layer1_config_path=layer1_config_path)
    exit_gates = evaluate_phase1_exit_gates(rescore_gate=rescore_gate, decision_roi_h8=decision_roi)

    notes = [
        "Phase 1 は WF 再学習前のカウンターファクト。フル pass は l4_wf_shift_rescore_audit 後。",
        "Decision ROI は閾値フィルタ参考 · MILP 未配線。",
        "本番 TOML 自動反映禁止。",
    ]

    artifact = cast(
        L4Phase1Artifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "experiment_id": EXPERIMENT_ID,
            "approach_version": APPROACH_VERSION,
            "status": "phase1_complete" if exit_gates.get("phase1_complete") else "phase1_partial",
            "audit_window": {
                "start": PERFORMANCE_TEST_START,
                "end": PERFORMANCE_TEST_END,
            },
            "rescore_gate": rescore_gate,
            "monthly_drift_h10": monthly_drift,
            "hypothesis_inventory": hypothesis_inventory,
            "calibration_ab_h6": calibration_ab,
            "odds_band_scale_h7": odds_band_scale,
            "decision_roi_h8": decision_roi,
            "wf_shift_design": wf_design,
            "exit_gates": exit_gates,
            "notes": notes,
        },
    )

    output_root.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_l4_phase1_markdown(artifact), encoding="utf-8")
    artifact["json_path"] = str(json_path)
    artifact["md_path"] = str(md_path)
    logger.info("l4_phase1_capability_complete", json_path=str(json_path), status=artifact["status"])
    return artifact
