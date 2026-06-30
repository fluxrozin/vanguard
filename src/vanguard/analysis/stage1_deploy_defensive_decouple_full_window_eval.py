"""PG-7 defensive decouple best 全窓再評価 (G-CORR · G-BAND · 500 vs 4961 比較)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    load_performance_audit_oof,
)
from vanguard.analysis.object_coercion import as_float
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    CORR_THRESHOLD,
    DEFAULT_OUTPUT_ROOT,
    OVERLAP_THRESHOLD,
    PERFORMANCE_AUDIT_N_RACES,
    ROI_TARGET_PCT,
    DefensiveDecoupleMetrics,
    DeployDefensiveDecoupleKnobs,
    assign_decouple_tier,
    collect_defensive_decouple_purchased,
    compute_def_vs_std_pairwise,
    defensive_decouple_knobs_from_dict,
    defensive_decouple_knobs_to_dict,
    metrics_to_dict,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    PresetGatedMetrics,
    _metrics_to_dict,
    compute_preset_pairwise_stats,
    evaluate_preset_gated_metrics,
    g_band_met,
    g_pr_product_order,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    DEFAULT_FOCUS_THROTTLE_EXPORT,
    PRESET_PR_REFERENCE_BANDS,
    PresetKey,
    collect_focus_purchased_with_throttle_knobs,
    collect_steady_standard_purchased,
    compute_purchase_rate,
    focus_throttle_knobs_from_remediation_config,
    recovery_rate_pct_from_purchased,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    DEFAULT_OUTPUT_ROOT as PG8_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    _prepare_audit_eval_paths,
    load_deploy_remediation_config,
)

logger = structlog.get_logger()

DEFAULT_OPTUNA_JSON = DEFAULT_OUTPUT_ROOT / "defensive_decouple_optuna.json"
DEFAULT_TRIAL_NUMBER = 17
DEFAULT_OUTPUT_JSON = "defensive_decouple_best_full_window.json"
DEFAULT_FOCUS_CONFIG = PG8_OUTPUT_ROOT / DEFAULT_FOCUS_THROTTLE_EXPORT
DEFAULT_REMEDIATION_CONFIG = Path("artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json")

DECOUPLE_CACHE_FILENAMES: dict[PresetKey, str] = {
    "standard": "standard_purchased_defensive_decouple_cache.csv",
    "focus": "focus_purchased_defensive_decouple_cache.csv",
    "defensive": "defensive_purchased_defensive_decouple_cache.csv",
}

_IDENTITY_GATE = PresetGateConfig()


def _find_defensive_decouple_trial_record(payload: dict[str, Any], trial_number: int) -> dict[str, Any]:
    """defensive decouple Optuna JSON から trial レコードを探す."""
    best_raw = payload.get("best_trial")
    best = cast(dict[str, Any], best_raw) if isinstance(best_raw, dict) else {}
    best_num = best.get("number", best.get("trial"))
    if int(best_num if best_num is not None else -1) == trial_number:
        return best

    plateau_raw = payload.get("plateau")
    if isinstance(plateau_raw, dict):
        plateau_best = plateau_raw.get("best_trial")
        if isinstance(plateau_best, dict) and int(plateau_best.get("number", -1)) == trial_number:
            return cast(dict[str, Any], plateau_best)

    for key in ("trial_summaries", "trials"):
        rows = payload.get(key)
        trial_list = rows if isinstance(rows, list) else []
        for row in trial_list:
            if not isinstance(row, dict):
                continue
            row_number = row.get("trial", row.get("number"))
            if int(row_number if row_number is not None else -1) == trial_number:
                return cast(dict[str, Any], row)

    msg = f"defensive decouple trial #{trial_number} が Optuna JSON に無い"
    raise ValueError(msg)


def load_defensive_decouple_best_knobs(
    optuna_json_path: Path = DEFAULT_OPTUNA_JSON,
    *,
    trial_number: int = DEFAULT_TRIAL_NUMBER,
) -> tuple[DeployDefensiveDecoupleKnobs, dict[str, Any]]:
    """PG-7 Optuna JSON から best knobs を読み込む."""
    if not optuna_json_path.is_file():
        msg = f"PG-7 Optuna JSON が無い: {optuna_json_path}"
        raise FileNotFoundError(msg)

    payload = json.loads(optuna_json_path.read_text(encoding="utf-8"))
    record = _find_defensive_decouple_trial_record(payload, trial_number)

    knobs_raw = record.get("knobs")
    if isinstance(knobs_raw, dict):
        knobs = defensive_decouple_knobs_from_dict(cast(Mapping[str, object], knobs_raw))
    else:
        params_raw = record.get("params")
        if not isinstance(params_raw, dict):
            msg = f"trial #{trial_number} に knobs / params が無い"
            raise ValueError(msg)
        knobs = defensive_decouple_knobs_from_dict(cast(Mapping[str, object], params_raw))

    meta: dict[str, Any] = {
        "trial_number": trial_number,
        "score": record.get("score", record.get("value")),
        "decouple_success": record.get("decouple_success"),
        "tier": record.get("tier"),
        "source": str(optuna_json_path),
    }
    metrics_raw = record.get("metrics")
    if isinstance(metrics_raw, dict):
        meta["optuna_window_metrics"] = metrics_raw

    optuna_window = payload.get("max_races_per_window")
    if isinstance(optuna_window, int):
        meta["optuna_max_races_per_window"] = optuna_window

    return knobs, meta


def collect_defensive_decouple_triple_preset_purchased(
    knobs: DeployDefensiveDecoupleKnobs,
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    fixed_focus_config_path: Path = DEFAULT_FOCUS_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path,
    max_races_per_window: int = 0,
) -> dict[PresetKey, pd.DataFrame]:
    """PG-7 守備 + 標準 baseline + Stage1 固定集中で全窓購入行を収集する."""
    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )
    fixed_focus = focus_throttle_knobs_from_remediation_config(fixed_focus_config_path)

    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=work_root,
    )

    standard = collect_steady_standard_purchased(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    defensive = collect_defensive_decouple_purchased(
        knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    focus = collect_focus_purchased_with_throttle_knobs(
        fixed_focus,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    return {"standard": standard, "focus": focus, "defensive": defensive}


def write_defensive_decouple_purchased_cache(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
    output_root: Path,
) -> dict[PresetKey, str]:
    """PG-7 全窓購入 CSV を output_root に書き出す."""
    output_root.mkdir(parents=True, exist_ok=True)
    paths: dict[PresetKey, str] = {}
    for key, frame in purchased_by_key.items():
        cache_path = output_root / DECOUPLE_CACHE_FILENAMES[key]
        frame.to_csv(cache_path, index=False)
        paths[key] = str(cache_path)
        logger.info(
            "defensive_decouple_cache_written",
            preset_key=key,
            n_bets=len(frame),
            path=str(cache_path),
        )
    return paths


def _defensive_g_band_met(purchase_rate: float) -> bool:
    """守備 preset の参戦率が PRESET_PR_REFERENCE_BANDS 内か."""
    low, high = PRESET_PR_REFERENCE_BANDS["defensive"]
    return low <= purchase_rate <= high


def _g_corr_met(pairwise: dict[str, object]) -> bool:
    """守備 vs 標準の G-CORR 充足判定."""
    corr = pairwise.get("return_correlation")
    overlap = pairwise.get("overlap_pct_of_defensive")
    abs_corr = abs(float(corr)) if isinstance(corr, (int, float)) else 1.0
    overlap_val = float(overlap) if isinstance(overlap, (int, float)) else 1.0
    return abs_corr < CORR_THRESHOLD and overlap_val < OVERLAP_THRESHOLD


def _build_decouple_metrics(
    defensive: pd.DataFrame,
    standard: pd.DataFrame,
    *,
    n_total_races: int,
) -> tuple[DefensiveDecoupleMetrics, dict[str, object]]:
    """守備 decouple メトリクスと pairwise を構築する."""
    pairwise = compute_def_vs_std_pairwise(defensive, standard)
    metrics = DefensiveDecoupleMetrics(
        purchase_rate=compute_purchase_rate(defensive, n_total_races),
        n_bets=len(defensive),
        n_races=int(defensive["race_id"].nunique()) if not defensive.empty else 0,
        recovery_rate_pct=recovery_rate_pct_from_purchased(defensive),
        return_correlation_vs_standard=as_float(pairwise.get("return_correlation")),
        overlap_pct_of_defensive=as_float(pairwise.get("overlap_pct_of_defensive")),
        overlap_pct_of_standard=as_float(pairwise.get("overlap_pct_of_standard")),
    )
    return metrics, pairwise


def _goal_summary(
    decouple_metrics: DefensiveDecoupleMetrics,
    pairwise_vs_standard: dict[str, object],
    preset_metrics: dict[PresetKey, PresetGatedMetrics],
    preset_pairwise: list[dict[str, Any]],
) -> dict[str, Any]:
    """G-CORR · G-BAND (守備) · G-PR · G-ROI の充足状況."""
    g_corr = _g_corr_met(pairwise_vs_standard)
    g_band_defensive = _defensive_g_band_met(decouple_metrics.purchase_rate)
    pr_foc = preset_metrics["focus"].purchase_rate
    pr_std = preset_metrics["standard"].purchase_rate
    pr_def = decouple_metrics.purchase_rate
    g_pr = g_pr_product_order(pr_foc, pr_std, pr_def)
    g_band_all = g_band_met(preset_metrics)
    roi = decouple_metrics.recovery_rate_pct
    g_roi = roi is not None and roi >= ROI_TARGET_PCT
    return {
        "g_corr": g_corr,
        "g_band_defensive": g_band_defensive,
        "g_band_all_presets": g_band_all,
        "g_pr_product_order": g_pr,
        "g_roi_defensive": g_roi,
        "purchase_rates": {"standard": pr_std, "focus": pr_foc, "defensive": pr_def},
        "preset_pr_reference_bands": {k: list(v) for k, v in PRESET_PR_REFERENCE_BANDS.items()},
        "corr_threshold": CORR_THRESHOLD,
        "overlap_threshold": OVERLAP_THRESHOLD,
        "pairwise_preset_stats": preset_pairwise,
    }


def _compare_optuna_vs_full_window(
    optuna_meta: dict[str, Any],
    full_metrics: DefensiveDecoupleMetrics,
    full_pairwise: dict[str, object],
) -> dict[str, Any]:
    """500 レース Optuna 窓 vs 全窓メトリクス比較."""
    optuna_metrics_raw = optuna_meta.get("optuna_window_metrics")
    optuna_metrics = cast(dict[str, Any], optuna_metrics_raw) if isinstance(optuna_metrics_raw, dict) else {}

    def _delta(full_val: float | None, optuna_key: str) -> float | None:
        optuna_val = optuna_metrics.get(optuna_key)
        if full_val is None or not isinstance(optuna_val, (int, float)):
            return None
        return full_val - float(optuna_val)

    return {
        "optuna_max_races_per_window": optuna_meta.get("optuna_max_races_per_window", 500),
        "optuna_trial_number": optuna_meta.get("trial_number"),
        "optuna_window": {
            "purchase_rate": optuna_metrics.get("purchase_rate"),
            "recovery_rate_pct": optuna_metrics.get("recovery_rate_pct"),
            "return_correlation_vs_standard": optuna_metrics.get("return_correlation_vs_standard"),
            "overlap_pct_of_defensive": optuna_metrics.get("overlap_pct_of_defensive"),
            "tier": optuna_meta.get("tier"),
        },
        "full_window": metrics_to_dict(full_metrics),
        "full_window_pairwise_vs_standard": full_pairwise,
        "delta_full_minus_optuna": {
            "purchase_rate": _delta(full_metrics.purchase_rate, "purchase_rate"),
            "recovery_rate_pct": _delta(full_metrics.recovery_rate_pct, "recovery_rate_pct"),
            "return_correlation_vs_standard": _delta(
                full_metrics.return_correlation_vs_standard,
                "return_correlation_vs_standard",
            ),
            "overlap_pct_of_defensive": _delta(
                full_metrics.overlap_pct_of_defensive,
                "overlap_pct_of_defensive",
            ),
        },
        "pg7_holds_on_full_window": _g_corr_met(full_pairwise),
    }


def run_defensive_decouple_best_full_window_eval(
    *,
    optuna_json_path: Path = DEFAULT_OPTUNA_JSON,
    trial_number: int = DEFAULT_TRIAL_NUMBER,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    fixed_focus_config_path: Path = DEFAULT_FOCUS_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    output_json_name: str = DEFAULT_OUTPUT_JSON,
    skip_milp_recollect: bool = False,
) -> dict[str, Any]:
    """PG-7 best 全窓 MILP 再収集 + G-CORR / G-BAND 評価."""
    knobs, trial_meta = load_defensive_decouple_best_knobs(
        optuna_json_path,
        trial_number=trial_number,
    )

    resolved_work = work_root or (output_root / "_work_pg7_full_window")
    cache_root = output_root / "defensive_decouple_purchased_cache"
    cache_paths = {key: cache_root / DECOUPLE_CACHE_FILENAMES[key] for key in DECOUPLE_CACHE_FILENAMES}

    if skip_milp_recollect and all(path.is_file() for path in cache_paths.values()):
        purchased_by_key = {key: pd.read_csv(path) for key, path in cache_paths.items()}
        logger.info("defensive_decouple_full_window_cache_hit", cache_root=str(cache_root))
    else:
        logger.info("defensive_decouple_full_window_milp_recollect_start", n_races=PERFORMANCE_AUDIT_N_RACES)
        purchased_by_key = collect_defensive_decouple_triple_preset_purchased(
            knobs,
            oof_path=oof_path,
            remediation_config_path=remediation_config_path,
            fixed_focus_config_path=fixed_focus_config_path,
            params_toml=params_toml,
            work_root=resolved_work,
            max_races_per_window=0,
        )
        write_defensive_decouple_purchased_cache(purchased_by_key, cache_root)

    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    n_total_races = int(oof_df["race_id"].nunique()) if not oof_df.empty else PERFORMANCE_AUDIT_N_RACES

    standard = purchased_by_key["standard"]
    defensive = purchased_by_key["defensive"]
    decouple_metrics, pairwise_vs_standard = _build_decouple_metrics(
        defensive,
        standard,
        n_total_races=n_total_races,
    )
    tier = assign_decouple_tier(decouple_metrics)

    preset_gated_metrics = {
        key: evaluate_preset_gated_metrics(
            purchased_by_key[key],
            _IDENTITY_GATE,
            preset_key=key,
            n_total_races=n_total_races,
        )
        for key in purchased_by_key
    }
    preset_pairwise = compute_preset_pairwise_stats(purchased_by_key)
    goals = _goal_summary(decouple_metrics, pairwise_vs_standard, preset_gated_metrics, preset_pairwise)
    optuna_comparison = _compare_optuna_vs_full_window(trial_meta, decouple_metrics, pairwise_vs_standard)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "defensive_decouple_best_full_window_eval",
        "standard_baseline": "steady_trial_v1",
        "oof_path": str(oof_path),
        "n_total_races": n_total_races,
        "pg7": {
            "optuna_json": str(optuna_json_path),
            "trial_number": trial_number,
            "trial_meta": trial_meta,
            "knobs": defensive_decouple_knobs_to_dict(knobs),
        },
        "cache_paths": {k: str(v) for k, v in cache_paths.items()},
        "defensive_vs_standard": {
            "metrics": metrics_to_dict(decouple_metrics),
            "pairwise": pairwise_vs_standard,
            "tier": tier,
        },
        "triple_preset_context": {
            "per_preset_metrics": _metrics_to_dict(preset_gated_metrics),
            "pairwise_stats": preset_pairwise,
        },
        "goal_assessment": goals,
        "optuna_vs_full_window": optuna_comparison,
    }

    output_root.mkdir(parents=True, exist_ok=True)
    json_path = output_root / output_json_name
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["json_path"] = str(json_path)

    logger.info(
        "defensive_decouple_full_window_complete",
        json_path=str(json_path),
        tier=tier,
        g_corr=goals["g_corr"],
        g_band_defensive=goals["g_band_defensive"],
        pg7_holds=optuna_comparison["pg7_holds_on_full_window"],
        defensive_pr=decouple_metrics.purchase_rate,
        defensive_roi=decouple_metrics.recovery_rate_pct,
        corr=decouple_metrics.return_correlation_vs_standard,
        overlap=decouple_metrics.overlap_pct_of_defensive,
    )
    return artifact
