"""PG-7 守備 preset 購入後ゲート回復 Optuna (G-CORR 維持 · ROI ≥100% 志向)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import DECOUPLE_CACHE_FILENAMES
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    CORR_THRESHOLD,
    OVERLAP_THRESHOLD,
    ROI_TARGET_PCT,
    compute_def_vs_std_pairwise,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    DEFAULT_OUTPUT_ROOT as PG7_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    SEARCH_SPACE_MONTHS,
    PresetGateConfig,
    PresetGatedMetrics,
    _metrics_to_dict,
    apply_preset_postpurchase_gate,
    evaluate_preset_gated_metrics,
    gate_config_from_trial_params,
    suggest_preset_gate_config,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PRESET_PR_REFERENCE_BANDS, PresetKey

logger = structlog.get_logger()

DEFAULT_CACHE_ROOT = PG7_OUTPUT_ROOT / "defensive_decouple_purchased_cache"
DEFAULT_OUTPUT_JSON = "pg7_defensive_gate_recovery.json"
DEFAULT_TRIALS = 80
DEFAULT_OPTUNA_SEED = 42
OPTUNA_STUDY_NAME = "stage1_deploy_pg7_defensive_gate_recovery"
PERFORMANCE_AUDIT_N_RACES = 4961

DEFENSIVE_PR_BAND = PRESET_PR_REFERENCE_BANDS["defensive"]
_IDENTITY_GATE = PresetGateConfig()
ROI_PENALTY_SCALE = 12.0
G_CORR_PENALTY_SCALE = 25.0
OVERLAP_PENALTY_SCALE = 15.0
G_BAND_PENALTY_SCALE = 80.0
G_BAND_BONUS = 4.0
ROI_TARGET_BONUS = 8.0
G_CORR_HOLD_BONUS = 5.0


def defensive_identity_gate_trial_params() -> dict[str, Any]:
    """守備のみ identity ゲートの trial params を返す."""
    params: dict[str, Any] = {}
    odds_suffixes = ("under_3", "3_5", "5_10", "10_20", "20_plus")
    for month in SEARCH_SPACE_MONTHS:
        params[f"defensive_halt_month_{month:02d}"] = False
        params[f"defensive_stake_scale_month_{month:02d}"] = 1.0
    for suffix in odds_suffixes:
        params[f"defensive_exclude_odds_{suffix}"] = False
    params["defensive_apply_mode"] = "global"
    return params


def resolve_pg7_decouple_cache_paths(
    cache_root: Path = DEFAULT_CACHE_ROOT,
) -> dict[PresetKey, Path]:
    """PG-7 decouple 購入 CSV パスを解決する."""
    return {key: cache_root / DECOUPLE_CACHE_FILENAMES[key] for key in DECOUPLE_CACHE_FILENAMES}


def load_pg7_decouple_purchased_cache(
    cache_root: Path = DEFAULT_CACHE_ROOT,
) -> dict[PresetKey, pd.DataFrame]:
    """PG-7 decouple 購入 CSV を読み込む."""
    paths = resolve_pg7_decouple_cache_paths(cache_root)
    loaded: dict[PresetKey, pd.DataFrame] = {}
    for key, path in paths.items():
        if not path.is_file():
            msg = f"PG-7 decouple キャッシュが無い: {path}"
            raise FileNotFoundError(msg)
        loaded[key] = pd.read_csv(path)
    return loaded


def _g_corr_met_vs_standard(pairwise: Mapping[str, object]) -> bool:
    """守備 vs 標準の G-CORR 充足判定."""
    corr = pairwise.get("return_correlation")
    overlap = pairwise.get("overlap_pct_of_defensive")
    abs_corr = abs(float(corr)) if isinstance(corr, (int, float)) else 1.0
    overlap_val = float(overlap) if isinstance(overlap, (int, float)) else 1.0
    return abs_corr < CORR_THRESHOLD and overlap_val < OVERLAP_THRESHOLD


def _defensive_pr_band_met(purchase_rate: float) -> bool:
    low, high = DEFENSIVE_PR_BAND
    return low <= purchase_rate <= high


def compute_defensive_gate_recovery_score(
    defensive_metrics: PresetGatedMetrics,
    pairwise_vs_standard: Mapping[str, object],
) -> tuple[float, dict[str, Any]]:
    """守備ゲート回復用スコア (ROI 最大化 · G-CORR · G-BAND 制約)."""
    roi = defensive_metrics.recovery_pct("overall")
    pr = defensive_metrics.purchase_rate
    g_corr = _g_corr_met_vs_standard(pairwise_vs_standard)
    g_band = _defensive_pr_band_met(pr)

    penalty = 0.0
    bonus = 0.0

    if roi is None:
        penalty += 25.0
        roi_val = 0.0
    else:
        roi_val = float(roi)
        if roi_val < ROI_TARGET_PCT:
            ratio = max(0.0, roi_val / ROI_TARGET_PCT)
            penalty += (1.0 - ratio) ** 2 * ROI_PENALTY_SCALE

    corr = pairwise_vs_standard.get("return_correlation")
    if isinstance(corr, (int, float)) and abs(float(corr)) >= CORR_THRESHOLD:
        penalty += (abs(float(corr)) - CORR_THRESHOLD) * G_CORR_PENALTY_SCALE
    overlap = pairwise_vs_standard.get("overlap_pct_of_defensive")
    if isinstance(overlap, (int, float)) and float(overlap) >= OVERLAP_THRESHOLD:
        penalty += (float(overlap) - OVERLAP_THRESHOLD) * OVERLAP_PENALTY_SCALE

    low, high = DEFENSIVE_PR_BAND
    if pr < low:
        penalty += (low - pr) * G_BAND_PENALTY_SCALE
    elif pr > high:
        penalty += (pr - high) * G_BAND_PENALTY_SCALE
    else:
        bonus += G_BAND_BONUS

    if roi_val >= ROI_TARGET_PCT and g_corr:
        bonus += ROI_TARGET_BONUS + G_CORR_HOLD_BONUS

    score = roi_val + bonus - penalty
    detail = {
        "roi_pct": roi_val,
        "purchase_rate": pr,
        "g_corr_met": g_corr,
        "g_band_defensive_met": g_band,
        "roi_target_met": roi_val >= ROI_TARGET_PCT,
        "bonus": bonus,
        "penalty": penalty,
    }
    return float(score), detail


def evaluate_defensive_gate_trial(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
    defensive_gate: PresetGateConfig,
    *,
    n_total_races: int = PERFORMANCE_AUDIT_N_RACES,
) -> tuple[PresetGatedMetrics, Mapping[str, object], float, dict[str, Any]]:
    """守備のみゲート適用し指標 · 標準との pairwise · スコアを返す."""
    standard = purchased_by_key["standard"]
    defensive_gated = apply_preset_postpurchase_gate(purchased_by_key["defensive"], defensive_gate)
    defensive_metrics = evaluate_preset_gated_metrics(
        purchased_by_key["defensive"],
        defensive_gate,
        preset_key="defensive",
        n_total_races=n_total_races,
    )
    pairwise = compute_def_vs_std_pairwise(defensive_gated, standard)
    score, detail = compute_defensive_gate_recovery_score(defensive_metrics, pairwise)
    return defensive_metrics, pairwise, score, detail


def _find_trial_record(payload: dict[str, Any], trial_number: int) -> dict[str, Any]:
    best_raw = payload.get("best_trial")
    best = cast(dict[str, Any], best_raw) if isinstance(best_raw, dict) else {}
    if int(best.get("number", -1)) == trial_number:
        return best
    for key in ("trials", "trial_summaries"):
        rows = payload.get(key)
        trial_list = rows if isinstance(rows, list) else []
        for row in trial_list:
            if not isinstance(row, dict):
                continue
            row_number = row.get("number", row.get("trial"))
            if int(row_number if row_number is not None else -1) == trial_number:
                return cast(dict[str, Any], row)
    msg = f"trial #{trial_number} が JSON に無い"
    raise ValueError(msg)


def load_defensive_gate_recovery_best(
    json_path: Path,
    *,
    trial_number: int | None = None,
) -> tuple[PresetGateConfig, dict[str, Any]]:
    """Step 1 成果 JSON から best 守備ゲート設定を読み込む."""
    if not json_path.is_file():
        msg = f"守備ゲート回復 JSON が無い: {json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    best_raw = payload.get("best_trial")
    best = cast(dict[str, Any], best_raw) if isinstance(best_raw, dict) else {}
    if trial_number is not None and int(best.get("number", -1)) != trial_number:
        best = _find_trial_record(payload, trial_number)

    gate_raw = best.get("defensive_gate_config")
    if isinstance(gate_raw, dict):
        return PresetGateConfig.from_dict(cast(Mapping[str, Any], gate_raw)), best

    params_raw = best.get("params")
    if isinstance(params_raw, dict):
        return gate_config_from_trial_params(cast(dict[str, Any], params_raw), "defensive"), best

    msg = "best_trial に defensive_gate_config / params が無い"
    raise ValueError(msg)


def run_pg7_defensive_gate_recovery(
    *,
    cache_root: Path = DEFAULT_CACHE_ROOT,
    output_root: Path = PG7_OUTPUT_ROOT,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    n_total_races: int = PERFORMANCE_AUDIT_N_RACES,
    output_json_name: str = DEFAULT_OUTPUT_JSON,
    enqueue_identity_gate_trial: bool = True,
    extra_enqueue_trial_params: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """PG-7 守備のみ購入後ゲート Optuna を実行し JSON を保存する."""
    import optuna

    purchased_by_key = load_pg7_decouple_purchased_cache(cache_root)
    output_root.mkdir(parents=True, exist_ok=True)

    before_metrics, before_pairwise, before_score, before_detail = evaluate_defensive_gate_trial(
        purchased_by_key,
        _IDENTITY_GATE,
        n_total_races=n_total_races,
    )

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        defensive_gate = suggest_preset_gate_config(trial, "defensive")
        metrics, pairwise, score, detail = evaluate_defensive_gate_trial(
            purchased_by_key,
            defensive_gate,
            n_total_races=n_total_races,
        )
        trial.set_user_attr("defensive_gate_config", defensive_gate.to_dict())
        trial.set_user_attr("defensive_metrics", _metrics_to_dict({"defensive": metrics})["defensive"])
        trial.set_user_attr("pairwise_vs_standard", pairwise)
        trial.set_user_attr("g_corr_met", detail["g_corr_met"])
        trial.set_user_attr("g_band_defensive_met", detail["g_band_defensive_met"])
        trial.set_user_attr("roi_target_met", detail["roi_target_met"])
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "roi_pct": detail["roi_pct"],
                "purchase_rate": detail["purchase_rate"],
                "g_corr_met": detail["g_corr_met"],
                "g_band_defensive_met": detail["g_band_defensive_met"],
                "roi_target_met": detail["roi_target_met"],
                "params": dict(trial.params),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=OPTUNA_STUDY_NAME, sampler=sampler)

    if enqueue_identity_gate_trial:
        study.enqueue_trial(defensive_identity_gate_trial_params())
        logger.info("pg7_defensive_gate_identity_enqueued")
    for params in extra_enqueue_trial_params or []:
        study.enqueue_trial(params)
        logger.info("pg7_defensive_gate_extra_enqueued", params=params)

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_gate = gate_config_from_trial_params(best_trial.params, "defensive")
    best_metrics, best_pairwise, best_score, best_detail = evaluate_defensive_gate_trial(
        purchased_by_key,
        best_gate,
        n_total_races=n_total_races,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "pg7_defensive_gate_recovery_optuna",
        "study_name": OPTUNA_STUDY_NAME,
        "n_trials": n_trials,
        "seed": seed,
        "n_total_races": n_total_races,
        "cache_root": str(cache_root),
        "cache_paths": {k: str(resolve_pg7_decouple_cache_paths(cache_root)[k]) for k in DECOUPLE_CACHE_FILENAMES},
        "defensive_pr_reference_band": list(DEFENSIVE_PR_BAND),
        "corr_threshold": CORR_THRESHOLD,
        "overlap_threshold": OVERLAP_THRESHOLD,
        "roi_target_pct": ROI_TARGET_PCT,
        "before_no_gate": {
            "defensive_metrics": _metrics_to_dict({"defensive": before_metrics})["defensive"],
            "pairwise_vs_standard": before_pairwise,
            "score": before_score,
            "detail": before_detail,
        },
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "params": dict(best_trial.params),
            "defensive_gate_config": best_gate.to_dict(),
            "defensive_metrics": _metrics_to_dict({"defensive": best_metrics})["defensive"],
            "pairwise_vs_standard": best_pairwise,
            "detail": best_detail,
            "g_corr_met": best_detail["g_corr_met"],
            "g_band_defensive_met": best_detail["g_band_defensive_met"],
            "roi_target_met": best_detail["roi_target_met"],
        },
        "after_best_gate": {
            "roi_pct": best_detail["roi_pct"],
            "purchase_rate": best_detail["purchase_rate"],
            "g_corr_met": best_detail["g_corr_met"],
            "g_band_defensive_met": best_detail["g_band_defensive_met"],
            "roi_target_met": best_detail["roi_target_met"],
        },
        "delta_roi_pct": best_detail["roi_pct"] - before_detail["roi_pct"],
        "plateau": plateau,
        "trial_summaries": trial_summaries,
        "standard_focus_gate_policy": "identity (fixed)",
    }
    json_path = output_root / output_json_name
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["json_path"] = str(json_path)

    logger.info(
        "pg7_defensive_gate_recovery_complete",
        json_path=str(json_path),
        before_roi=before_detail["roi_pct"],
        after_roi=best_detail["roi_pct"],
        best_trial=best_trial.number,
        g_corr=best_detail["g_corr_met"],
        g_band=best_detail["g_band_defensive_met"],
        roi_target_met=best_detail["roi_target_met"],
    )
    return artifact
