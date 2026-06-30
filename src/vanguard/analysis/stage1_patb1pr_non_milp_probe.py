"""PATB-1PR WP-4: psych v2 + greedy + gate 非 MILP プローブ."""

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
from vanguard.analysis.guide_comparison_statistics import bet_overlap_metrics, bet_selection_keys
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u4_focus_design_v31 import RACE_BUDGET_JPY
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PERFORMANCE_AUDIT_N_RACES,
    apply_preset_postpurchase_gate,
    evaluate_preset_gated_metrics,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    collect_standard_purchased_with_participation,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    DeployRemediationConfig,
    _prepare_audit_eval_paths,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_l4_gate7d_combo_audit import load_gate7d_bundle_from_json
from vanguard.analysis.stage1_patb1pr_milp_gate_joint_scan import (
    DEFAULT_GATE_TRIALS,
    DEFAULT_PATB1PR_GATE7D_JSON,
    PATB1PR_P1_PR_MIN_PCT,
    PATB1PR_P2_ROI_MIN_PCT,
    _gate7d_json_for_trial,
    _p1_p2_pass,
)
from vanguard.analysis.stage1_preset_trial_observation import (
    steady_trial_bt_psych_profile,
)
from vanguard.services.preset_trial_runtime import load_trial_manifest
from vanguard.services.tactic_profile import StandardPsychProfile

logger = structlog.get_logger()

DEFAULT_PSY_V2_PARTICIPATION_REMEDIATION = Path(
    "artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_psy_v2_participation.json"
)
DEFAULT_STEADY_REMEDIATION = Path("artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json")
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_patb1pr_non_milp_probe")
DEFAULT_OUTPUT_JSON = "stage1_patb1pr_non_milp_probe.json"

PATB1PR_P3_JACCARD_MAX = 0.05


@dataclass(frozen=True, slots=True)
class Patb1prNonMilpProbeConfig:
    """PATB-1PR WP-4 非 MILP プローブの正本メタデータ."""

    lane_id: str = "PATB-1PR-WP4"
    remediation_path: Path = DEFAULT_PSY_V2_PARTICIPATION_REMEDIATION
    psych_profile: StandardPsychProfile = "v2"
    gate7d_json: Path = DEFAULT_PATB1PR_GATE7D_JSON
    gate_trials: tuple[int, ...] = DEFAULT_GATE_TRIALS
    steady_remediation_path: Path = DEFAULT_STEADY_REMEDIATION
    output_root: Path = DEFAULT_OUTPUT_ROOT
    output_json: str = DEFAULT_OUTPUT_JSON


def _overlap_vs_reference(
    probe_gated: pd.DataFrame,
    reference: pd.DataFrame,
    *,
    label: str,
) -> dict[str, Any]:
    overlap = bet_overlap_metrics(bet_selection_keys(probe_gated), bet_selection_keys(reference))
    jaccard_raw = overlap.get("jaccard")
    jaccard = float(jaccard_raw) if isinstance(jaccard_raw, (int, float)) else 0.0
    return {
        "reference": label,
        "jaccard": jaccard,
        "jaccard_pct": jaccard * 100.0,
        "overlap_n": overlap.get("overlap_n"),
        "keys_probe": overlap.get("keys_a"),
        "keys_reference": overlap.get("keys_b"),
        "p3_pass": jaccard < PATB1PR_P3_JACCARD_MAX,
    }


def _normalize_budget_from_remediation_json(path: Path) -> int:
    if not path.is_file():
        return RACE_BUDGET_JPY
    raw = json.loads(path.read_text(encoding="utf-8"))
    standard = raw.get("standard")
    if not isinstance(standard, dict):
        return RACE_BUDGET_JPY
    levers = standard.get("portfolio_levers")
    if isinstance(levers, dict) and isinstance(levers.get("normalize_budget_jpy"), (int, float)):
        return int(levers["normalize_budget_jpy"])
    return RACE_BUDGET_JPY


def _selector_mode_from_remediation_json(path: Path) -> str | None:
    if not path.is_file():
        return None
    raw = json.loads(path.read_text(encoding="utf-8"))
    standard = raw.get("standard")
    if isinstance(standard, dict) and isinstance(standard.get("selector_mode"), str):
        return standard["selector_mode"]
    return None


def _collect_probe_raw_purchased(
    remediation: DeployRemediationConfig,
    *,
    psych_profile: StandardPsychProfile,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path,
    normalize_budget_jpy: int,
) -> pd.DataFrame:
    if remediation.standard is None:
        msg = "probe remediation.standard が無い"
        raise ValueError(msg)
    return collect_standard_purchased_with_participation(
        remediation.standard,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
        max_races_per_window=0,
        standard_psych_profile=psych_profile,
        force_milp=False,
    )


def _collect_steady_reference(
    remediation_path: Path,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path,
) -> pd.DataFrame:
    manifest = load_trial_manifest()
    trial_presets = cast(dict[str, Any], manifest["trial_presets"])
    steady_block = cast(dict[str, Any], trial_presets["steady"])
    remediation = load_deploy_remediation_config(remediation_path)
    if remediation.standard is None:
        msg = f"堅実 remediation.standard が無い: {remediation_path}"
        raise ValueError(msg)
    psych = steady_trial_bt_psych_profile(steady_block)
    return collect_standard_purchased_with_participation(
        remediation.standard,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=0,
        standard_psych_profile=psych,
        force_milp=False,
    )


def run_patb1pr_non_milp_probe(
    config: Patb1prNonMilpProbeConfig | None = None,
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path | None = None,
) -> dict[str, Any]:
    """psych v2 + greedy + gate の非 MILP プローブを実行する."""
    cfg = config or Patb1prNonMilpProbeConfig()
    resolved_output = cfg.output_root
    resolved_output.mkdir(parents=True, exist_ok=True)
    resolved_work = work_root or (resolved_output / "_work")

    eval_paths, supplements, _ = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=resolved_work,
    )

    probe_remediation = load_deploy_remediation_config(cfg.remediation_path)
    probe_normalize = _normalize_budget_from_remediation_json(cfg.remediation_path)
    raw_probe = _collect_probe_raw_purchased(
        probe_remediation,
        psych_profile=cfg.psych_profile,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        normalize_budget_jpy=probe_normalize,
    )
    steady_ref = _collect_steady_reference(
        cfg.steady_remediation_path,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
    )

    production_remediation = load_deploy_remediation_config(cfg.steady_remediation_path)
    production_standard = _collect_probe_raw_purchased(
        production_remediation,
        psych_profile="v1",
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        normalize_budget_jpy=RACE_BUDGET_JPY,
    )

    milp_l4_gated: pd.DataFrame | None = None
    try:
        from vanguard.analysis.stage1_preset_trial_observation import (
            DEFAULT_L4_HYBRID_JSON,
            _collect_l4_hybrid_gated_standard,
        )
        from vanguard.services.preset_trial_runtime import load_trial_manifest

        manifest = load_trial_manifest()
        trial_presets = cast(dict[str, Any], manifest["trial_presets"])
        l4_block = cast(dict[str, Any], trial_presets["l4_participation"])
        hybrid_json = Path(str(l4_block.get("hybrid_json", DEFAULT_L4_HYBRID_JSON)))
        milp_l4_gated = _collect_l4_hybrid_gated_standard(l4_hybrid_json=hybrid_json)
    except (FileNotFoundError, ValueError, KeyError) as exc:
        logger.warning("milp_l4_baseline_skip", error=str(exc))

    gate_rows: list[dict[str, Any]] = []
    for gate_trial in cfg.gate_trials:
        gate_json = _gate7d_json_for_trial(gate_trial, gate7d_json=cfg.gate7d_json)
        gate_configs, gate_meta = load_gate7d_bundle_from_json(gate_json, trial_number=gate_trial)
        gate_config = gate_configs["standard"]
        metrics = evaluate_preset_gated_metrics(
            raw_probe,
            gate_config,
            preset_key="standard",
            n_total_races=PERFORMANCE_AUDIT_N_RACES,
        )
        gated = metrics.slices["overall"]
        purchase_rate_pct = metrics.purchase_rate * 100.0
        roi_pct = float(gated.get("recovery_rate_pct", 0.0))
        passes = _p1_p2_pass(purchase_rate_pct, roi_pct)
        gated_frame = apply_preset_postpurchase_gate(raw_probe, gate_config)
        vs_steady = _overlap_vs_reference(gated_frame, steady_ref, label="steady")
        vs_production = _overlap_vs_reference(gated_frame, production_standard, label="production_standard")
        vs_milp: dict[str, Any] | None = None
        if milp_l4_gated is not None and not milp_l4_gated.empty:
            vs_milp = _overlap_vs_reference(gated_frame, milp_l4_gated, label="milp_l4_participation_baseline")
        p3_pass = vs_steady["p3_pass"] and vs_production["p3_pass"]
        row: dict[str, Any] = {
            "gate_trial": gate_trial,
            "gate7d_optuna_json": str(gate_json),
            "gate_bundle_meta": gate_meta,
            "gate_config": gate_config.to_dict(),
            "raw_n_bets": len(raw_probe),
            "gated_n_bets": metrics.n_bets,
            "purchase_rate_pct": purchase_rate_pct,
            "overall_recovery_rate_pct": roi_pct,
            "slices": metrics.slices,
            "patb1pr_pass": {
                **passes,
                "p3_jaccard": p3_pass,
                "p1_p2_p3_all": passes["p1_p2_both"] and p3_pass,
            },
            "independence": {
                "vs_steady": vs_steady,
                "vs_production_standard": vs_production,
                "vs_milp_l4_baseline": vs_milp,
            },
        }
        gate_rows.append(row)
        logger.info(
            "patb1pr_non_milp_probe_row",
            gate_trial=gate_trial,
            purchase_rate_pct=round(purchase_rate_pct, 2),
            roi_pct=round(roi_pct, 2),
            jaccard_steady_pct=round(float(vs_steady["jaccard_pct"]), 2),
            jaccard_prod_pct=round(float(vs_production["jaccard_pct"]), 2),
            p1_p2_p3=row["patb1pr_pass"]["p1_p2_p3_all"],
        )

    candidates = [row for row in gate_rows if row["patb1pr_pass"]["p1_p2_p3_all"]]
    best_roi_ok = None
    roi_ok = [row for row in gate_rows if row["overall_recovery_rate_pct"] >= PATB1PR_P2_ROI_MIN_PCT]
    if roi_ok:
        best_roi_ok = max(roi_ok, key=lambda row: float(row["purchase_rate_pct"]))

    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "lane_id": cfg.lane_id,
        "method": "patb1pr_non_milp_greedy_probe",
        "architecture": {
            "psych_profile": cfg.psych_profile,
            "selector_mode": _selector_mode_from_remediation_json(cfg.remediation_path),
            "remediation_path": str(cfg.remediation_path),
            "force_milp": False,
            "note": "psy_v2_participation remediation + greedy + gate7d standard slot",
        },
        "evaluation_window": {
            "start": PERFORMANCE_TEST_START,
            "end": PERFORMANCE_TEST_END,
            "n_races": PERFORMANCE_AUDIT_N_RACES,
        },
        "patb1pr_thresholds": {
            "p1_purchase_rate_pct_min_exclusive": PATB1PR_P1_PR_MIN_PCT,
            "p2_roi_pct_min_inclusive": PATB1PR_P2_ROI_MIN_PCT,
            "p3_jaccard_max": PATB1PR_P3_JACCARD_MAX,
        },
        "raw_probe_summary": {
            "n_bets": len(raw_probe),
            "n_races": int(raw_probe["race_id"].nunique()) if not raw_probe.empty else 0,
            "purchase_rate_pct": (
                float(raw_probe["race_id"].nunique()) / PERFORMANCE_AUDIT_N_RACES * 100.0
                if not raw_probe.empty
                else 0.0
            ),
        },
        "gate_rows": gate_rows,
        "p1_p2_p3_candidates": candidates,
        "best_roi_ok_by_standard_pr": best_roi_ok,
        "status": "complete",
    }

    json_path = resolved_output / cfg.output_json
    json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    manifest["json_path"] = str(json_path)
    logger.info(
        "patb1pr_non_milp_probe_complete",
        n_candidates=len(candidates),
        json_path=str(json_path),
    )
    return manifest
