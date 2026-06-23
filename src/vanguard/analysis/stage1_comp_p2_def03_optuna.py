"""COMP-P2: DEF-03 ③ 固定 · layer-2 Shadow Optuna."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.stage1_comp_p2_def03_eval import (
    comp_p2_decouple_knobs_from_trial,
    evaluate_comp_p2_def03_trial,
    prepare_comp_p2_eval_paths,
)
from vanguard.analysis.stage1_comp_p2_def03_layer3_manifest import (
    COMP_P2_LANE_ID,
    COMP_P2_OPTUNA_VARIANT_IDS,
    DEFAULT_BASE_REMEDIATION,
    DEFAULT_MANIFEST_PATH,
    CompP2Def03Definition,
    def03_definition,
    load_comp_p2_def03_layer3_manifest,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    MilpBase,
    WidePolicy,
    defensive_decouple_knobs_to_dict,
)
from vanguard.analysis.stage1_deploy_remediation import DeployDefensiveParticipation
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/comp_p2/comp_p2_def03_optuna")
DEFAULT_WORK_ROOT = Path("artifacts/monitoring/_work_comp_p2_def03_optuna")
DEFAULT_TRIALS = 40
DEFAULT_SEED = 42
DEFAULT_ROI_FLOOR_PCT = 130.0


def _output_json_for(variant_id: str, output_root: Path) -> Path:
    return output_root / f"{variant_id.lower()}_shadow_optuna.json"


def _pg7_seed_knobs(definition: CompP2Def03Definition) -> tuple[WidePolicy, MilpBase]:
    wide_raw = str(definition.seed.get("wide_policy", "orthogonal_profile"))
    milp_raw = str(definition.seed.get("milp_base", "gamble_sparse"))
    wide_choices = {"orthogonal_profile", "wide_only_post", "legacy_wide_exclude"}
    milp_choices = {"gamble_sparse", "standard_greedy", "standard_milp_alt"}
    wide_policy = cast(WidePolicy, wide_raw if wide_raw in wide_choices else "orthogonal_profile")
    milp_base = cast(MilpBase, milp_raw if milp_raw in milp_choices else "gamble_sparse")
    return wide_policy, milp_base


def _suggest_pg8_knobs(trial: object, *, light: bool = False) -> DeployDefensiveParticipation:
    import optuna

    t = cast(optuna.Trial, trial)
    if light:
        return DeployDefensiveParticipation(
            min_expected_return_index=t.suggest_float("min_expected_return_index", 1.0, 1.12),
            max_tickets_total=t.suggest_int("max_tickets_total", 1, 5),
            min_odds_wide=t.suggest_float("min_odds_wide", 0.0, 6.0),
        )
    return DeployDefensiveParticipation(
        min_expected_return_index=t.suggest_float("min_expected_return_index", 1.0, 1.15),
        max_tickets_total=t.suggest_int("max_tickets_total", 1, 8),
        min_odds_wide=t.suggest_float("min_odds_wide", 3.0, 8.0),
    )


def run_comp_p2_def03_shadow_optuna(
    *,
    variant_id: str,
    oof_path: Path = V2C_CALIBRATED_OOF,
    base_remediation_path: Path = DEFAULT_BASE_REMEDIATION,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_SEED,
    roi_floor_pct: float = DEFAULT_ROI_FLOOR_PCT,
) -> dict[str, Any]:
    """1 DEF-03 バリアント分の layer-2 Shadow Optuna を実行する."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    definition = def03_definition(variant_id)
    if not definition.optuna_enabled:
        msg = f"Optuna 無効バリアント: {variant_id}"
        raise ValueError(msg)

    resolved_work = work_root or DEFAULT_WORK_ROOT / variant_id.lower()
    eval_paths, supplements, oof_total = prepare_comp_p2_eval_paths(oof_path=oof_path, work_root=resolved_work)
    cfg = LongtermRunConfig(normalize_budget_jpy=3000)
    trial_summaries: list[dict[str, Any]] = []
    wide_policy, milp_base = _pg7_seed_knobs(definition)

    def objective(trial: optuna.Trial) -> float:
        defensive: DeployDefensiveParticipation | None = None
        decouple = None

        if definition.eval_mode == "defensive_participation_pg8":
            defensive = _suggest_pg8_knobs(trial, light=False)
        elif definition.eval_mode == "defensive_decouple_pg7":
            decouple = comp_p2_decouple_knobs_from_trial(
                trial,
                wide_policy=wide_policy,
                milp_base=milp_base,
            )
        elif definition.eval_mode == "defensive_zerobase_static":
            defensive = _suggest_pg8_knobs(trial, light=True)

        row = evaluate_comp_p2_def03_trial(
            variant_id=variant_id,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_total=oof_total,
            cfg=cfg,
            defensive=defensive,
            decouple=decouple,
        )
        params: dict[str, object] = dict(trial.params)
        if decouple is not None:
            params = defensive_decouple_knobs_to_dict(decouple)
            row["decouple_params"] = params
        trial.set_user_attr("purchase_rate", row["purchase_rate"])
        trial.set_user_attr("roi_pct", row["roi_pct"])
        trial.set_user_attr("n_bets", row["n_bets"])
        trial_summaries.append({"trial": trial.number, "params": params, **row})
        utility = float(row["utility_pr_x_excess_roi"])
        if float(row["roi_pct"]) < roi_floor_pct:
            return utility - 1_000.0
        return utility

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        direction="maximize",
        study_name=f"comp_p2_{variant_id.lower()}",
        sampler=sampler,
    )
    study.optimize(objective, n_trials=trials)

    ok_trials = [t for t in trial_summaries if float(t["roi_pct"]) >= roi_floor_pct]
    best_row = max(ok_trials or trial_summaries, key=lambda r: float(r["utility_pr_x_excess_roi"]))

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "comp_p2_def03_shadow_optuna",
        "lane_id": COMP_P2_LANE_ID,
        "variant_id": variant_id,
        "eval_mode": definition.eval_mode,
        "layer3_seed": definition.seed,
        "evaluation_contract": "u4_production_lineup_audit · v2c OOF · candidate_gen window · layer3 fixed",
        "oof_path": str(oof_path),
        "base_remediation_config": str(base_remediation_path),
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
    out_path = _output_json_for(variant_id, output_root)
    out_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "comp_p2_optuna_complete",
        variant_id=variant_id,
        best_roi=best_row.get("roi_pct"),
        best_pr=best_row.get("purchase_rate"),
        path=str(out_path),
    )
    return artifact


def run_comp_p2_all_variants(
    *,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_SEED,
    roi_floor_pct: float = DEFAULT_ROI_FLOOR_PCT,
    variant_ids: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """manifest 記載の Optuna 対象 DEF-03 を順次実行する."""
    manifest = load_comp_p2_def03_layer3_manifest(manifest_path)
    ids = variant_ids or tuple(cast(list[str], manifest.get("optuna_variant_ids", COMP_P2_OPTUNA_VARIANT_IDS)))
    results: dict[str, Any] = {}
    for variant_id in ids:
        results[variant_id] = run_comp_p2_def03_shadow_optuna(
            variant_id=variant_id,
            output_root=output_root,
            trials=trials,
            seed=seed,
            roi_floor_pct=roi_floor_pct,
        )
    summary_path = output_root / "comp_p2_def03_optuna_summary.json"
    summary = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "lane_id": COMP_P2_LANE_ID,
        "manifest_path": str(manifest_path),
        "variant_ids": list(ids),
        "results": {k: v.get("best_pick") for k, v in results.items()},
    }
    output_root.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    return {"summary_path": str(summary_path), "results": results}
