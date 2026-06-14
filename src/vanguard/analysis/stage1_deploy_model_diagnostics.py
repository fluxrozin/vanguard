"""deploy Stage1 生モデル (L3) の期間別診断 — ランキング · EV/オッズ帯."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.stage1_deploy_calibration import DEFAULT_COMPARISON_END, DEFAULT_COMPARISON_START
from vanguard.analysis.stage1_deploy_calibration_diagnostics import (
    evaluate_ev_odds_band_bias,
    evaluate_period_calibration_drift,
    load_deploy_rescore_frame,
    slice_frame,
)

logger = structlog.get_logger()

DEFAULT_INPUT_PATH = Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv")
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_model_diagnostics")


def _build_conclusions(
    period_drift: dict[str, Any],
    ev_odds_bias: dict[str, Any],
) -> dict[str, Any]:
    drift = period_drift.get("drift_summary", {})
    if not isinstance(drift, dict):
        drift = {}

    def _ev_roi(slice_key: str) -> float | None:
        for sl in ev_odds_bias.get("slices", []):
            if not isinstance(sl, dict) or sl.get("slice") != slice_key:
                continue
            bands = sl.get("ev_bands")
            if not isinstance(bands, list):
                continue
            for row in bands:
                if isinstance(row, dict) and row.get("band") == "1.25+":
                    roi = row.get("flat_bet_roi_pct")
                    return float(roi) if isinstance(roi, (int, float)) else None
        return None

    auc_delta = drift.get("win_auc_delta_2026_minus_2025")
    ev_2025 = _ev_roi("year_2025")
    ev_2026 = _ev_roi("year_2026_ytd")

    ranking_degraded = isinstance(auc_delta, (int, float)) and float(auc_delta) < -0.005
    ev_underperform = ev_2025 is not None and ev_2025 < 75.0

    return {
        "ranking_degraded_2026_vs_2025": ranking_degraded,
        "drift_summary": drift,
        "ev_band_125_roi_year_2025_pct": ev_2025,
        "ev_band_125_roi_year_2026_ytd_pct": ev_2026,
        "recommended_next_step": (
            "L3 生モデル再学習または特徴量ドリフト調査 (2025 通年 EV1.25+ が 75% 未満)"
            if ev_underperform or ranking_degraded
            else "L3 単独の期間差は限定的。L4 校正 + MILP 是正の組合せを優先"
        ),
    }


def run_deploy_model_diagnostics(
    *,
    input_path: Path = DEFAULT_INPUT_PATH,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    comparison_start: str = DEFAULT_COMPARISON_START,
    comparison_end: str = DEFAULT_COMPARISON_END,
) -> dict[str, Any]:
    """L3 期間別診断を実行し JSON を保存する."""
    frame = load_deploy_rescore_frame(input_path)
    performance = slice_frame(frame, start=comparison_start, end=comparison_end)

    period_drift = evaluate_period_calibration_drift(performance, score_cols=(DEPLOY_PROBA_COLUMN,))
    ev_odds_bias = evaluate_ev_odds_band_bias(performance, score_col=DEPLOY_PROBA_COLUMN)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "input_path": str(input_path),
        "comparison_period": {"start": comparison_start, "end": comparison_end},
        "score_col": DEPLOY_PROBA_COLUMN,
        "period_ranking_drift": period_drift,
        "ev_odds_band_bias": ev_odds_bias,
        "conclusions": _build_conclusions(period_drift, ev_odds_bias),
    }

    output_root.mkdir(parents=True, exist_ok=True)
    json_path = output_root / "stage1_deploy_l3_period_diagnostics.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info("deploy_l3_diagnostics_complete", json_path=str(json_path))
    artifact["json_path"] = str(json_path)
    return artifact
