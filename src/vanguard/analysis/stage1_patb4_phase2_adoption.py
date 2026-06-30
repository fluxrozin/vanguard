"""PATB-4 別券種 Phase 2 採用判定と PG-7 探索上限の集計."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

import pandas as pd
import structlog
from scipy import stats

from vanguard.analysis.guide_comparison_statistics import pearson_return_correlation
from vanguard.analysis.object_coercion import as_dict, as_float, as_int
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    apply_preset_postpurchase_gate,
)
from vanguard.analysis.stage1_fpa005_lane_c_closure import _defensive_vs_l4_independence
from vanguard.analysis.stage1_preset_trial_observation import (
    _collect_l4_hybrid_gated_standard,
)
from vanguard.services.preset_trial_runtime import resolve_l4_participation_hybrid_json

logger = structlog.get_logger()

Phase2CriterionStatus = Literal["pass", "fail", "na"]
Patb4AdoptionVerdict = Literal["approved", "rejected"]
S1S2Verdict = Literal["resolved", "triggered", "not_applicable"]

DEFAULT_PG7_GATE_RECOVERY_JSON = Path(
    "artifacts/monitoring/stage1_patb3_defensive_pg7/patb3_gate_recovery.json",
)
DEFAULT_PG7_ROI_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_patb3_defensive_pg7/pg7_defensive_roi_recovery_optuna_hard_gcorr.json",
)
DEFAULT_PG7_BASELINE_JSON = Path(
    "artifacts/monitoring/stage1_patb3_defensive_pg7/patb3_baseline_t17_full_window.json",
)

PHASE2_PR_BAND = (0.10, 0.14)
JACCARD_THRESHOLD = 0.40
CORR_THRESHOLD = 0.40
ROI_THRESHOLD_PCT = 100.0


def _monthly_profit_correlation(tickets_a: pd.DataFrame, tickets_b: pd.DataFrame) -> float | None:
    """レース日次合算の Pearson (race-level が null のときの fallback)."""
    if tickets_a.empty or tickets_b.empty or "race_date" not in tickets_a.columns:
        return None
    if "race_date" not in tickets_b.columns or "profit" not in tickets_a.columns:
        return None
    daily_a = tickets_a.groupby("race_date", observed=True)["profit"].sum()
    daily_b = tickets_b.groupby("race_date", observed=True)["profit"].sum()
    index = daily_a.index.union(daily_b.index)
    a_vals = daily_a.reindex(index, fill_value=0.0).astype(float)
    b_vals = daily_b.reindex(index, fill_value=0.0).astype(float)
    if float(a_vals.std()) < 1e-12 or float(b_vals.std()) < 1e-12:
        return None
    corr, _ = stats.pearsonr(a_vals, b_vals)
    return float(corr) if math.isfinite(corr) else None


def _correlation_with_monthly_fallback(tickets_a: pd.DataFrame, tickets_b: pd.DataFrame) -> float | None:
    """指南書 I02: race-level Pearson · null 時は日次 fallback."""
    corr = pearson_return_correlation(tickets_a, tickets_b)
    if corr is not None:
        return corr
    return _monthly_profit_correlation(tickets_a, tickets_b)


@dataclass(frozen=True, slots=True)
class Phase2Criterion:
    """Phase 2 Done 条件 1 件."""

    criterion_id: str
    label: str
    status: Phase2CriterionStatus
    measured: float | int | str | None
    threshold: str
    note: str


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"JSON が無い: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def _load_pg7_gated_defensive_frame(gate_recovery_json: Path) -> PresetGateConfig:
    payload = _load_json(gate_recovery_json)
    best_trial = as_dict(payload.get("best_trial"))
    gate_raw = best_trial.get("defensive_gate_config")
    if not isinstance(gate_raw, dict):
        msg = "best_trial.defensive_gate_config が無い"
        raise ValueError(msg)
    return PresetGateConfig.from_dict(cast(dict[str, Any], gate_raw))


def scan_pg7_roi_ceiling(
    *,
    gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    roi_optuna_json: Path = DEFAULT_PG7_ROI_OPTUNA_JSON,
) -> dict[str, object]:
    """PG-7 gate / MILP Optuna の trial から ROI 上限を集計する."""
    gate_payload = _load_json(gate_recovery_json)
    gate_summaries = [
        as_dict(item) for item in cast(list[object], gate_payload.get("trial_summaries", [])) if isinstance(item, dict)
    ]
    gate_rois = [float(as_float(s.get("roi_pct"))) for s in gate_summaries if s.get("roi_pct") is not None]
    gate_max = max(gate_rois) if gate_rois else None
    gate_at_target = sum(1 for r in gate_rois if r >= ROI_THRESHOLD_PCT)

    roi_summaries: list[dict[str, object]] = []
    roi_rois: list[float] = []
    if roi_optuna_json.is_file():
        roi_payload = _load_json(roi_optuna_json)
        roi_summaries = [
            as_dict(item)
            for item in cast(list[object], roi_payload.get("trial_summaries", []))
            if isinstance(item, dict)
        ]
        for summary in roi_summaries:
            raw = summary.get("full_window_roi_pct", summary.get("roi_pct"))
            if isinstance(raw, (int, float)) and float(raw) > 0:
                roi_rois.append(float(raw))
    roi_max = max(roi_rois) if roi_rois else None

    combined = [r for r in gate_rois + roi_rois if r > 0]
    overall_max = max(combined) if combined else None
    return {
        "gate_trials": len(gate_summaries),
        "gate_max_roi_pct": gate_max,
        "gate_trials_at_roi_target": gate_at_target,
        "milp_optuna_trials": len(roi_summaries),
        "milp_optuna_max_roi_pct": roi_max,
        "combined_max_roi_pct": overall_max,
        "combined_trials_at_roi_target": sum(1 for r in combined if r >= ROI_THRESHOLD_PCT),
        "roi_target_pct": ROI_THRESHOLD_PCT,
        "ceiling_confirmed": overall_max is not None and overall_max < ROI_THRESHOLD_PCT,
    }


def load_pg7_best_metrics(
    *,
    gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
) -> dict[str, object]:
    """PG-7 gate #77 相当の最良メトリクスを返す."""
    payload = _load_json(gate_recovery_json)
    best_trial = as_dict(payload.get("best_trial"))
    metrics = as_dict(best_trial.get("defensive_metrics"))
    pairwise = as_dict(payload.get("best_pairwise_vs_standard") or best_trial.get("pairwise_vs_standard"))
    overlap = as_dict(pairwise.get("bet_overlap"))
    corr = pairwise.get("return_correlation")
    abs_corr_std: float | None
    if isinstance(corr, (int, float)):
        abs_corr_std = abs(float(corr))
    else:
        gate_cfg = _load_pg7_gated_defensive_frame(gate_recovery_json)
        cache_paths = as_dict(payload.get("cache_paths"))
        defensive_gated = apply_preset_postpurchase_gate(
            pd.read_csv(Path(str(cache_paths["defensive"]))),
            gate_cfg,
        )
        standard_raw = pd.read_csv(Path(str(cache_paths["standard"])))
        computed = _correlation_with_monthly_fallback(defensive_gated, standard_raw)
        abs_corr_std = abs(computed) if computed is not None else None
    gate_trial_raw = best_trial.get("number", best_trial.get("trial_number", 0))
    return {
        "gate_trial_number": as_int(gate_trial_raw),
        "milp_decouple_trial": 17,
        "roi_pct": as_float(metrics.get("overall_recovery_rate_pct", 0.0)),
        "purchase_rate_pct": as_float(metrics.get("purchase_rate", 0.0)) * 100.0,
        "vs_standard_jaccard_pct": as_float(overlap.get("jaccard", 0.0)) * 100.0,
        "vs_standard_abs_corr": abs_corr_std,
        "n_bets": as_int(metrics.get("n_bets", 0)),
    }


def _defensive_vs_l4_correlation(
    *,
    gate_recovery_json: Path,
    l4_hybrid_json: Path | None = None,
) -> dict[str, object]:
    """別券種 PG-7 gate 適用後 vs 機会最大の収益相関を返す."""
    gate_cfg = _load_pg7_gated_defensive_frame(gate_recovery_json)
    payload = _load_json(gate_recovery_json)
    cache_paths = as_dict(payload.get("cache_paths"))
    defensive_gated = apply_preset_postpurchase_gate(
        pd.read_csv(Path(str(cache_paths["defensive"]))),
        gate_cfg,
    )
    hybrid_path = l4_hybrid_json or resolve_l4_participation_hybrid_json()
    l4_gated = _collect_l4_hybrid_gated_standard(l4_hybrid_json=hybrid_path)
    corr = _correlation_with_monthly_fallback(defensive_gated, l4_gated)
    overlap = _defensive_vs_l4_independence(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=hybrid_path,
    )
    return {
        "return_correlation": corr,
        "abs_return_correlation": abs(corr) if corr is not None else None,
        "jaccard": overlap.get("jaccard"),
        "jaccard_pct": float(cast(float, overlap["jaccard"])) * 100.0,
        "phase2_d4_pass": bool(overlap.get("phase2_d4_pass")),
        "phase2_d5_pass": abs(corr) < CORR_THRESHOLD if corr is not None else None,
    }


def evaluate_phase2_done_criteria(
    *,
    gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    l4_hybrid_json: Path | None = None,
) -> list[Phase2Criterion]:
    """Pattern B Phase 2 Done 条件 D1-D5 を評価する."""
    best = load_pg7_best_metrics(gate_recovery_json=gate_recovery_json)
    vs_l4 = _defensive_vs_l4_correlation(gate_recovery_json=gate_recovery_json, l4_hybrid_json=l4_hybrid_json)
    roi = float(cast(float, best["roi_pct"]))
    pr = float(cast(float, best["purchase_rate_pct"]))
    j_std = float(cast(float, best["vs_standard_jaccard_pct"]))
    abs_corr_std = best.get("vs_standard_abs_corr")
    abs_corr_l4 = vs_l4.get("abs_return_correlation")

    pr_low, pr_high = PHASE2_PR_BAND
    return [
        Phase2Criterion(
            criterion_id="D1",
            label="別券種 ROI",
            status="pass" if roi >= ROI_THRESHOLD_PCT else "fail",
            measured=round(roi, 2),
            threshold=f"≥ {ROI_THRESHOLD_PCT:.0f}%",
            note="PG-7 MILP #17 + gate 最良",
        ),
        Phase2Criterion(
            criterion_id="D2",
            label="別券種購入率",
            status="pass" if pr_low * 100 <= pr <= pr_high * 100 else "fail",
            measured=round(pr, 2),
            threshold=f"{pr_low * 100:.0f}〜{pr_high * 100:.0f}%",
            note="",
        ),
        Phase2Criterion(
            criterion_id="D3",
            label="vs 標準 Jaccard",
            status="pass" if j_std < JACCARD_THRESHOLD * 100 else "fail",
            measured=round(j_std, 2),
            threshold=f"< {JACCARD_THRESHOLD * 100:.0f}%",
            note="部分集合脱却済み",
        ),
        Phase2Criterion(
            criterion_id="D4",
            label="vs 機会最大 Jaccard",
            status="pass" if bool(vs_l4.get("phase2_d4_pass")) else "fail",
            measured=round(float(cast(float, vs_l4["jaccard_pct"])), 2),
            threshold=f"< {JACCARD_THRESHOLD * 100:.0f}%",
            note="gate #79 hybrid 正本",
        ),
        Phase2Criterion(
            criterion_id="D5",
            label="|収益相関|",
            status=(
                "pass"
                if isinstance(abs_corr_std, float)
                and abs_corr_std < CORR_THRESHOLD
                and isinstance(abs_corr_l4, float)
                and abs_corr_l4 < CORR_THRESHOLD
                else "fail"
            ),
            measured=f"std={abs_corr_std}, l4={abs_corr_l4}",
            threshold=f"< {CORR_THRESHOLD}",
            note="標準 · 機会最大とのペア",
        ),
    ]


def build_patb4_adoption_verdict(
    *,
    gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    l4_hybrid_json: Path | None = None,
) -> dict[str, object]:
    """PATB-4 採用判定正本を組み立てる."""
    criteria = evaluate_phase2_done_criteria(
        gate_recovery_json=gate_recovery_json,
        l4_hybrid_json=l4_hybrid_json,
    )
    ceiling = scan_pg7_roi_ceiling(gate_recovery_json=gate_recovery_json)
    failed = [c.criterion_id for c in criteria if c.status == "fail"]
    verdict: Patb4AdoptionVerdict = "approved" if not failed else "rejected"
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "patb4_verdict": verdict,
        "phase2_adoption": verdict,
        "adoption_tier": "none" if verdict == "rejected" else "shadow_candidate",
        "failed_criteria": failed,
        "criteria": [
            {
                "criterion_id": c.criterion_id,
                "label": c.label,
                "status": c.status,
                "measured": c.measured,
                "threshold": c.threshold,
                "note": c.note,
            }
            for c in criteria
        ],
        "pg7_best": load_pg7_best_metrics(gate_recovery_json=gate_recovery_json),
        "pg7_roi_ceiling": ceiling,
        "production_toml_auto_apply": False,
        "shadow_manifest_change": False,
    }


def build_s1s2_council_decision(
    *,
    gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    l4_hybrid_json: Path | None = None,
) -> dict[str, object]:
    """Phase 2 停止条件 S1/S2 の合議判定を返す."""
    best = load_pg7_best_metrics(gate_recovery_json=gate_recovery_json)
    ceiling = scan_pg7_roi_ceiling(gate_recovery_json=gate_recovery_json)
    j_std = float(cast(float, best["vs_standard_jaccard_pct"]))
    roi = float(cast(float, best["roi_pct"]))

    s1_status: S1S2Verdict = "resolved" if j_std < 40.0 else "triggered"
    s2_status: S1S2Verdict = "triggered" if ceiling.get("ceiling_confirmed") else "not_applicable"

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "council_date": datetime.now(tz=UTC).date().isoformat(),
        "S1_subset_of_standard": {
            "status": s1_status,
            "label": "100%⊂標準が解消しない",
            "measured_jaccard_pct": j_std,
            "resolution": "PG-7 decouple で Jaccard 2%台 — S1 は解消済み",
        },
        "S2_roi_gcorr_tradeoff": {
            "status": s2_status,
            "label": "ROI≥100% と G-CORR のトレードオフのみ",
            "measured_max_roi_pct": ceiling.get("combined_max_roi_pct"),
            "measured_best_roi_pct": roi,
            "resolution": (
                "160 trial 探索で ROI 上限 90.97% — Tier A 限定 Shadow 継続。券種固定③設計変更は別チケットで合議。"
            ),
        },
        "recommended_next": [
            "PG-7 Shadow 継続（本番 manifest 不変）",
            "券種固定③身分の設計変更チケット起票（S2 フォロー）",
            "PATB-5 は Phase 2 Done まで着手禁止",
        ],
        "production_toml_auto_apply": False,
    }
