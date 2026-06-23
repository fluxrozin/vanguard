"""COMP-P1 WP-2: 4961 全窓 + ホールドアウト生存ゲート."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
)
from vanguard.analysis.guide_comparison_statistics import bet_overlap_metrics, bet_selection_keys
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u1_conservative_preset_adoption_review import monthly_breakdown
from vanguard.analysis.phase_t_u2_diversified_preset_adoption_review import monthly_profit_correlation
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.stage1_comp_p1_archetype_eval import (
    collect_comp_p1_archetype_purchased,
    evaluate_comp_p1_archetype_trial,
    evaluate_l4_hybrid_baseline,
    prepare_comp_p1_eval_paths,
    trial_knobs_from_summary,
)
from vanguard.analysis.stage1_comp_p1_archetype_manifest import (
    COMP_P1_REFERENCE_BAND_PCT,
    DEFAULT_BASE_REMEDIATION,
    DEFAULT_L4_HYBRID_JSON,
    DEFAULT_MANIFEST_PATH,
    DEFAULT_STEADY_REMEDIATION,
    HOLDOUT_END,
    HOLDOUT_START,
    archetype_definition,
    load_comp_p1_archetype_manifest,
)
from vanguard.analysis.stage1_comp_p1_archetype_optuna import DEFAULT_OUTPUT_ROOT, _output_json_for
from vanguard.analysis.stage1_deploy_remediation import load_deploy_remediation_config
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.u4_production_lineup_audit import U4_PRODUCTION_LINEUP_SLOTS, _collect_u4_slot_frames

logger = structlog.get_logger()

DEFAULT_SURVIVAL_OUTPUT = Path("artifacts/monitoring/comp_p1/comp_p1_survival_screen.json")
DEFAULT_WORK_ROOT = Path("artifacts/monitoring/_work_comp_p1_survival_screen")

ROI_FLOOR_PCT = 130.0
JACCARD_MAX_VS_STANDARD = 0.40
MONTHLY_CORR_MAX_VS_STANDARD = 0.40
MIN_BETS_FULL_WINDOW = 100
MIN_POSITIVE_MONTHS = 2
MIN_MONTHS_FOR_CORR = 10
PR_TOLERANCE_PCT = 2.0

TrialSelectionMode = Literal["best_only", "all"]


@dataclass(frozen=True, slots=True)
class CompP1WindowSpec:
    """評価窓."""

    key: str
    start: str
    end: str


COMP_P1_EVAL_WINDOWS: tuple[CompP1WindowSpec, ...] = (
    CompP1WindowSpec("full_audit", PERFORMANCE_TEST_START, PERFORMANCE_TEST_END),
    CompP1WindowSpec("holdout", HOLDOUT_START, HOLDOUT_END),
)


def reference_band_decimal(archetype_id: str) -> tuple[float, float]:
    """参戦帯 (小数 · 0-1) を返す."""
    definition = archetype_definition(archetype_id)
    low_pct, high_pct = COMP_P1_REFERENCE_BAND_PCT[definition.reference_band_key]
    return low_pct / 100.0, high_pct / 100.0


def _load_optuna_artifact(path: Path) -> dict[str, Any]:
    if not path.is_file():
        msg = f"Optuna 成果物が無い: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


def _trials_to_screen(artifact: dict[str, Any], *, mode: TrialSelectionMode) -> list[dict[str, Any]]:
    if mode == "best_only":
        best = artifact.get("best_pick")
        return [cast(dict[str, Any], best)] if isinstance(best, dict) else []
    summaries = artifact.get("trial_summaries", [])
    if not isinstance(summaries, list):
        return []
    return [cast(dict[str, Any], row) for row in summaries if isinstance(row, dict)]


def collect_fixed_standard_purchased(
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    cfg: LongtermRunConfig,
    base_remediation_path: Path = DEFAULT_BASE_REMEDIATION,
) -> pd.DataFrame:
    """固定標準 (U0 積極) の購入 ticket を収集する."""
    remediation = load_deploy_remediation_config(base_remediation_path)
    standard_slot = next(slot for slot in U4_PRODUCTION_LINEUP_SLOTS if slot.key == "standard")
    purchased, _, _, _ = _collect_u4_slot_frames(
        standard_slot,
        window_to_path=eval_paths,
        base_params=load_params_from_toml(cfg.params_toml),
        settlement_supplements=supplements,
        cfg=cfg,
        remediation=remediation,
    )
    return purchased


def _metrics_from_row(row: Mapping[str, object]) -> dict[str, Any]:
    return {
        "purchase_rate": as_float(row["purchase_rate"]) or 0.0,
        "roi_pct": as_float(row["roi_pct"]) or 0.0,
        "total_profit_jpy": as_int(row["total_profit_jpy"]) or 0,
        "n_bets": as_int(row["n_bets"]) or 0,
        "utility_pr_x_excess_roi": as_float(row.get("utility_pr_x_excess_roi")) or 0.0,
    }


def _gate_gsurv1(roi_pct: float) -> dict[str, Any]:
    passed = roi_pct >= ROI_FLOOR_PCT
    return {"id": "G-SURV-1", "passed": passed, "roi_pct": roi_pct, "floor_pct": ROI_FLOOR_PCT}


def _gate_gsurv2(purchase_rate: float, *, archetype_id: str) -> dict[str, Any]:
    low, high = reference_band_decimal(archetype_id)
    tol = PR_TOLERANCE_PCT / 100.0
    passed = (low - tol) <= purchase_rate <= (high + tol)
    return {
        "id": "G-SURV-2",
        "passed": passed,
        "purchase_rate": purchase_rate,
        "band_decimal": [low, high],
        "tolerance_pct": PR_TOLERANCE_PCT,
    }


def _gate_gsurv3(monthly: list[dict[str, object]]) -> dict[str, Any]:
    positive_months = sum(1 for row in monthly if (as_int(row.get("total_profit_jpy")) or 0) > 0)
    passed = positive_months >= MIN_POSITIVE_MONTHS
    return {
        "id": "G-SURV-3",
        "passed": passed,
        "positive_months": positive_months,
        "required": MIN_POSITIVE_MONTHS,
    }


def _gate_gsurv4(n_bets: int) -> dict[str, Any]:
    passed = n_bets >= MIN_BETS_FULL_WINDOW
    return {"id": "G-SURV-4", "passed": passed, "n_bets": n_bets, "required": MIN_BETS_FULL_WINDOW}


def _gate_gsurv5(jaccard: float | None) -> dict[str, Any]:
    passed = jaccard is not None and jaccard <= JACCARD_MAX_VS_STANDARD
    return {
        "id": "G-SURV-5",
        "passed": passed,
        "jaccard_vs_standard": jaccard,
        "max": JACCARD_MAX_VS_STANDARD,
    }


def _gate_gsurv6(monthly_corr: float | None, *, n_months: int) -> dict[str, Any]:
    if monthly_corr is None or n_months < MIN_MONTHS_FOR_CORR:
        return {
            "id": "G-SURV-6",
            "passed": False,
            "monthly_profit_correlation": monthly_corr,
            "n_months": n_months,
            "required_months": MIN_MONTHS_FOR_CORR,
            "reason": "月次共通月不足または分散ゼロ",
        }
    passed = abs(monthly_corr) <= MONTHLY_CORR_MAX_VS_STANDARD
    return {
        "id": "G-SURV-6",
        "passed": passed,
        "monthly_profit_correlation": monthly_corr,
        "max_abs": MONTHLY_CORR_MAX_VS_STANDARD,
        "n_months": n_months,
    }


def evaluate_survival_gates(
    *,
    archetype_id: str,
    trial_row: Mapping[str, object],
    full_metrics: Mapping[str, object],
    holdout_metrics: Mapping[str, object],
    full_purchased: pd.DataFrame,
    standard_purchased: pd.DataFrame,
) -> dict[str, Any]:
    """単 trial の生存ゲート判定."""
    overlap = bet_overlap_metrics(
        bet_selection_keys(full_purchased),
        bet_selection_keys(standard_purchased),
    )
    jaccard = as_float(overlap.get("jaccard"))
    monthly = monthly_breakdown(full_purchased)
    monthly_corr = monthly_profit_correlation(full_purchased, standard_purchased)
    std_monthly = monthly_breakdown(standard_purchased)
    n_months = len({str(row["month"]) for row in monthly} & {str(row["month"]) for row in std_monthly})

    gates_full = [
        _gate_gsurv1(as_float(full_metrics["roi_pct"]) or 0.0),
        _gate_gsurv2(as_float(full_metrics["purchase_rate"]) or 0.0, archetype_id=archetype_id),
        _gate_gsurv3(monthly),
        _gate_gsurv4(as_int(full_metrics["n_bets"]) or 0),
        _gate_gsurv5(jaccard),
        _gate_gsurv6(monthly_corr, n_months=n_months),
    ]
    holdout_gate = _gate_gsurv1(as_float(holdout_metrics["roi_pct"]) or 0.0)
    all_pass = all(g["passed"] for g in gates_full) and holdout_gate["passed"]

    params_raw = trial_row.get("params")
    params = cast(dict[str, object], params_raw) if isinstance(params_raw, dict) else {}
    return {
        "trial": trial_row.get("trial"),
        "params": params,
        "metrics": {"full_audit": dict(full_metrics), "holdout": dict(holdout_metrics)},
        "gates": {
            "full_audit": gates_full,
            "holdout": [holdout_gate],
        },
        "pairwise_vs_standard": {
            **overlap,
            "monthly_profit_correlation": monthly_corr,
            "n_common_months": n_months,
        },
        "survived": all_pass,
        "utility_pr_x_excess_roi": as_float(full_metrics.get("utility_pr_x_excess_roi")) or 0.0,
    }


def _evaluate_trial_on_windows(
    *,
    archetype_id: str,
    trial_row: Mapping[str, object],
    eval_mode: str,
    oof_path: Path,
    work_root: Path,
    cfg: LongtermRunConfig,
    base_remediation_path: Path,
    steady_remediation_path: Path,
    hybrid_json: Path,
) -> tuple[dict[str, Any], dict[str, Any], pd.DataFrame, pd.DataFrame]:
    if eval_mode == "l4_hybrid_baseline":
        row = evaluate_l4_hybrid_baseline(hybrid_json=hybrid_json)
        metrics = _metrics_from_row(row)
        return metrics, metrics, pd.DataFrame(), pd.DataFrame()

    pg8, defensive, gamble_extra = trial_knobs_from_summary(trial_row, eval_mode=eval_mode)
    window_metrics: dict[str, Any] = {}
    purchased_by_window: dict[str, pd.DataFrame] = {}

    for window in COMP_P1_EVAL_WINDOWS:
        resolved_work = work_root / archetype_id.lower() / f"trial_{trial_row.get('trial', 'x')}" / window.key
        eval_paths, supplements, oof_total = prepare_comp_p1_eval_paths(
            oof_path=oof_path,
            work_root=resolved_work,
            window_start=window.start,
            window_end=window.end,
        )
        row = evaluate_comp_p1_archetype_trial(
            archetype_id=archetype_id,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_total=oof_total,
            cfg=cfg,
            base_remediation_path=base_remediation_path,
            steady_remediation_path=steady_remediation_path,
            pg8=pg8,
            defensive=defensive,
            gamble_min_eri_extra=gamble_extra,
        )
        purchased = collect_comp_p1_archetype_purchased(
            archetype_id=archetype_id,
            eval_paths=eval_paths,
            supplements=supplements,
            cfg=cfg,
            base_remediation_path=base_remediation_path,
            steady_remediation_path=steady_remediation_path,
            pg8=pg8,
            defensive=defensive,
            gamble_min_eri_extra=gamble_extra,
        )
        window_metrics[window.key] = _metrics_from_row(row)
        purchased_by_window[window.key] = purchased

    return (
        cast(dict[str, Any], window_metrics["full_audit"]),
        cast(dict[str, Any], window_metrics["holdout"]),
        purchased_by_window["full_audit"],
        purchased_by_window["holdout"],
    )


def run_comp_p1_survival_screen(
    *,
    optuna_root: Path = DEFAULT_OUTPUT_ROOT,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    output_path: Path = DEFAULT_SURVIVAL_OUTPUT,
    oof_path: Path = V2C_CALIBRATED_OOF,
    base_remediation_path: Path = DEFAULT_BASE_REMEDIATION,
    steady_remediation_path: Path = DEFAULT_STEADY_REMEDIATION,
    hybrid_json: Path = DEFAULT_L4_HYBRID_JSON,
    work_root: Path | None = None,
    trial_selection: TrialSelectionMode = "best_only",
    archetype_ids: Sequence[str] | None = None,
) -> dict[str, Any]:
    """WP-2: Optuna 代表 trial を 4961 + ホールドアウトで再評価する."""
    manifest = load_comp_p1_archetype_manifest(manifest_path)
    ids = list(archetype_ids or ["AT-01", "AT-02", "AT-03", "AT-04", "AT-05"])
    resolved_work = work_root or DEFAULT_WORK_ROOT
    cfg = LongtermRunConfig(normalize_budget_jpy=3000, params_toml=DEFAULT_PARAMS_TOML)

    full_paths, full_supplements, _ = prepare_comp_p1_eval_paths(
        oof_path=oof_path,
        work_root=resolved_work / "_standard_full",
        window_start=PERFORMANCE_TEST_START,
        window_end=PERFORMANCE_TEST_END,
    )
    standard_full = collect_fixed_standard_purchased(
        eval_paths=full_paths,
        supplements=full_supplements,
        cfg=cfg,
        base_remediation_path=base_remediation_path,
    )

    archetype_results: dict[str, Any] = {}
    survivors: list[dict[str, Any]] = []

    for archetype_id in ids:
        definition = archetype_definition(archetype_id)
        artifact_path = _output_json_for(archetype_id, optuna_root)
        artifact = _load_optuna_artifact(artifact_path) if artifact_path.is_file() else {}
        trials = _trials_to_screen(artifact, mode=trial_selection)
        if not trials and definition.eval_mode == "l4_hybrid_baseline":
            trials = [evaluate_l4_hybrid_baseline(hybrid_json=hybrid_json)]

        trial_rows: list[dict[str, Any]] = []
        for trial_row in trials:
            full_metrics, holdout_metrics, full_purchased, _holdout_purchased = _evaluate_trial_on_windows(
                archetype_id=archetype_id,
                trial_row=trial_row,
                eval_mode=definition.eval_mode,
                oof_path=oof_path,
                work_root=resolved_work,
                cfg=cfg,
                base_remediation_path=base_remediation_path,
                steady_remediation_path=steady_remediation_path,
                hybrid_json=hybrid_json,
            )
            if definition.eval_mode == "l4_hybrid_baseline":
                gate_block = {
                    "trial": trial_row.get("trial"),
                    "metrics": {"full_audit": full_metrics, "holdout": holdout_metrics},
                    "gates": {
                        "full_audit": [
                            _gate_gsurv1(float(full_metrics["roi_pct"])),
                            _gate_gsurv2(float(full_metrics["purchase_rate"]), archetype_id=archetype_id),
                            _gate_gsurv4(int(full_metrics["n_bets"])),
                        ],
                        "holdout": [],
                    },
                    "pairwise_vs_standard": {"skipped": True, "reason": "AT-04 hybrid JSON · ticket 未収集"},
                    "survived": False,
                    "utility_pr_x_excess_roi": float(full_metrics.get("utility_pr_x_excess_roi", 0.0)),
                    "evaluation_limited": True,
                }
                gate_block["survived"] = all(g["passed"] for g in gate_block["gates"]["full_audit"])
            else:
                gate_block = evaluate_survival_gates(
                    archetype_id=archetype_id,
                    trial_row=trial_row,
                    full_metrics=full_metrics,
                    holdout_metrics=holdout_metrics,
                    full_purchased=full_purchased,
                    standard_purchased=standard_full,
                )
                if gate_block["survived"]:
                    gate_block["ticket_keys"] = sorted(bet_selection_keys(full_purchased))
            trial_rows.append(gate_block)
            if gate_block["survived"]:
                survivors.append(
                    {
                        "archetype_id": archetype_id,
                        "eval_mode": definition.eval_mode,
                        "reference_band_key": definition.reference_band_key,
                        **gate_block,
                    }
                )

        archetype_results[archetype_id] = {
            "eval_mode": definition.eval_mode,
            "optuna_json": str(artifact_path),
            "n_trials_screened": len(trial_rows),
            "n_survived": sum(1 for row in trial_rows if row["survived"]),
            "trials": trial_rows,
        }

    payload: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "comp_p1_survival_screen",
        "lane_id": manifest.get("lane_id"),
        "manifest_path": str(manifest_path),
        "trial_selection": trial_selection,
        "windows": {w.key: {"start": w.start, "end": w.end} for w in COMP_P1_EVAL_WINDOWS},
        "gate_thresholds": {
            "roi_floor_pct": ROI_FLOOR_PCT,
            "jaccard_max_vs_standard": JACCARD_MAX_VS_STANDARD,
            "monthly_corr_max_vs_standard": MONTHLY_CORR_MAX_VS_STANDARD,
            "min_bets_full_window": MIN_BETS_FULL_WINDOW,
            "min_positive_months": MIN_POSITIVE_MONTHS,
            "pr_tolerance_pct": PR_TOLERANCE_PCT,
        },
        "fixed_standard": manifest.get("fixed_standard"),
        "archetype_results": archetype_results,
        "survivors": survivors,
        "n_survivors": len(survivors),
        "production_toml_auto_apply": False,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "comp_p1_survival_screen_complete",
        path=str(output_path),
        n_survivors=len(survivors),
        archetypes=ids,
    )
    return payload
