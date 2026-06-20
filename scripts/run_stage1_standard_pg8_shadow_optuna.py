#!/usr/bin/env python3
"""標準 PG-8 4 レバー Optuna — Shadow BT 同一契約 (v2c · u4_production 評価)."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.five_presets_performance_audit import (
    EVAL_WINDOW_KEY,
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    _ensure_fresh_settlement_supplements,
    load_performance_audit_oof,
)
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.stage1_deploy_remediation import (
    DeployRemediationConfig,
    DeployStandardParticipation,
    load_deploy_remediation_config,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRODUCTION_LINEUP_SLOTS,
    AuditLineupSlot,
    collect_u4_production_audit_run,
)
from vanguard.services.tactic_profile import StandardPsychProfile

logger = structlog.get_logger()

DEFAULT_BASE_CONFIG = Path(
    "artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_psy_v2_participation.json"
)
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_standard_pg8_shadow_optuna")
DEFAULT_OPTUNA_JSON = DEFAULT_OUTPUT_ROOT / "pg8_shadow_optuna_v2c.json"
DEFAULT_WORK_ROOT = Path("artifacts/monitoring/_work_pg8_shadow_optuna")
DEFAULT_OPTUNA_SEED = 42
DEFAULT_TRIALS = 40


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PG-8 Shadow BT 同一契約 Optuna (v2c)")
    parser.add_argument("--oof-path", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--base-config", type=Path, default=DEFAULT_BASE_CONFIG)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OPTUNA_JSON)
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--psych-profile", choices=["v1", "v2", "off"], default="v2")
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--seed", type=int, default=DEFAULT_OPTUNA_SEED)
    parser.add_argument("--roi-floor-pct", type=float, default=130.0)
    return parser.parse_args()


def _evaluate_trial(
    *,
    eri: float,
    ev: float,
    max_tickets: int,
    gate_min: int,
    force_milp: bool,
    base_remediation: DeployRemediationConfig,
    base_std: DeployStandardParticipation,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    standard_slot: AuditLineupSlot,
    psych_profile: StandardPsychProfile,
) -> dict[str, Any]:
    std = replace(
        base_std,
        min_eri_delta=eri,
        ev_threshold_relief=ev,
        max_tickets_total=max_tickets,
        gate_min_ticket_count=gate_min,
    )
    remediation = DeployRemediationConfig(
        focus=base_remediation.focus,
        standard=std,
        defensive=base_remediation.defensive,
        calibrated_oof_path=base_remediation.calibrated_oof_path,
        generated_at=base_remediation.generated_at,
        notes=base_remediation.notes,
    )
    run = collect_u4_production_audit_run(
        window_to_path=eval_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=LongtermRunConfig(normalize_budget_jpy=3000),
        slots=[standard_slot],
        remediation=remediation,
        standard_psych_profile=psych_profile,
        standard_force_milp=force_milp,
    )
    m = run.presets_out[0]
    pr = as_float(m.get("purchase_rate"))
    roi_pct = as_float(m.get("roi")) * 100.0
    return {
        "min_eri_delta": eri,
        "ev_threshold_relief": ev,
        "max_tickets_total": max_tickets,
        "gate_min_ticket_count": gate_min,
        "force_milp": force_milp,
        "purchase_rate": pr,
        "roi_pct": roi_pct,
        "total_profit_jpy": as_int(m.get("total_profit")),
        "n_bets": as_int(m.get("n_bets")),
        "utility_pr_x_excess_roi": pr * (roi_pct - 100.0),
    }


def run_shadow_optuna(args: argparse.Namespace) -> dict[str, Any]:
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    cfg = PerformanceAuditConfig(
        oof_path=args.oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, coverage = load_performance_audit_oof(cfg)
    eval_paths = write_eval_set_oof_window(oof_df, output_root=args.work_root, eval_key=EVAL_WINDOW_KEY)
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=eval_paths,
        settlement_dir=args.work_root / "settlement",
    )

    base_remediation = load_deploy_remediation_config(args.base_config)
    if base_remediation.standard is None:
        msg = f"standard ブロックが無い: {args.base_config}"
        raise ValueError(msg)
    base_std = base_remediation.standard
    standard_slot = next(s for s in U4_PRODUCTION_LINEUP_SLOTS if s.key == "standard")

    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        eri = trial.suggest_float("min_eri_delta", -0.40, -0.05)
        ev = trial.suggest_float("ev_threshold_relief", 0.05, 0.40)
        max_tickets = trial.suggest_int("max_tickets_total", 6, 36, step=2)
        gate_min = trial.suggest_int("gate_min_ticket_count", 1, 2)
        force_milp = trial.suggest_categorical("force_milp", [False, True])
        row = _evaluate_trial(
            eri=eri,
            ev=ev,
            max_tickets=max_tickets,
            gate_min=gate_min,
            force_milp=force_milp,
            base_remediation=base_remediation,
            base_std=base_std,
            eval_paths=eval_paths,
            supplements=supplements,
            standard_slot=standard_slot,
            psych_profile=cast(StandardPsychProfile, args.psych_profile),
        )
        trial.set_user_attr("purchase_rate", row["purchase_rate"])
        trial.set_user_attr("roi_pct", row["roi_pct"])
        trial.set_user_attr("n_bets", row["n_bets"])
        trial_summaries.append({"trial": trial.number, "params": dict(trial.params), **row})
        utility = float(row["utility_pr_x_excess_roi"])
        if float(row["roi_pct"]) < args.roi_floor_pct:
            return utility - 1_000.0
        return utility

    sampler = optuna.samplers.TPESampler(seed=args.seed)
    study = optuna.create_study(
        direction="maximize",
        study_name="pg8_shadow_contract_v2c",
        sampler=sampler,
    )
    study.optimize(objective, n_trials=args.trials)

    ok_trials = [t for t in trial_summaries if float(t["roi_pct"]) >= args.roi_floor_pct]
    best_row = max(ok_trials or trial_summaries, key=lambda r: float(r["utility_pr_x_excess_roi"]))

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "method": "pg8_shadow_contract_optuna",
        "evaluation_contract": "u4_production_lineup_audit · v2c OOF · PG-8 only · no free_bet_types",
        "oof_path": str(args.oof_path),
        "base_remediation_config": str(args.base_config),
        "psych_profile": args.psych_profile,
        "coverage": coverage,
        "roi_floor_pct": args.roi_floor_pct,
        "n_trials": args.trials,
        "seed": args.seed,
        "best_trial": study.best_trial.number,
        "best_pick": best_row,
        "trial_summaries": trial_summaries,
        "n_unique_outcomes": len({(r["purchase_rate"], r["roi_pct"], r["total_profit_jpy"]) for r in trial_summaries}),
    }

    args.output_root.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(
        json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    return artifact


def main() -> None:
    args = _parse_args()
    artifact = run_shadow_optuna(args)
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("Shadow 契約 Optuna に失敗", error=str(exc))
        sys.exit(1)
