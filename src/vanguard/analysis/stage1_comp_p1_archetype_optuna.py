"""COMP-P1: アーキタイプ単位 Shadow Optuna."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.stage1_comp_p1_archetype_eval import (
    evaluate_comp_p1_archetype_trial,
    evaluate_l4_hybrid_baseline,
    prepare_comp_p1_eval_paths,
)
from vanguard.analysis.stage1_comp_p1_archetype_manifest import (
    COMP_P1_LANE_ID,
    DEFAULT_BASE_REMEDIATION,
    DEFAULT_L4_HYBRID_JSON,
    DEFAULT_MANIFEST_PATH,
    DEFAULT_STEADY_REMEDIATION,
    archetype_definition,
    load_comp_p1_archetype_manifest,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DeployDefensiveParticipation,
    DeployStandardParticipation,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.services.tactic_profile import StandardPsychProfile

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/comp_p1/comp_p1_archetype_optuna")
DEFAULT_WORK_ROOT = Path("artifacts/monitoring/_work_comp_p1_archetype_optuna")
DEFAULT_TRIALS = 40
DEFAULT_SEED = 42
DEFAULT_ROI_FLOOR_PCT = 130.0


def _output_json_for(archetype_id: str, output_root: Path) -> Path:
    return output_root / f"{archetype_id.lower()}_shadow_optuna.json"


def run_comp_p1_archetype_baseline(
    *,
    archetype_id: str,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    hybrid_json: Path = DEFAULT_L4_HYBRID_JSON,
) -> dict[str, Any]:
    """Optuna 非対応 (AT-04) の baseline のみ評価する."""
    definition = archetype_definition(archetype_id)
    if definition.eval_mode != "l4_hybrid_baseline":
        msg = f"baseline のみ評価可能: {archetype_id}"
        raise ValueError(msg)
    row = evaluate_l4_hybrid_baseline(hybrid_json=hybrid_json)
    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "comp_p1_archetype_baseline",
        "lane_id": COMP_P1_LANE_ID,
        "archetype_id": archetype_id,
        "eval_mode": definition.eval_mode,
        "optuna_enabled": False,
        "baseline": row,
        "hybrid_json": str(hybrid_json),
    }
    output_root.mkdir(parents=True, exist_ok=True)
    out_path = _output_json_for(archetype_id, output_root)
    out_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    return artifact


def run_comp_p1_archetype_shadow_optuna(
    *,
    archetype_id: str,
    oof_path: Path = V2C_CALIBRATED_OOF,
    base_remediation_path: Path = DEFAULT_BASE_REMEDIATION,
    steady_remediation_path: Path = DEFAULT_STEADY_REMEDIATION,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_SEED,
    roi_floor_pct: float = DEFAULT_ROI_FLOOR_PCT,
    psych_profile: StandardPsychProfile = "v1",
) -> dict[str, Any]:
    """1 アーキタイプ分の PG-8 型 Shadow Optuna を実行する."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    definition = archetype_definition(archetype_id)
    if not definition.optuna_enabled:
        return run_comp_p1_archetype_baseline(archetype_id=archetype_id, output_root=output_root)

    resolved_work = work_root or DEFAULT_WORK_ROOT / archetype_id.lower()
    eval_paths, supplements, oof_total = prepare_comp_p1_eval_paths(oof_path=oof_path, work_root=resolved_work)
    cfg = LongtermRunConfig(normalize_budget_jpy=3000)
    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        pg8: DeployStandardParticipation | None = None
        defensive: DeployDefensiveParticipation | None = None
        gamble_min_eri_extra = 0.0

        if definition.eval_mode in {"gamble_experiment", "standard_participation_steady", "focus_remediation"}:
            pg8 = DeployStandardParticipation(
                min_eri_delta=trial.suggest_float("min_eri_delta", -0.40, -0.05),
                ev_threshold_relief=trial.suggest_float("ev_threshold_relief", 0.05, 0.40),
                max_tickets_total=trial.suggest_int("max_tickets_total", 6, 36, step=2),
                gate_min_ticket_count=trial.suggest_int("gate_min_ticket_count", 1, 2),
            )
        if definition.eval_mode == "defensive_participation":
            defensive = DeployDefensiveParticipation(
                min_expected_return_index=trial.suggest_float("min_expected_return_index", 1.0, 1.15),
                max_tickets_total=trial.suggest_int("max_tickets_total", 1, 8),
                min_odds_wide=trial.suggest_float("min_odds_wide", 3.0, 8.0),
            )
        if definition.eval_mode == "focus_remediation":
            gamble_min_eri_extra = trial.suggest_float("gamble_min_eri_extra", -0.05, 0.25)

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
            gamble_min_eri_extra=gamble_min_eri_extra,
            psych_profile=psych_profile,
        )
        trial.set_user_attr("purchase_rate", row["purchase_rate"])
        trial.set_user_attr("roi_pct", row["roi_pct"])
        trial.set_user_attr("n_bets", row["n_bets"])
        trial_summaries.append({"trial": trial.number, "params": dict(trial.params), **row})
        utility = float(row["utility_pr_x_excess_roi"])
        if float(row["roi_pct"]) < roi_floor_pct:
            return utility - 1_000.0
        return utility

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        direction="maximize",
        study_name=f"comp_p1_{archetype_id.lower()}",
        sampler=sampler,
    )
    study.optimize(objective, n_trials=trials)

    ok_trials = [t for t in trial_summaries if float(t["roi_pct"]) >= roi_floor_pct]
    best_row = max(ok_trials or trial_summaries, key=lambda r: float(r["utility_pr_x_excess_roi"]))

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "comp_p1_archetype_shadow_optuna",
        "lane_id": COMP_P1_LANE_ID,
        "archetype_id": archetype_id,
        "eval_mode": definition.eval_mode,
        "evaluation_contract": "u4_production_lineup_audit · v2c OOF · candidate_gen window · PG-8 ② only",
        "oof_path": str(oof_path),
        "base_remediation_config": str(base_remediation_path),
        "steady_remediation_config": str(steady_remediation_path),
        "psych_profile": psych_profile,
        "oof_race_count": oof_total,
        "roi_floor_pct": roi_floor_pct,
        "n_trials": trials,
        "seed": seed,
        "best_trial": study.best_trial.number,
        "best_pick": best_row,
        "trial_summaries": trial_summaries,
        "n_unique_outcomes": len({(r["purchase_rate"], r["roi_pct"], r["total_profit_jpy"]) for r in trial_summaries}),
        "production_toml_auto_apply": False,
    }

    output_root.mkdir(parents=True, exist_ok=True)
    out_path = _output_json_for(archetype_id, output_root)
    out_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "comp_p1_optuna_complete",
        archetype_id=archetype_id,
        best_roi=best_row.get("roi_pct"),
        best_pr=best_row.get("purchase_rate"),
        path=str(out_path),
    )
    return artifact


def run_comp_p1_all_archetypes(
    *,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_SEED,
    roi_floor_pct: float = DEFAULT_ROI_FLOOR_PCT,
    archetype_ids: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """manifest 記載の Optuna 対象を順次実行する."""
    manifest = load_comp_p1_archetype_manifest(manifest_path)
    ids = archetype_ids or tuple(cast(list[str], manifest.get("optuna_archetype_ids", [])))
    results: dict[str, Any] = {}
    for archetype_id in ids:
        definition = archetype_definition(archetype_id)
        if definition.optuna_enabled:
            results[archetype_id] = run_comp_p1_archetype_shadow_optuna(
                archetype_id=archetype_id,
                output_root=output_root,
                trials=trials,
                seed=seed,
                roi_floor_pct=roi_floor_pct,
            )
        else:
            results[archetype_id] = run_comp_p1_archetype_baseline(
                archetype_id=archetype_id,
                output_root=output_root,
            )
    summary_path = output_root / "comp_p1_archetype_optuna_summary.json"
    summary = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "lane_id": COMP_P1_LANE_ID,
        "manifest_path": str(manifest_path),
        "archetype_ids": list(ids),
        "results": {k: v.get("best_pick", v.get("baseline")) for k, v in results.items()},
    }
    output_root.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    return {"summary_path": str(summary_path), "results": results}
