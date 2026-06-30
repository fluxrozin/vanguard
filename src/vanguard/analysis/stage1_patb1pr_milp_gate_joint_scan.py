"""PATB-1PR WP-3: MILP 差し替え x gate7d 束の joint スキャン."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

import pandas as pd
import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    PresetKey,
    ScoringBaseline,
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    evaluate_trial_gate_bundle,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG
from vanguard.analysis.stage1_l4_gate7d_combo_audit import load_gate7d_bundle_from_json
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    load_l4_milp_purchased_cache,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import (
    DEFAULT_STANDARD7A_V7_OPTUNA_JSON,
    SwapPreset,
    collect_phase3_milp_swap_purchased,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_patb1pr_focus_gate_joint")
DEFAULT_OUTPUT_JSON = "stage1_patb1pr_milp_gate_joint_scan.json"
DEFAULT_PATB1PR_GATE7D_JSON = Path(
    "artifacts/monitoring/stage1_patb1pr_l4_gate7d_pr_optuna/stage1_l4_postpurchase_gate_v7_optuna.json"
)
DEFAULT_PATB1_GATE7D_JSON = Path(
    "artifacts/monitoring/stage1_patb1_l4_gate7d_optuna/stage1_l4_postpurchase_gate_v7_optuna.json"
)
DEFAULT_GATE_TRIALS: tuple[int, ...] = (3, 79)
PATB1PR_BASELINE_PR_PCT = 11.79
PATB1PR_BASELINE_ROI_MIN_PCT = 100.0
PATB1PR_P1_PR_MIN_PCT = 11.79
PATB1PR_P2_ROI_MIN_PCT = 100.0

MilpSwapPreset = Literal["standard", "focus"]


@dataclass(frozen=True, slots=True)
class Patb1prJointScanConfig:
    """PATB-1PR MILP x gate joint スキャンの正本メタデータ."""

    lane_id: str = "PATB-1PR-WP3"
    swap_preset: MilpSwapPreset = "standard"
    milp_v7_json: Path = DEFAULT_STANDARD7A_V7_OPTUNA_JSON
    gate7d_json: Path = DEFAULT_PATB1PR_GATE7D_JSON
    gate_trials: tuple[int, ...] = DEFAULT_GATE_TRIALS
    baseline_milp_trial: int = DEFAULT_L4_STANDARD_TRIAL_NUMBER
    output_root: Path = DEFAULT_OUTPUT_ROOT
    output_json: str = DEFAULT_OUTPUT_JSON


def _standard_proxy_purchase_rate_pct(row: dict[str, Any]) -> float | None:
    detail = row.get("detail")
    if not isinstance(detail, dict):
        return None
    purchase_rates = detail.get("purchase_rates")
    if not isinstance(purchase_rates, dict):
        return None
    raw = purchase_rates.get("standard")
    if not isinstance(raw, (int, float)):
        return None
    value = float(raw)
    return value * 100.0 if value <= 1.5 else value


def rank_milp_trials_by_proxy_pr(
    milp_v7_json: Path,
    *,
    include_trials: tuple[int, ...] = (),
) -> list[int]:
    """Optuna JSON の 500 窓 proxy PR で MILP trial を降順に並べる."""
    if not milp_v7_json.is_file():
        msg = f"MILP v7 Optuna JSON が無い: {milp_v7_json}"
        raise FileNotFoundError(msg)
    payload = json.loads(milp_v7_json.read_text(encoding="utf-8"))
    ranked: list[tuple[float, int]] = []
    for row in payload.get("trial_summaries", []):
        if not isinstance(row, dict):
            continue
        trial = int(row.get("trial", -1))
        proxy_pr = _standard_proxy_purchase_rate_pct(row)
        if proxy_pr is None:
            continue
        ranked.append((proxy_pr, trial))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    ordered = [trial for _, trial in ranked]
    for trial in include_trials:
        if trial not in ordered:
            ordered.append(trial)
    return ordered


def resolve_milp_v7_json(swap_preset: MilpSwapPreset) -> Path:
    """swap_preset に応じた v7 Optuna JSON を返す."""
    if swap_preset == "standard":
        return DEFAULT_STANDARD7A_V7_OPTUNA_JSON
    from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import DEFAULT_FOCUS7B_V7_OPTUNA_JSON

    return DEFAULT_FOCUS7B_V7_OPTUNA_JSON


def _gate7d_json_for_trial(gate_trial: int, *, gate7d_json: Path) -> Path:
    if gate_trial == 79 and gate7d_json != DEFAULT_PATB1_GATE7D_JSON:
        patb1 = DEFAULT_PATB1_GATE7D_JSON
        if patb1.is_file():
            return patb1
    return gate7d_json


def _safe_float(value: Any, default: float = 0.0) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    return default


def _evaluate_standard_slot(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
    gate_configs: dict[PresetKey, PresetGateConfig],
    *,
    scoring_baseline: ScoringBaseline,
) -> dict[str, Any]:
    if purchased_by_key["standard"].empty:
        return {
            "standard_metrics": {},
            "purchase_rate_pct": 0.0,
            "overall_recovery_rate_pct": 0.0,
            "n_bets": 0,
            "objective_score": float("-inf"),
            "adoption_tier": "—",
            "pairwise_stats": {},
            "empty_standard_purchased": True,
        }
    metrics_by_preset, pairwise, score, tier = evaluate_trial_gate_bundle(
        purchased_by_key,
        gate_configs,
        objective_mode="v3_g_band",
        scoring_baseline=scoring_baseline,
    )
    metrics_dict = _metrics_to_dict(metrics_by_preset)
    standard = metrics_dict.get("standard", {})
    purchase_rate = _safe_float(standard.get("purchase_rate"))
    return {
        "standard_metrics": standard,
        "purchase_rate_pct": purchase_rate * 100.0,
        "overall_recovery_rate_pct": _safe_float(standard.get("overall_recovery_rate_pct")),
        "n_bets": int(standard.get("n_bets", 0)),
        "objective_score": score,
        "adoption_tier": tier,
        "pairwise_stats": pairwise,
        "empty_standard_purchased": False,
    }


def _p1_p2_pass(purchase_rate_pct: float, overall_recovery_rate_pct: float) -> dict[str, bool]:
    return {
        "p1_purchase_rate": purchase_rate_pct > PATB1PR_P1_PR_MIN_PCT,
        "p2_roi": overall_recovery_rate_pct >= PATB1PR_P2_ROI_MIN_PCT,
        "p1_p2_both": purchase_rate_pct > PATB1PR_P1_PR_MIN_PCT and overall_recovery_rate_pct >= PATB1PR_P2_ROI_MIN_PCT,
    }


def scan_patb1pr_milp_gate_joint(
    config: Patb1prJointScanConfig | None = None,
    *,
    milp_trials: list[int] | None = None,
    l4_cache_root: Path = DEFAULT_L4_CACHE_ROOT,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path | None = None,
    resume: bool = True,
) -> dict[str, Any]:
    """MILP trial x gate trial の joint スキャンを実行する."""
    cfg = config or Patb1prJointScanConfig()
    resolved_milp_json = cfg.milp_v7_json if cfg.milp_v7_json.is_file() else resolve_milp_v7_json(cfg.swap_preset)
    resolved_output = cfg.output_root
    resolved_output.mkdir(parents=True, exist_ok=True)
    resolved_work = work_root or (resolved_output / "_work")
    json_path = resolved_output / cfg.output_json

    existing_rows: list[dict[str, Any]] = []
    completed_keys: set[tuple[int, int]] = set()
    if resume and json_path.is_file():
        prior = json.loads(json_path.read_text(encoding="utf-8"))
        for row in prior.get("scan_rows", []):
            if not isinstance(row, dict):
                continue
            milp_trial = int(row.get("milp_trial", -1))
            gate_trial = int(row.get("gate_trial", -1))
            completed_keys.add((milp_trial, gate_trial))
            existing_rows.append(row)

    if milp_trials is None:
        milp_trials = rank_milp_trials_by_proxy_pr(
            resolved_milp_json,
            include_trials=(cfg.baseline_milp_trial,),
        )

    scoring_baseline = compute_no_gate_baseline_from_cache(load_l4_milp_purchased_cache(l4_cache_root))
    scan_rows = list(existing_rows)
    p1_candidates: list[dict[str, Any]] = []

    for milp_trial in milp_trials:
        swap_preset: SwapPreset = cast(SwapPreset, cfg.swap_preset)
        trial_work = resolved_work / f"{swap_preset}_trial_{milp_trial:03d}"
        purchased_by_key = collect_phase3_milp_swap_purchased(
            swap_preset=swap_preset,
            v7_optuna_json=resolved_milp_json,
            trial_number=milp_trial,
            l4_cache_root=l4_cache_root,
            oof_path=oof_path,
            remediation_config_path=remediation_config_path,
            params_toml=params_toml,
            work_root=trial_work,
        )
        raw_standard_n_bets = len(purchased_by_key["standard"])

        for gate_trial in cfg.gate_trials:
            key = (milp_trial, gate_trial)
            if key in completed_keys:
                continue
            gate_json = _gate7d_json_for_trial(gate_trial, gate7d_json=cfg.gate7d_json)
            gate_configs, gate_meta = load_gate7d_bundle_from_json(gate_json, trial_number=gate_trial)
            evaluated = _evaluate_standard_slot(
                purchased_by_key,
                gate_configs,
                scoring_baseline=scoring_baseline,
            )
            passes = _p1_p2_pass(
                evaluated["purchase_rate_pct"],
                evaluated["overall_recovery_rate_pct"],
            )
            row: dict[str, Any] = {
                "milp_trial": milp_trial,
                "gate_trial": gate_trial,
                "swap_preset": swap_preset,
                "raw_standard_n_bets": raw_standard_n_bets,
                "gate7d_optuna_json": str(gate_json),
                "gate_bundle_meta": gate_meta,
                "standard_metrics": evaluated["standard_metrics"],
                "purchase_rate_pct": evaluated["purchase_rate_pct"],
                "overall_recovery_rate_pct": evaluated["overall_recovery_rate_pct"],
                "n_bets": evaluated["n_bets"],
                "objective_score": evaluated["objective_score"],
                "adoption_tier": evaluated["adoption_tier"],
                "patb1pr_pass": passes,
            }
            scan_rows.append(row)
            completed_keys.add(key)
            if passes["p1_p2_both"]:
                p1_candidates.append(row)
            logger.info(
                "patb1pr_joint_scan_row",
                milp_trial=milp_trial,
                gate_trial=gate_trial,
                purchase_rate_pct=round(evaluated["purchase_rate_pct"], 2),
                roi_pct=round(evaluated["overall_recovery_rate_pct"], 2),
                p1_p2=passes["p1_p2_both"],
            )

            manifest_partial = _build_manifest(
                cfg,
                scan_rows=scan_rows,
                p1_candidates=p1_candidates,
                milp_v7_json=resolved_milp_json,
                milp_trials_requested=milp_trials,
            )
            manifest_partial["status"] = "running"
            json_path.write_text(
                json.dumps(manifest_partial, ensure_ascii=False, indent=2, default=str) + "\n",
                encoding="utf-8",
            )

    manifest = _build_manifest(
        cfg,
        scan_rows=scan_rows,
        p1_candidates=p1_candidates,
        milp_v7_json=resolved_milp_json,
        milp_trials_requested=milp_trials,
    )
    manifest["status"] = "complete"
    json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    manifest["json_path"] = str(json_path)
    logger.info(
        "patb1pr_joint_scan_complete",
        n_rows=len(scan_rows),
        n_p1_candidates=len(p1_candidates),
        json_path=str(json_path),
    )
    return manifest


def _build_manifest(
    cfg: Patb1prJointScanConfig,
    *,
    scan_rows: list[dict[str, Any]],
    p1_candidates: list[dict[str, Any]],
    milp_v7_json: Path,
    milp_trials_requested: list[int],
) -> dict[str, Any]:
    best_by_pr: dict[str, Any] | None = None
    roi_ok = [row for row in scan_rows if row.get("overall_recovery_rate_pct", 0.0) >= PATB1PR_P2_ROI_MIN_PCT]
    if roi_ok:
        best_by_pr = max(roi_ok, key=lambda row: float(row.get("purchase_rate_pct", 0.0)))

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "lane_id": cfg.lane_id,
        "method": "patb1pr_milp_gate_joint_scan",
        "swap_preset": cfg.swap_preset,
        "milp_v7_json": str(milp_v7_json),
        "gate7d_json": str(cfg.gate7d_json),
        "gate_trials": list(cfg.gate_trials),
        "baseline_milp_trial": cfg.baseline_milp_trial,
        "milp_trials_requested": milp_trials_requested,
        "n_scan_rows": len(scan_rows),
        "patb1pr_thresholds": {
            "p1_purchase_rate_pct_min_exclusive": PATB1PR_P1_PR_MIN_PCT,
            "p2_roi_pct_min_inclusive": PATB1PR_P2_ROI_MIN_PCT,
            "baseline_pr_tune_pct": PATB1PR_BASELINE_PR_PCT,
        },
        "architecture_note": (
            "l4_participation は hybrid JSON の standard ゲート後買い目のみ使用する。"
            "focus MILP 差し替えは standard スロットに影響しないため、"
            "WP-3 の主スキャンは swap_preset=standard (PG-L4-7a) とする。"
        ),
        "best_roi_ok_by_standard_pr": best_by_pr,
        "p1_p2_candidates": p1_candidates,
        "scan_rows": scan_rows,
        "status": "running" if scan_rows and milp_trials_requested else "pending",
    }
