"""L4-WF-3 — 枠別 isotonic A/B + Decision 配線評価."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
)
from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.stage1_deploy_calibration import (
    DEPLOY_CALIBRATED_COLUMN,
    DeployCalibrationMethod,
    apply_full_deploy_calibrator,
)
from vanguard.analysis.stage1_deploy_calibration_diagnostics import slice_frame
from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import PresetKey
from vanguard.analysis.stage1_l4_phase0_preset_failure_dissection import PRESET_UI_LABELS
from vanguard.analysis.stage1_l4_phase1_capability import (
    DEFAULT_CACHE_ROOT,
    EXPECTED_AUDIT_RACES,
    PHASE0_BASELINE_2025_ROI_PCT,
    PRESET_PROXY_TRAIN_WINDOWS,
    PresetProxyTrainWindow,
    _band_lookup_ev,
    _fit_preset_proxy_calibrator,
    _load_purchased_caches,
    evaluate_decision_purchased_roi,
    evaluate_deploy_score_column,
    evaluate_ev_odds_band_bias,
    evaluate_phase1_exit_gates,
    evaluate_rescore_gate,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_WORK_ROOT, build_l4_wf_shift_paths

logger = structlog.get_logger()

WORK_PACKAGE_WF3_ID = "L4-WF-3"
PIPELINE_WF3_REVIEW_ID = "20260617_stage1_l4_wf_shift_wf3"
PRIMARY_PRESET_FOR_OUTPUT: PresetKey = "focus"

_REQUIRED_RESCORE_COLUMNS = (
    "race_id",
    "horse_number",
    "race_date",
    DEPLOY_PROBA_COLUMN,
    "target_win",
    "odds",
)


@dataclass(frozen=True, slots=True)
class L4WfShiftWf3Paths:
    """L4-WF-3 の主要パス."""

    work_root: Path
    rescore_csv: Path
    calibrated_csv: Path
    calibration_ab_json: Path
    wf2_manifest_json: Path
    wf3_manifest_json: Path


def build_l4_wf_shift_wf3_paths(*, work_root: Path = DEFAULT_WORK_ROOT) -> L4WfShiftWf3Paths:
    """L4-WF-3 固有パスを組み立てる."""
    lane_paths = build_l4_wf_shift_paths(work_root=work_root)
    return L4WfShiftWf3Paths(
        work_root=work_root,
        rescore_csv=lane_paths.oof_deploy_rescore_csv,
        calibrated_csv=work_root / "oof_deploy_calibrated_l4_wf.csv",
        calibration_ab_json=work_root / "stage1_l4_wf_calibration_ab.json",
        wf2_manifest_json=lane_paths.wf2_manifest_json,
        wf3_manifest_json=work_root / "stage1_l4_wf_shift_wf3_manifest.json",
    )


def load_l4_wf_rescore_frame(path: Path) -> pd.DataFrame:
    """L4-WF deploy 再スコア CSV を読み込む (fold_id 不要)."""
    if not path.is_file():
        msg = f"再スコア CSV が無い: {path}"
        raise FileNotFoundError(msg)
    frame = pd.read_csv(path)
    missing = [col for col in _REQUIRED_RESCORE_COLUMNS if col not in frame.columns]
    if missing:
        msg = f"再スコア CSV に必須列が不足: {missing}"
        raise ValueError(msg)
    frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
    return frame


def _evaluate_preset_proxy_scenarios(
    full_frame: pd.DataFrame,
    purchased_by_preset: dict[PresetKey, pd.DataFrame],
    *,
    eval_start: str = PERFORMANCE_TEST_START,
    eval_end: str = PERFORMANCE_TEST_END,
    method: DeployCalibrationMethod = "isotonic",
) -> list[dict[str, Any]]:
    """3 系 x 3 学習窓の isotonic proxy A/B を評価する."""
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
    return preset_rows


def select_best_preset_calibration_scenario(
    scenarios: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """2025 ECE 最小の学習窓を選ぶ."""
    eligible = [s for s in scenarios if "error" not in s and isinstance(s.get("year_2025_ece_pt"), (int, float))]
    if not eligible:
        return None
    best = min(eligible, key=lambda s: float(cast(float, s["year_2025_ece_pt"])))
    return {
        "window_key": best["window_key"],
        "train_window": best.get("train_window"),
        "fit_mode": best.get("fit_mode"),
        "train_rows": best.get("train_rows"),
        "year_2025_ece_pt": best.get("year_2025_ece_pt"),
        "year_2025_ev125_roi_pct": best.get("year_2025_ev125_roi_pct"),
        "year_2025_ev125_gap_pt": best.get("year_2025_ev125_gap_pt"),
    }


def apply_selected_preset_calibration(
    full_frame: pd.DataFrame,
    purchased_by_preset: dict[PresetKey, pd.DataFrame],
    *,
    preset_key: PresetKey,
    window_key: PresetProxyTrainWindow,
    method: DeployCalibrationMethod = "isotonic",
) -> pd.DataFrame:
    """選定した枠別 proxy 校正を全行へ適用する."""
    train_start, train_end = PRESET_PROXY_TRAIN_WINDOWS[window_key]
    purchased = purchased_by_preset[preset_key]
    model, fit_mode, train_rows = _fit_preset_proxy_calibrator(
        full_frame,
        purchased,
        preset_key,
        train_start=train_start,
        train_end=train_end,
        method=method,
    )
    raw = pd.to_numeric(full_frame[DEPLOY_PROBA_COLUMN], errors="coerce").fillna(0.0).to_numpy()
    calibrated = apply_full_deploy_calibrator(raw, calibrator=model, method=method)
    work = full_frame.copy()
    work[DEPLOY_CALIBRATED_COLUMN] = calibrated
    work["calibration_preset_key"] = preset_key
    work["calibration_window_key"] = window_key
    work["calibration_fit_mode"] = fit_mode
    work["calibration_train_rows"] = train_rows
    return work


def _assert_wf2_gates_passed(wf2_manifest_path: Path) -> dict[str, Any]:
    if not wf2_manifest_path.is_file():
        msg = f"L4-WF-2 manifest が無い: {wf2_manifest_path}"
        raise FileNotFoundError(msg)
    manifest = json.loads(wf2_manifest_path.read_text(encoding="utf-8"))
    steps = manifest.get("steps", {})
    if not isinstance(steps, dict):
        msg = "L4-WF-2 manifest steps が不正"
        raise ValueError(msg)
    gates = steps.get("gates", {})
    if not isinstance(gates, dict) or not gates.get("pass"):
        msg = "L4-WF-2 ゲート未達のため L4-WF-3 を開始できない"
        raise ValueError(msg)
    return cast(dict[str, Any], gates)


def run_l4_wf_wf3_pipeline(
    *,
    paths: L4WfShiftWf3Paths | None = None,
    cache_root: Path = DEFAULT_CACHE_ROOT,
    random_state: int = 42,
    skip_if_manifest_exists: bool = False,
) -> dict[str, Any]:
    """L4-WF-3 — 枠別 isotonic A/B + Decision 配線評価パイプライン."""
    lane_paths = paths or build_l4_wf_shift_wf3_paths()
    if skip_if_manifest_exists and lane_paths.wf3_manifest_json.is_file():
        existing = json.loads(lane_paths.wf3_manifest_json.read_text(encoding="utf-8"))
        logger.info("l4_wf_wf3_skip_existing", manifest=str(lane_paths.wf3_manifest_json))
        return existing

    wf2_gates = _assert_wf2_gates_passed(lane_paths.wf2_manifest_json)
    frame = load_l4_wf_rescore_frame(lane_paths.rescore_csv)
    purchased_by_preset = _load_purchased_caches(cache_root)

    started_at = datetime.now(tz=UTC).isoformat()
    preset_proxy_scenarios = _evaluate_preset_proxy_scenarios(frame, purchased_by_preset)
    selections: dict[str, Any] = {}
    for preset_block in preset_proxy_scenarios:
        preset_key = str(preset_block.get("preset_key", ""))
        scenarios = preset_block.get("scenarios", [])
        if not isinstance(scenarios, list):
            continue
        selected = select_best_preset_calibration_scenario(cast(list[dict[str, Any]], scenarios))
        if selected is not None:
            selected = {**selected, "preset_key": preset_key}
        selections[preset_key] = selected

    primary_selection = selections.get(PRIMARY_PRESET_FOR_OUTPUT)
    if primary_selection is None or primary_selection.get("window_key") is None:
        msg = f"主系 {PRIMARY_PRESET_FOR_OUTPUT} の校正窓を選定できない"
        raise ValueError(msg)

    calibrated = apply_selected_preset_calibration(
        frame,
        purchased_by_preset,
        preset_key=PRIMARY_PRESET_FOR_OUTPUT,
        window_key=cast(PresetProxyTrainWindow, primary_selection["window_key"]),
    )
    lane_paths.work_root.mkdir(parents=True, exist_ok=True)
    calibrated.to_csv(lane_paths.calibrated_csv, index=False)

    calibration_ab = {
        "preset_proxy_scenarios": preset_proxy_scenarios,
        "selections": selections,
        "primary_output_preset": PRIMARY_PRESET_FOR_OUTPUT,
        "primary_selection": primary_selection,
    }
    lane_paths.calibration_ab_json.write_text(
        json.dumps(calibration_ab, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )

    rescore_gate = evaluate_rescore_gate(frame, expected_races=EXPECTED_AUDIT_RACES)
    decision_roi = evaluate_decision_purchased_roi(
        lane_paths.calibrated_csv,
        purchased_by_preset,
        random_state=random_state,
    )
    exit_gates = evaluate_phase1_exit_gates(
        rescore_gate=rescore_gate,
        decision_roi_h8=decision_roi,
        phase0_baseline_2025=PHASE0_BASELINE_2025_ROI_PCT,
    )

    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "work_package_id": WORK_PACKAGE_WF3_ID,
        "pipeline_review_id": PIPELINE_WF3_REVIEW_ID,
        "wf2_gates_passed": bool(wf2_gates.get("pass")),
        "notes": [
            "L4-WF-3 は枠別 isotonic A/B + Decision v0_2 配線評価。",
            f"校正出力の主系は Tier B 参照の {PRIMARY_PRESET_FOR_OUTPUT}。",
            "本番 TOML 自動反映禁止。",
        ],
        "steps": {
            "calibration_ab": {
                "status": "completed",
                "started_at": started_at,
                "finished_at": datetime.now(tz=UTC).isoformat(),
                "n_presets": len(preset_proxy_scenarios),
                "primary_selection": primary_selection,
                "calibration_ab_json": str(lane_paths.calibration_ab_json),
            },
            "calibrated_oof": {
                "status": "completed",
                "output_csv": str(lane_paths.calibrated_csv),
                "n_rows": len(calibrated),
                "n_races": int(calibrated["race_id"].nunique()),
                "calibrated_column": DEPLOY_CALIBRATED_COLUMN,
            },
            "decision_wiring": {
                "status": decision_roi.get("train_info", {}).get("status", "unknown"),
                "decision_rows": decision_roi.get("decision_rows"),
                "train_info": decision_roi.get("train_info"),
            },
            "exit_gates": exit_gates,
        },
        "paths": {
            "work_root": str(lane_paths.work_root),
            "rescore_csv": str(lane_paths.rescore_csv),
            "calibrated_csv": str(lane_paths.calibrated_csv),
            "calibration_ab_json": str(lane_paths.calibration_ab_json),
        },
    }
    lane_paths.wf3_manifest_json.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info("l4_wf_wf3_pipeline_complete", manifest=str(lane_paths.wf3_manifest_json))
    manifest["manifest_json"] = str(lane_paths.wf3_manifest_json)
    return manifest
