"""COMP-P2 WP-2: 4961 全窓 + ホールドアウト生存ゲート."""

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
from vanguard.analysis.stage1_comp_p1_archetype_eval import prepare_comp_p1_eval_paths
from vanguard.analysis.stage1_comp_p1_archetype_manifest import HOLDOUT_END, HOLDOUT_START
from vanguard.analysis.stage1_comp_p1_survival_screen import (
    JACCARD_MAX_VS_STANDARD,
    MIN_BETS_FULL_WINDOW,
    MIN_POSITIVE_MONTHS,
    MONTHLY_CORR_MAX_VS_STANDARD,
    PR_TOLERANCE_PCT,
    ROI_FLOOR_PCT,
    _gate_gsurv1,
    _gate_gsurv3,
    _gate_gsurv4,
    _gate_gsurv5,
    _gate_gsurv6,
    _metrics_from_row,
    collect_fixed_standard_purchased,
)
from vanguard.analysis.stage1_comp_p2_def03_eval import (
    collect_comp_p2_def03_purchased,
    evaluate_comp_p2_def03_trial,
    trial_knobs_from_summary,
)
from vanguard.analysis.stage1_comp_p2_def03_layer3_manifest import (
    COMP_P2_LANE_ID,
    COMP_P2_OPTUNA_VARIANT_IDS,
    COMP_P2_REFERENCE_BAND_PCT,
    DEFAULT_BASE_REMEDIATION,
    DEFAULT_MANIFEST_PATH,
    def03_definition,
    load_comp_p2_def03_layer3_manifest,
)
from vanguard.analysis.stage1_comp_p2_def03_optuna import DEFAULT_OUTPUT_ROOT, _output_json_for
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig

logger = structlog.get_logger()

DEFAULT_SURVIVAL_OUTPUT = Path("artifacts/monitoring/comp_p2/comp_p2_def03_survival_screen.json")
DEFAULT_WORK_ROOT = Path("artifacts/monitoring/_work_comp_p2_def03_survival_screen")

TrialSelectionMode = Literal["best_only", "all"]


@dataclass(frozen=True, slots=True)
class CompP2WindowSpec:
    """評価窓."""

    key: str
    start: str
    end: str


COMP_P2_EVAL_WINDOWS: tuple[CompP2WindowSpec, ...] = (
    CompP2WindowSpec("full_audit", PERFORMANCE_TEST_START, PERFORMANCE_TEST_END),
    CompP2WindowSpec("holdout", HOLDOUT_START, HOLDOUT_END),
)


def reference_band_decimal(variant_id: str) -> tuple[float, float]:
    """参戦帯 (小数 · 0-1) を返す."""
    definition = def03_definition(variant_id)
    low_pct, high_pct = COMP_P2_REFERENCE_BAND_PCT[definition.reference_band_key]
    return low_pct / 100.0, high_pct / 100.0


def _gate_gsurv2_variant(purchase_rate: float, *, variant_id: str) -> dict[str, Any]:
    low, high = reference_band_decimal(variant_id)
    tol = PR_TOLERANCE_PCT / 100.0
    passed = (low - tol) <= purchase_rate <= (high + tol)
    return {
        "id": "G-SURV-2",
        "passed": passed,
        "purchase_rate": purchase_rate,
        "band_decimal": [low, high],
        "tolerance_pct": PR_TOLERANCE_PCT,
    }


def evaluate_survival_gates(
    *,
    variant_id: str,
    trial_row: Mapping[str, object],
    full_metrics: Mapping[str, object],
    holdout_metrics: Mapping[str, object],
    full_purchased: pd.DataFrame,
    standard_purchased: pd.DataFrame,
) -> dict[str, Any]:
    """単 trial の生存ゲート判定 (COMP-P2 · variant_id)."""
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
        _gate_gsurv2_variant(as_float(full_metrics["purchase_rate"]) or 0.0, variant_id=variant_id),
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


def _evaluate_trial_on_windows(
    *,
    variant_id: str,
    trial_row: Mapping[str, object],
    eval_mode: str,
    oof_path: Path,
    work_root: Path,
    cfg: LongtermRunConfig,
) -> tuple[dict[str, Any], dict[str, Any], pd.DataFrame, pd.DataFrame]:
    defensive, decouple = trial_knobs_from_summary(trial_row, eval_mode=eval_mode)
    window_metrics: dict[str, Any] = {}
    purchased_by_window: dict[str, pd.DataFrame] = {}

    for window in COMP_P2_EVAL_WINDOWS:
        resolved_work = work_root / variant_id.lower() / f"trial_{trial_row.get('trial', 'x')}" / window.key
        eval_paths, supplements, oof_total = prepare_comp_p1_eval_paths(
            oof_path=oof_path,
            work_root=resolved_work,
            window_start=window.start,
            window_end=window.end,
        )
        row = evaluate_comp_p2_def03_trial(
            variant_id=variant_id,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_total=oof_total,
            cfg=cfg,
            defensive=defensive,
            decouple=decouple,
        )
        purchased = collect_comp_p2_def03_purchased(
            variant_id=variant_id,
            eval_paths=eval_paths,
            supplements=supplements,
            cfg=cfg,
            defensive=defensive,
            decouple=decouple,
        )
        window_metrics[window.key] = _metrics_from_row(row)
        purchased_by_window[window.key] = purchased

    return (
        cast(dict[str, Any], window_metrics["full_audit"]),
        cast(dict[str, Any], window_metrics["holdout"]),
        purchased_by_window["full_audit"],
        purchased_by_window["holdout"],
    )


def run_comp_p2_def03_survival_screen(
    *,
    optuna_root: Path = DEFAULT_OUTPUT_ROOT,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    output_path: Path = DEFAULT_SURVIVAL_OUTPUT,
    oof_path: Path = V2C_CALIBRATED_OOF,
    base_remediation_path: Path = DEFAULT_BASE_REMEDIATION,
    work_root: Path | None = None,
    trial_selection: TrialSelectionMode = "best_only",
    variant_ids: Sequence[str] | None = None,
) -> dict[str, Any]:
    """WP-2: Optuna 代表 trial を 4961 + ホールドアウトで再評価する."""
    manifest = load_comp_p2_def03_layer3_manifest(manifest_path)
    ids = list(variant_ids or COMP_P2_OPTUNA_VARIANT_IDS)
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

    variant_results: dict[str, Any] = {}
    survivors: list[dict[str, Any]] = []

    for variant_id in ids:
        definition = def03_definition(variant_id)
        artifact_path = _output_json_for(variant_id, optuna_root)
        artifact = _load_optuna_artifact(artifact_path)
        trials = _trials_to_screen(artifact, mode=trial_selection)

        trial_rows: list[dict[str, Any]] = []
        for trial_row in trials:
            full_metrics, holdout_metrics, full_purchased, _holdout_purchased = _evaluate_trial_on_windows(
                variant_id=variant_id,
                trial_row=trial_row,
                eval_mode=definition.eval_mode,
                oof_path=oof_path,
                work_root=resolved_work,
                cfg=cfg,
            )
            gate_block = evaluate_survival_gates(
                variant_id=variant_id,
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
                        "variant_id": variant_id,
                        "eval_mode": definition.eval_mode,
                        "reference_band_key": definition.reference_band_key,
                        **gate_block,
                    }
                )

        variant_results[variant_id] = {
            "eval_mode": definition.eval_mode,
            "layer3_seed": definition.seed,
            "optuna_json": str(artifact_path),
            "n_trials_screened": len(trial_rows),
            "n_survived": sum(1 for row in trial_rows if row["survived"]),
            "trials": trial_rows,
        }

    payload: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "comp_p2_def03_survival_screen",
        "lane_id": COMP_P2_LANE_ID,
        "manifest_path": str(manifest_path),
        "trial_selection": trial_selection,
        "windows": {w.key: {"start": w.start, "end": w.end} for w in COMP_P2_EVAL_WINDOWS},
        "gate_thresholds": {
            "roi_floor_pct": ROI_FLOOR_PCT,
            "jaccard_max_vs_standard": JACCARD_MAX_VS_STANDARD,
            "monthly_corr_max_vs_standard": MONTHLY_CORR_MAX_VS_STANDARD,
            "min_bets_full_window": MIN_BETS_FULL_WINDOW,
            "min_positive_months": MIN_POSITIVE_MONTHS,
            "pr_tolerance_pct": PR_TOLERANCE_PCT,
        },
        "fixed_standard": manifest.get("fixed_standard"),
        "variant_results": variant_results,
        "survivors": survivors,
        "n_survivors": len(survivors),
        "production_toml_auto_apply": False,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "comp_p2_survival_screen_complete",
        path=str(output_path),
        n_survivors=len(survivors),
    )
    return payload
