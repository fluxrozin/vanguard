"""利益最大 preset 購入後ゲート帯調整 Optuna (緩和帯 20-32% · G-PR 維持)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    COMBINED_CACHE_FILENAMES,
    load_combined_remediation_purchased_cache,
    resolve_combined_cache_paths,
)
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    DEFAULT_OUTPUT_ROOT as FPA013_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    ROI_TARGET_PCT,
    PresetGateConfig,
    PresetGatedMetrics,
    _metrics_to_dict,
    evaluate_preset_gated_metrics,
    g_pr_product_order,
    gate_config_from_trial_params,
    suggest_preset_gate_config,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PRESET_PR_REFERENCE_BANDS, PresetKey
from vanguard.analysis.stage1_deploy_standard_volume_v2_full_window_eval import VOLUME_V2_CACHE_FILENAMES
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_OUTPUT_ROOT as VOLUME_V2_OUTPUT_ROOT

logger = structlog.get_logger()

DEFAULT_COMBINED_CACHE_ROOT = FPA013_OUTPUT_ROOT / "combined_remediation_purchased_cache"
DEFAULT_VOLUME_V2_FOCUS_CACHE = VOLUME_V2_OUTPUT_ROOT / "volume_v2_purchased_cache" / VOLUME_V2_CACHE_FILENAMES["focus"]
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_preset_participation_alignment")
DEFAULT_OUTPUT_JSON = "focus_gate_band_optuna.json"
DEFAULT_TRIALS = 50
DEFAULT_OPTUNA_SEED = 42
DEFAULT_SEARCH_MAX_RACES = 500
OPTUNA_STUDY_NAME = "stage1_deploy_focus_gate_band_optuna"
PERFORMANCE_AUDIT_N_RACES = 4961

FOCUS_PR_BAND = PRESET_PR_REFERENCE_BANDS["focus"]
_IDENTITY_GATE = PresetGateConfig()
ROI_PENALTY_SCALE = 12.0
G_BAND_PENALTY_SCALE = 80.0
G_BAND_BONUS = 6.0
G_PR_VIOLATION_PENALTY = 50.0
G_PR_HOLD_BONUS = 8.0
ROI_TARGET_BONUS = 10.0


def focus_identity_gate_trial_params() -> dict[str, Any]:
    """利益最大のみ identity ゲートの trial params を返す."""
    from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import SEARCH_SPACE_MONTHS

    params: dict[str, Any] = {}
    odds_suffixes = ("under_3", "3_5", "5_10", "10_20", "20_plus")
    for month in SEARCH_SPACE_MONTHS:
        params[f"focus_halt_month_{month:02d}"] = False
        params[f"focus_stake_scale_month_{month:02d}"] = 1.0
    for suffix in odds_suffixes:
        params[f"focus_exclude_odds_{suffix}"] = False
    params["focus_apply_mode"] = "global"
    return params


def resolve_focus_gate_cache_path(
    combined_cache_root: Path = DEFAULT_COMBINED_CACHE_ROOT,
    *,
    volume_v2_focus_cache: Path = DEFAULT_VOLUME_V2_FOCUS_CACHE,
) -> tuple[Path, str]:
    """利益最大購入 CSV パスを解決する."""
    combined_focus = combined_cache_root / COMBINED_CACHE_FILENAMES["focus"]
    if combined_focus.is_file():
        return combined_focus, "combined_remediation"
    if volume_v2_focus_cache.is_file():
        return volume_v2_focus_cache, "volume_v2_focus"
    msg = f"利益最大キャッシュが無い: {combined_focus} または {volume_v2_focus_cache}"
    raise FileNotFoundError(msg)


def load_focus_gate_purchased_cache(
    combined_cache_root: Path = DEFAULT_COMBINED_CACHE_ROOT,
) -> tuple[dict[PresetKey, pd.DataFrame], str]:
    """利益最大探索用に 3 系 CSV を読み込む (標準·守備は identity 固定)."""
    cache_paths = resolve_combined_cache_paths(combined_cache_root)
    if all(path.is_file() for path in cache_paths.values()):
        return load_combined_remediation_purchased_cache(combined_cache_root), "combined_remediation"

    focus_path, focus_source = resolve_focus_gate_cache_path(combined_cache_root)
    if cache_paths["standard"].is_file() and cache_paths["defensive"].is_file():
        purchased = load_combined_remediation_purchased_cache(combined_cache_root)
        purchased["focus"] = pd.read_csv(focus_path)
        return purchased, f"{focus_source}_with_combined_std_def"

    msg = f"3 系キャッシュが不足: {combined_cache_root} (standard/defensive 必須)"
    raise FileNotFoundError(msg)


def _focus_pr_band_met(purchase_rate: float) -> bool:
    low, high = FOCUS_PR_BAND
    return low <= purchase_rate <= high


def compute_focus_gate_band_score(
    metrics_by_key: dict[PresetKey, PresetGatedMetrics],
) -> tuple[float, dict[str, Any]]:
    """利益最大帯 · G-PR · ROI 志向スコア."""
    focus_metrics = metrics_by_key["focus"]
    roi = focus_metrics.recovery_pct("overall")
    pr_foc = focus_metrics.purchase_rate
    pr_std = metrics_by_key["standard"].purchase_rate
    pr_def = metrics_by_key["defensive"].purchase_rate
    g_band = _focus_pr_band_met(pr_foc)
    g_pr = g_pr_product_order(pr_foc, pr_std, pr_def)

    penalty = 0.0
    bonus = 0.0
    roi_val = float(roi) if roi is not None else 0.0

    if roi is None:
        penalty += 20.0
    elif roi_val < ROI_TARGET_PCT:
        ratio = max(0.0, roi_val / ROI_TARGET_PCT)
        penalty += (1.0 - ratio) ** 2 * ROI_PENALTY_SCALE
    elif roi_val >= ROI_TARGET_PCT:
        bonus += ROI_TARGET_BONUS

    low, high = FOCUS_PR_BAND
    if pr_foc < low:
        penalty += (low - pr_foc) * G_BAND_PENALTY_SCALE
    elif pr_foc > high:
        penalty += (pr_foc - high) * G_BAND_PENALTY_SCALE
    else:
        bonus += G_BAND_BONUS

    if not g_pr:
        penalty += G_PR_VIOLATION_PENALTY
    else:
        bonus += G_PR_HOLD_BONUS

    score = roi_val + bonus - penalty
    detail = {
        "roi_pct": roi_val,
        "purchase_rate_focus": pr_foc,
        "purchase_rate_standard": pr_std,
        "purchase_rate_defensive": pr_def,
        "g_band_focus_met": g_band,
        "g_pr_product_order": g_pr,
        "roi_target_met": roi_val >= ROI_TARGET_PCT,
        "bonus": bonus,
        "penalty": penalty,
    }
    return float(score), detail


def evaluate_focus_gate_trial(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
    focus_gate: PresetGateConfig,
    *,
    n_total_races: int = PERFORMANCE_AUDIT_N_RACES,
) -> tuple[dict[PresetKey, PresetGatedMetrics], float, dict[str, Any]]:
    """利益最大のみゲート適用し 3 系指標 · スコアを返す."""
    metrics: dict[PresetKey, PresetGatedMetrics] = {}
    for key in ("standard", "focus", "defensive"):
        gate = focus_gate if key == "focus" else _IDENTITY_GATE
        metrics[key] = evaluate_preset_gated_metrics(
            purchased_by_key[key],
            gate,
            preset_key=key,
            n_total_races=n_total_races,
        )
    score, detail = compute_focus_gate_band_score(metrics)
    return metrics, score, detail


def run_focus_gate_band_optuna(
    *,
    cache_root: Path = DEFAULT_COMBINED_CACHE_ROOT,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    n_total_races: int = PERFORMANCE_AUDIT_N_RACES,
    max_races_per_window: int = DEFAULT_SEARCH_MAX_RACES,
    output_json_name: str = DEFAULT_OUTPUT_JSON,
    enqueue_identity_gate_trial: bool = True,
) -> dict[str, Any]:
    """利益最大のみ購入後ゲート Optuna を実行し JSON を保存する."""
    import optuna

    purchased_by_key, cache_source = load_focus_gate_purchased_cache(cache_root)
    output_root.mkdir(parents=True, exist_ok=True)

    before_metrics, before_score, before_detail = evaluate_focus_gate_trial(
        purchased_by_key,
        _IDENTITY_GATE,
        n_total_races=n_total_races,
    )

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        focus_gate = suggest_preset_gate_config(trial, "focus")
        metrics, score, detail = evaluate_focus_gate_trial(
            purchased_by_key,
            focus_gate,
            n_total_races=n_total_races,
        )
        trial.set_user_attr("focus_gate_config", focus_gate.to_dict())
        trial.set_user_attr("metrics", _metrics_to_dict(metrics))
        trial.set_user_attr("g_band_focus_met", detail["g_band_focus_met"])
        trial.set_user_attr("g_pr_product_order", detail["g_pr_product_order"])
        trial.set_user_attr("roi_target_met", detail["roi_target_met"])
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "roi_pct": detail["roi_pct"],
                "purchase_rate_focus": detail["purchase_rate_focus"],
                "g_band_focus_met": detail["g_band_focus_met"],
                "g_pr_product_order": detail["g_pr_product_order"],
                "roi_target_met": detail["roi_target_met"],
                "params": dict(trial.params),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=OPTUNA_STUDY_NAME, sampler=sampler)

    if enqueue_identity_gate_trial:
        study.enqueue_trial(focus_identity_gate_trial_params())
        logger.info("focus_gate_identity_enqueued")

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_gate = gate_config_from_trial_params(best_trial.params, "focus")
    best_metrics, best_score, best_detail = evaluate_focus_gate_trial(
        purchased_by_key,
        best_gate,
        n_total_races=n_total_races,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "focus_gate_band_optuna",
        "study_name": OPTUNA_STUDY_NAME,
        "n_trials": n_trials,
        "seed": seed,
        "n_total_races": n_total_races,
        "max_races_per_window": max_races_per_window,
        "cache_root": str(cache_root),
        "cache_source": cache_source,
        "focus_pr_reference_band": list(FOCUS_PR_BAND),
        "standard_defensive_gate_policy": "identity (fixed)",
        "before_no_gate": {
            "metrics": _metrics_to_dict(before_metrics),
            "score": before_score,
            "detail": before_detail,
        },
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "params": dict(best_trial.params),
            "focus_gate_config": best_gate.to_dict(),
            "metrics": _metrics_to_dict(best_metrics),
            "detail": best_detail,
            "g_band_focus_met": best_detail["g_band_focus_met"],
            "g_pr_product_order": best_detail["g_pr_product_order"],
            "roi_target_met": best_detail["roi_target_met"],
        },
        "after_best_gate": {
            "roi_pct": best_detail["roi_pct"],
            "purchase_rate_focus": best_detail["purchase_rate_focus"],
            "g_band_focus_met": best_detail["g_band_focus_met"],
            "g_pr_product_order": best_detail["g_pr_product_order"],
            "roi_target_met": best_detail["roi_target_met"],
        },
        "delta_roi_pct": best_detail["roi_pct"] - before_detail["roi_pct"],
        "plateau": plateau,
        "trial_summaries": trial_summaries,
    }
    json_path = output_root / output_json_name
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["json_path"] = str(json_path)

    logger.info(
        "focus_gate_band_optuna_complete",
        json_path=str(json_path),
        before_roi=before_detail["roi_pct"],
        after_roi=best_detail["roi_pct"],
        best_trial=best_trial.number,
        g_band=best_detail["g_band_focus_met"],
        g_pr=best_detail["g_pr_product_order"],
    )
    return artifact
