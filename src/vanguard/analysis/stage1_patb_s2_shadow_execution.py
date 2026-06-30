"""PATB-S2 Shadow Optuna 実行 — 設計合議 S2-D1 / S2-D2."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import structlog

from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    PresetKey,
    collect_defensive_decouple_triple_preset_purchased,
    load_defensive_decouple_best_knobs,
    run_defensive_decouple_best_full_window_eval,
    write_defensive_decouple_purchased_cache,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    DEFAULT_OPTUNA_SEED,
    DEFAULT_TRIALS,
    DeployDefensiveDecoupleKnobs,
    run_defensive_decouple_optuna,
)
from vanguard.analysis.stage1_deploy_pg7_defensive_gate_recovery import (
    load_defensive_gate_recovery_best,
    run_pg7_defensive_gate_recovery,
)
from vanguard.analysis.stage1_deploy_pg7_defensive_roi_recovery_optuna import (
    run_pg7_defensive_roi_recovery_optuna,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF, BetTypeProfile

logger = structlog.get_logger()

S2_ROOT = Path("artifacts/monitoring/stage1_patb_s2")
D1_ROOT = S2_ROOT / "s2_d1"
D2_ROOT = S2_ROOT / "s2_d2"
MANIFEST_PATH = S2_ROOT / "patb_s2_design_manifest.json"
DEFAULT_T17_OPTUNA_JSON = Path("artifacts/monitoring/stage1_deploy_defensive_decouple/defensive_decouple_optuna.json")
DEFAULT_T17_TRIAL = 17
PATB3_GATE_RECOVERY_JSON = Path("artifacts/monitoring/stage1_patb3_defensive_pg7/patb3_gate_recovery.json")
GATE_SEED_TRIAL = 77

BetTypeProfileFixed = Literal["exacta_only", "no_trio"]


def apply_bet_type_profile_to_knobs(
    knobs: DeployDefensiveDecoupleKnobs,
    profile: BetTypeProfile,
) -> DeployDefensiveDecoupleKnobs:
    """③ 券種プロファイルを knobs に固定する."""
    levers = replace(knobs.portfolio_levers, bet_type_profile=profile)
    return replace(knobs, portfolio_levers=levers)


def _write_profile_cache(
    knobs: DeployDefensiveDecoupleKnobs,
    *,
    output_root: Path,
    work_root: Path,
) -> dict[PresetKey, str]:
    """プロファイル固定 knobs で全窓購入 CSV を書き出す."""
    purchased = collect_defensive_decouple_triple_preset_purchased(
        knobs,
        work_root=work_root,
    )
    cache_root = output_root / "defensive_decouple_purchased_cache"
    return write_defensive_decouple_purchased_cache(purchased, cache_root)


def load_gate_seed_trial_params(
    *,
    gate_json: Path = PATB3_GATE_RECOVERY_JSON,
    trial_number: int = GATE_SEED_TRIAL,
) -> dict[str, Any]:
    """購入後ゲート seed trial の Optuna params を読み込む."""
    _gate_config, best = load_defensive_gate_recovery_best(
        gate_json,
        trial_number=trial_number,
    )
    params_raw = best.get("params")
    if not isinstance(params_raw, dict):
        msg = f"gate seed trial #{trial_number} に params が無い: {gate_json}"
        raise ValueError(msg)
    return dict(params_raw)


def run_s2_d1_shadow(
    *,
    decouple_trials: int = DEFAULT_TRIALS,
    roi_trials: int = DEFAULT_TRIALS,
    gate_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
) -> dict[str, Any]:
    """S2-D1: ソフト G-CORR + decouple 再探索パイプライン."""
    decouple_root = D1_ROOT / "decouple"
    roi_root = D1_ROOT / "roi_recovery"
    gate_root = D1_ROOT / "gate_recovery"

    logger.info("patb_s2_d1_decouple_start", trials=decouple_trials)
    decouple_artifact = run_defensive_decouple_optuna(
        output_root=decouple_root,
        n_trials=decouple_trials,
        seed=seed,
    )
    decouple_json = Path(str(decouple_artifact["artifact_path"]))
    best_trial = int(cast_best_trial_number(decouple_artifact))

    logger.info("patb_s2_d1_full_window_eval", trial=best_trial)
    full_window = run_defensive_decouple_best_full_window_eval(
        optuna_json_path=decouple_json,
        trial_number=best_trial,
        output_root=decouple_root,
        output_json_name="s2_d1_decouple_best_full_window.json",
    )

    logger.info("patb_s2_d1_roi_recovery_start", trials=roi_trials, warm_start=best_trial)
    roi_artifact = run_pg7_defensive_roi_recovery_optuna(
        output_root=roi_root,
        warm_start_json=decouple_json,
        warm_start_trial_number=best_trial,
        n_trials=roi_trials,
        seed=seed,
        hard_g_corr_reject=False,
    )

    cache_root = decouple_root / "defensive_decouple_purchased_cache"
    logger.info("patb_s2_d1_gate_recovery_start", trials=gate_trials, cache=str(cache_root))
    gate_artifact = run_pg7_defensive_gate_recovery(
        cache_root=cache_root,
        output_root=gate_root,
        n_trials=gate_trials,
        seed=seed,
        output_json_name="s2_d1_gate_recovery.json",
    )

    summary = summarize_patb_s2_run(
        design_id="S2-D1",
        artifacts={
            "decouple": decouple_artifact,
            "full_window": full_window,
            "roi_recovery": roi_artifact,
            "gate_recovery": gate_artifact,
        },
    )
    _write_run_summary(D1_ROOT / "s2_d1_shadow_summary.json", summary)
    return summary


def run_s2_d2_profile_job(
    profile: BetTypeProfileFixed,
    *,
    gate_trials: int = DEFAULT_TRIALS,
    seed: int = 44,
    gate_seed_trial: int = GATE_SEED_TRIAL,
) -> dict[str, Any]:
    """S2-D2: 券種プロファイル固定 + ゲート主軸探索 (1 job)."""
    job_root = D2_ROOT / profile
    work_root = job_root / "_work_full_window"
    knobs, trial_meta = load_defensive_decouple_best_knobs(
        DEFAULT_T17_OPTUNA_JSON,
        trial_number=DEFAULT_T17_TRIAL,
    )
    profile_knobs = apply_bet_type_profile_to_knobs(knobs, profile)

    logger.info("patb_s2_d2_cache_build", profile=profile, trial=DEFAULT_T17_TRIAL)
    cache_paths = _write_profile_cache(profile_knobs, output_root=job_root, work_root=work_root)

    full_window = run_defensive_decouple_best_full_window_eval(
        optuna_json_path=DEFAULT_T17_OPTUNA_JSON,
        trial_number=DEFAULT_T17_TRIAL,
        output_root=job_root,
        output_json_name=f"s2_d2_{profile}_t17_full_window.json",
        skip_milp_recollect=True,
    )
    full_window["profile_override"] = profile
    full_window["cache_paths"] = cache_paths
    full_window["trial_meta"] = trial_meta

    gate_seed_params = load_gate_seed_trial_params(trial_number=gate_seed_trial)
    cache_root = job_root / "defensive_decouple_purchased_cache"
    logger.info("patb_s2_d2_gate_recovery_start", profile=profile, trials=gate_trials)
    gate_artifact = run_pg7_defensive_gate_recovery(
        cache_root=cache_root,
        output_root=job_root,
        n_trials=gate_trials,
        seed=seed,
        output_json_name=f"s2_d2_{profile}_gate_recovery.json",
        extra_enqueue_trial_params=[gate_seed_params],
    )

    summary = summarize_patb_s2_run(
        design_id=f"S2-D2-{profile}",
        artifacts={
            "full_window": full_window,
            "gate_recovery": gate_artifact,
        },
    )
    _write_run_summary(job_root / f"s2_d2_{profile}_summary.json", summary)
    return summary


def run_s2_d2_shadow(
    *,
    gate_trials: int = DEFAULT_TRIALS,
) -> dict[str, Any]:
    """S2-D2: exacta_only / no_trio の 2 job を順次実行する."""
    jobs: dict[str, Any] = {}
    for profile in ("exacta_only", "no_trio"):
        jobs[profile] = run_s2_d2_profile_job(profile, gate_trials=gate_trials)
    combined = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "design_id": "S2-D2",
        "jobs": jobs,
    }
    _write_run_summary(D2_ROOT / "s2_d2_shadow_summary.json", combined)
    return combined


def run_patb_s2_shadow_execution(
    *,
    run_d1: bool = True,
    run_d2: bool = True,
    decouple_trials: int = DEFAULT_TRIALS,
    roi_trials: int = DEFAULT_TRIALS,
    gate_trials: int = DEFAULT_TRIALS,
    seed_d1: int = DEFAULT_OPTUNA_SEED,
) -> dict[str, Any]:
    """PATB-S2 設計合議承認の Shadow 探索を実行する."""
    S2_ROOT.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "manifest_path": str(MANIFEST_PATH),
        "oof_path": str(DEFAULT_CALIBRATED_V3_OOF),
    }
    if run_d1:
        payload["s2_d1"] = run_s2_d1_shadow(
            decouple_trials=decouple_trials,
            roi_trials=roi_trials,
            gate_trials=gate_trials,
            seed=seed_d1,
        )
    if run_d2:
        payload["s2_d2"] = run_s2_d2_shadow(gate_trials=gate_trials)
    _write_run_summary(S2_ROOT / "patb_s2_shadow_execution.json", payload)
    logger.info("patb_s2_shadow_execution_complete", output=str(S2_ROOT / "patb_s2_shadow_execution.json"))
    return payload


def cast_best_trial_number(decouple_artifact: dict[str, Any]) -> int:
    """decouple artifact から best trial 番号を取り出す."""
    best_raw = decouple_artifact.get("best_trial")
    if isinstance(best_raw, dict) and best_raw.get("number") is not None:
        return int(best_raw["number"])
    msg = "decouple artifact に best_trial.number が無い"
    raise ValueError(msg)


def _extract_best_roi_pct(artifact: dict[str, Any]) -> float | None:
    best_raw = artifact.get("best_trial")
    if isinstance(best_raw, dict):
        metrics = best_raw.get("defensive_metrics") or best_raw.get("metrics")
        if isinstance(metrics, dict):
            roi = metrics.get("overall_recovery_rate_pct") or metrics.get("recovery_rate_pct") or metrics.get("roi_pct")
            if isinstance(roi, (int, float)):
                return float(roi)
        detail = best_raw.get("detail")
        if isinstance(detail, dict) and isinstance(detail.get("roi_pct"), (int, float)):
            return float(detail["roi_pct"])
        if isinstance(best_raw.get("roi_pct"), (int, float)):
            return float(best_raw["roi_pct"])
    defensive = artifact.get("defensive_vs_standard")
    if isinstance(defensive, dict):
        metrics = defensive.get("metrics")
        if isinstance(metrics, dict) and isinstance(metrics.get("recovery_rate_pct"), (int, float)):
            return float(metrics["recovery_rate_pct"])
    return None


def _extract_purchase_rate(artifact: dict[str, Any]) -> float | None:
    best_raw = artifact.get("best_trial")
    if isinstance(best_raw, dict):
        metrics = best_raw.get("defensive_metrics") or best_raw.get("metrics")
        if isinstance(metrics, dict) and isinstance(metrics.get("purchase_rate"), (int, float)):
            return float(metrics["purchase_rate"])
        detail = best_raw.get("detail")
        if isinstance(detail, dict) and isinstance(detail.get("purchase_rate"), (int, float)):
            return float(detail["purchase_rate"])
    defensive = artifact.get("defensive_vs_standard")
    if isinstance(defensive, dict):
        metrics = defensive.get("metrics")
        if isinstance(metrics, dict) and isinstance(metrics.get("purchase_rate"), (int, float)):
            return float(metrics["purchase_rate"])
    before = artifact.get("before_no_gate")
    if isinstance(before, dict):
        metrics = before.get("defensive_metrics")
        if isinstance(metrics, dict) and isinstance(metrics.get("purchase_rate"), (int, float)):
            return float(metrics["purchase_rate"])
    return None


def _extract_n_bets(artifact: dict[str, Any]) -> int | None:
    best_raw = artifact.get("best_trial")
    if isinstance(best_raw, dict):
        metrics = best_raw.get("defensive_metrics") or best_raw.get("metrics")
        if isinstance(metrics, dict) and isinstance(metrics.get("n_bets"), (int, float)):
            return int(metrics["n_bets"])
    defensive = artifact.get("defensive_vs_standard")
    if isinstance(defensive, dict):
        metrics = defensive.get("metrics")
        if isinstance(metrics, dict) and isinstance(metrics.get("n_bets"), (int, float)):
            return int(metrics["n_bets"])
    before = artifact.get("before_no_gate")
    if isinstance(before, dict):
        metrics = before.get("defensive_metrics")
        if isinstance(metrics, dict) and isinstance(metrics.get("n_bets"), (int, float)):
            return int(metrics["n_bets"])
    return None


def summarize_patb_s2_run(
    *,
    design_id: str,
    artifacts: dict[str, Any],
) -> dict[str, Any]:
    """実行サマリー (D1 判定用) を組み立てる."""
    roi_candidates: list[float] = []
    purchase_rates: list[float] = []
    n_bets_values: list[int] = []
    for artifact in artifacts.values():
        if not isinstance(artifact, dict):
            continue
        roi = _extract_best_roi_pct(artifact)
        if roi is not None:
            roi_candidates.append(roi)
        pr = _extract_purchase_rate(artifact)
        if pr is not None:
            purchase_rates.append(pr)
        n_bets = _extract_n_bets(artifact)
        if n_bets is not None:
            n_bets_values.append(n_bets)

    gate_artifact = artifacts.get("gate_recovery")
    full_window_artifact = artifacts.get("full_window")
    primary = gate_artifact if isinstance(gate_artifact, dict) else full_window_artifact
    primary_roi = _extract_best_roi_pct(primary) if isinstance(primary, dict) else None
    primary_pr = _extract_purchase_rate(primary) if isinstance(primary, dict) else None
    primary_n_bets = _extract_n_bets(primary) if isinstance(primary, dict) else None

    max_roi = primary_roi if primary_roi is not None else (max(roi_candidates) if roi_candidates else None)
    purchase_rate = primary_pr if primary_pr is not None else (max(purchase_rates) if purchase_rates else None)
    n_bets = primary_n_bets if primary_n_bets is not None else (max(n_bets_values) if n_bets_values else None)

    pr_band = MANIFEST_PATH.exists() and json.loads(MANIFEST_PATH.read_text(encoding="utf-8")).get(
        "done_criteria", {}
    ).get("d2_purchase_rate_band", [0.1, 0.14])
    pr_min = float(pr_band[0]) if isinstance(pr_band, list) and pr_band else 0.1
    pr_max = float(pr_band[1]) if isinstance(pr_band, list) and len(pr_band) > 1 else 0.14

    d1_roi = max_roi is not None and max_roi >= 100.0
    d2_pr = purchase_rate is not None and pr_min <= purchase_rate <= pr_max
    d1_practical = n_bets is not None and n_bets >= 100 and d2_pr
    d1_met = d1_roi and d1_practical

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "design_id": design_id,
        "max_roi_pct": max_roi,
        "purchase_rate": purchase_rate,
        "n_bets": n_bets,
        "d1_roi_ge_100": d1_met,
        "d1_roi_only": d1_roi,
        "d2_purchase_rate_in_band": d2_pr,
        "verdict": "continue_shadow" if d1_met else "s2_r_rejected_candidate",
        "artifacts": {key: _artifact_ref(val) for key, val in artifacts.items()},
    }


def _artifact_ref(artifact: Any) -> Any:
    if isinstance(artifact, dict):
        if "artifact_path" in artifact:
            return str(artifact["artifact_path"])
        if "json_path" in artifact:
            return str(artifact["json_path"])
        paths = {k: str(v) for k, v in artifact.items() if str(k).endswith("_path") or str(k).endswith("_json")}
        if paths:
            return paths
        method = artifact.get("method")
        if isinstance(method, str):
            return {"method": method}
    return artifact


def _write_run_summary(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
