"""PATB-S2-D3 Shadow 実行 — COMP-P2 F/G ハイブリッド (全窓)."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
)
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.stage1_comp_p1_archetype_eval import prepare_comp_p1_eval_paths
from vanguard.analysis.stage1_comp_p2_def03_eval import (
    collect_comp_p2_def03_purchased,
    evaluate_comp_p2_def03_trial,
    trial_knobs_from_summary,
)
from vanguard.analysis.stage1_comp_p2_def03_layer3_manifest import def03_definition
from vanguard.analysis.stage1_comp_p2_def03_optuna import _suggest_pg8_knobs
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import DECOUPLE_CACHE_FILENAMES
from vanguard.analysis.stage1_deploy_pg7_defensive_gate_recovery import run_pg7_defensive_gate_recovery
from vanguard.analysis.stage1_patb_s2_shadow_execution import (
    GATE_SEED_TRIAL,
    MANIFEST_PATH,
    PATB3_GATE_RECOVERY_JSON,
    S2_ROOT,
    _write_run_summary,
    load_gate_seed_trial_params,
    summarize_patb_s2_run,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig

logger = structlog.get_logger()

S2_D3_ROOT = S2_ROOT / "s2_d3"
S2_D3_VARIANTS = ("DEF-03-F", "DEF-03-G")
DEFAULT_D3_TRIALS = 80
DEFAULT_D3_SEED = 45
PATB3_CACHE_ROOT = Path("artifacts/monitoring/stage1_patb3_defensive_pg7/defensive_decouple_purchased_cache")

PR_BAND_MIN = 0.10
PR_BAND_MAX = 0.14
ROI_TARGET_PCT = 100.0
MIN_BETS_FULL_WINDOW = 100


def _patb_s2_d3_objective_score(row: dict[str, Any]) -> float:
    """全窓評価行から PATB-S2 向け Optuna スコアを算出する."""
    roi = float(row["roi_pct"])
    pr = float(row["purchase_rate"])
    n_bets = int(row["n_bets"])
    utility = pr * max(0.0, roi - ROI_TARGET_PCT)
    if roi < ROI_TARGET_PCT:
        utility -= 50.0
    if pr < PR_BAND_MIN:
        utility -= (PR_BAND_MIN - pr) * 300.0
    if pr > PR_BAND_MAX:
        utility -= (pr - PR_BAND_MAX) * 300.0
    if n_bets < MIN_BETS_FULL_WINDOW:
        utility -= 25.0
    return utility


def prepare_patb_s2_full_window_eval_paths(
    *,
    oof_path: Path,
    work_root: Path,
) -> tuple[dict[str, Path], dict[str, Path], int]:
    """性能監査全窓 (4961) の eval_paths を用意する."""
    return prepare_comp_p1_eval_paths(
        oof_path=oof_path,
        work_root=work_root,
        window_start=PERFORMANCE_TEST_START,
        window_end=PERFORMANCE_TEST_END,
    )


def write_d3_gate_cache(
    defensive: pd.DataFrame,
    *,
    output_cache_root: Path,
    standard_focus_source: Path = PATB3_CACHE_ROOT,
) -> dict[str, str]:
    """gate recovery 用 triple cache を構築する (標準・集中は PATB-3 正本を流用)."""
    output_cache_root.mkdir(parents=True, exist_ok=True)
    paths: dict[str, str] = {}
    for key in ("standard", "focus"):
        src = standard_focus_source / DECOUPLE_CACHE_FILENAMES[key]
        if not src.is_file():
            msg = f"標準/集中キャッシュが無い: {src}"
            raise FileNotFoundError(msg)
        dst = output_cache_root / DECOUPLE_CACHE_FILENAMES[key]
        shutil.copy2(src, dst)
        paths[key] = str(dst)
    def_path = output_cache_root / DECOUPLE_CACHE_FILENAMES["defensive"]
    defensive.to_csv(def_path, index=False)
    paths["defensive"] = str(def_path)
    return paths


def run_s2_d3_variant_shadow(
    variant_id: str,
    *,
    trials: int = DEFAULT_D3_TRIALS,
    seed: int = DEFAULT_D3_SEED,
    oof_path: Path = V2C_CALIBRATED_OOF,
) -> dict[str, Any]:
    """S2-D3: 1 DEF-03 バリアント (F or G) の全窓 Optuna + gate recovery."""
    import optuna

    definition = def03_definition(variant_id)
    if definition.eval_mode != "defensive_zerobase_static":
        msg = f"S2-D3 対象外 eval_mode: {definition.eval_mode}"
        raise ValueError(msg)

    job_root = S2_D3_ROOT / variant_id.lower()
    work_root = job_root / "_work_full_window"
    eval_paths, supplements, oof_total = prepare_patb_s2_full_window_eval_paths(
        oof_path=oof_path,
        work_root=work_root,
    )
    cfg = LongtermRunConfig(normalize_budget_jpy=3000)
    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        defensive = _suggest_pg8_knobs(trial, light=True)
        row = evaluate_comp_p2_def03_trial(
            variant_id=variant_id,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_total=oof_total,
            cfg=cfg,
            defensive=defensive,
        )
        score = _patb_s2_d3_objective_score(row)
        trial_summaries.append({"trial": trial.number, "score": score, **row})
        return score

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        direction="maximize",
        study_name=f"patb_s2_d3_{variant_id.lower()}",
        sampler=sampler,
    )
    study.optimize(objective, n_trials=trials)

    best_row = max(trial_summaries, key=lambda r: float(r["score"]))
    defensive, _decouple = trial_knobs_from_summary(best_row, eval_mode=definition.eval_mode)
    if defensive is None:
        msg = f"best trial から defensive ノブを復元できない: {variant_id}"
        raise ValueError(msg)

    defensive_purchased = collect_comp_p2_def03_purchased(
        variant_id=variant_id,
        eval_paths=eval_paths,
        supplements=supplements,
        cfg=cfg,
        defensive=defensive,
    )
    cache_root = job_root / "defensive_decouple_purchased_cache"
    cache_paths = write_d3_gate_cache(defensive_purchased, output_cache_root=cache_root)

    gate_seed_params = load_gate_seed_trial_params(
        gate_json=PATB3_GATE_RECOVERY_JSON,
        trial_number=GATE_SEED_TRIAL,
    )
    gate_artifact = run_pg7_defensive_gate_recovery(
        cache_root=cache_root,
        output_root=job_root,
        n_trials=trials,
        seed=seed,
        output_json_name=f"s2_d3_{variant_id.lower()}_gate_recovery.json",
        extra_enqueue_trial_params=[gate_seed_params],
    )

    optuna_artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "patb_s2_d3_zerobase_full_window_optuna",
        "variant_id": variant_id,
        "n_trials": trials,
        "seed": seed,
        "oof_path": str(oof_path),
        "window": f"{PERFORMANCE_TEST_START}--{PERFORMANCE_TEST_END}",
        "best_trial": best_row,
        "trial_summaries": trial_summaries,
        "cache_paths": cache_paths,
    }
    optuna_path = job_root / f"s2_d3_{variant_id.lower()}_optuna.json"
    optuna_path.write_text(json.dumps(optuna_artifact, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    optuna_artifact["artifact_path"] = str(optuna_path)

    full_window_metrics = {
        "defensive_vs_standard": {
            "metrics": {
                "recovery_rate_pct": best_row["roi_pct"],
                "purchase_rate": best_row["purchase_rate"],
                "n_bets": best_row["n_bets"],
            }
        },
        "variant_id": variant_id,
        "defensive_candidate_key": best_row.get("defensive_candidate_key"),
    }

    summary = summarize_patb_s2_run(
        design_id=f"S2-D3-{variant_id}",
        artifacts={
            "optuna": optuna_artifact,
            "full_window": full_window_metrics,
            "gate_recovery": gate_artifact,
        },
    )
    _write_run_summary(job_root / f"s2_d3_{variant_id.lower()}_summary.json", summary)
    return summary


def run_s2_d3_shadow(
    *,
    trials: int = DEFAULT_D3_TRIALS,
    seed: int = DEFAULT_D3_SEED,
    variants: tuple[str, ...] = S2_D3_VARIANTS,
) -> dict[str, Any]:
    """S2-D3: DEF-03-F / DEF-03-G を順次実行する."""
    S2_D3_ROOT.mkdir(parents=True, exist_ok=True)
    jobs: dict[str, Any] = {}
    for variant_id in variants:
        logger.info("patb_s2_d3_variant_start", variant_id=variant_id, trials=trials)
        jobs[variant_id] = run_s2_d3_variant_shadow(variant_id, trials=trials, seed=seed)

    combined = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "design_id": "S2-D3",
        "variants": list(variants),
        "jobs": jobs,
    }
    _write_run_summary(S2_D3_ROOT / "s2_d3_shadow_summary.json", combined)

    payload_path = S2_ROOT / "patb_s2_shadow_execution.json"
    payload: dict[str, Any]
    if payload_path.is_file():
        payload = json.loads(payload_path.read_text(encoding="utf-8"))
    else:
        payload = {
            "manifest_path": str(MANIFEST_PATH),
            "oof_path": str(V2C_CALIBRATED_OOF),
        }
    payload["s2_d3"] = combined
    payload["generated_at"] = datetime.now(tz=UTC).isoformat()
    _write_run_summary(payload_path, payload)
    logger.info("patb_s2_d3_shadow_execution_complete", output=str(S2_D3_ROOT / "s2_d3_shadow_summary.json"))
    return combined
