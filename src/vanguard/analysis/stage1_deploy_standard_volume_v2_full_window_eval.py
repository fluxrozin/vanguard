"""PG-8 volume_v2 best 全窓再評価 + PG-3 購入後ゲート適用."""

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
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    PresetGatedMetrics,
    _metrics_to_dict,
    compute_preset_pairwise_stats,
    evaluate_preset_gated_metrics,
    evaluate_trial_gate_bundle,
    g_band_met,
    g_pr_product_order,
    load_pg3_trial_gate_bundle,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    DEFAULT_FOCUS_THROTTLE_EXPORT,
    PRESET_PR_REFERENCE_BANDS,
    PresetKey,
    collect_baseline_defensive_purchased,
    collect_focus_purchased_with_throttle_knobs,
    focus_throttle_knobs_from_remediation_config,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    DEFAULT_OUTPUT_ROOT as PG8_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    BetTypeProfile,
    DeployPortfolioLevers,
    DeployRaceGateParams,
    _prepare_audit_eval_paths,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_OUTPUT_ROOT,
    PERFORMANCE_AUDIT_N_RACES,
    DeployStandardVolumeV2Knobs,
    DoctrineMode,
    SelectorMode,
    WidePostPolicy,
    collect_standard_volume_v2_purchased,
    volume_v2_knobs_from_dict,
    volume_v2_knobs_to_dict,
)
from vanguard.services.tactical_policy import TacticalObjectiveMode

logger = structlog.get_logger()

DEFAULT_VOLUME_V2_OPTUNA_JSON = DEFAULT_OUTPUT_ROOT / "standard_volume_v2_optuna.json"
DEFAULT_VOLUME_V2_EXTENDED_BLOCK = DEFAULT_OUTPUT_ROOT / "pg8_standard_volume_v2_block_extended.json"
DEFAULT_VOLUME_V2_TRIAL_NUMBER = 15
DEFAULT_PG3_V3_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_deploy_postpurchase_gate_optuna/stage1_deploy_postpurchase_gate_optuna_v3_gband.json"
)
DEFAULT_PG3_GATE_TRIAL_NUMBER = 65
DEFAULT_PG3_GATE_TRIAL_V2 = 200
DEFAULT_OUTPUT_JSON = "volume_v2_best_full_window_with_gates.json"
DEFAULT_FOCUS_CONFIG = PG8_OUTPUT_ROOT / DEFAULT_FOCUS_THROTTLE_EXPORT
DEFAULT_REMEDIATION_CONFIG = Path("artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json")

VOLUME_V2_CACHE_FILENAMES: dict[PresetKey, str] = {
    "standard": "standard_purchased_volume_v2_cache.csv",
    "focus": "focus_purchased_volume_v2_cache.csv",
    "defensive": "defensive_purchased_volume_v2_cache.csv",
}

_IDENTITY_GATE = PresetGateConfig()


def volume_v2_knobs_from_optuna_trial_params(params: Mapping[str, object]) -> DeployStandardVolumeV2Knobs:
    """Optuna trial params (vol_ 接頭辞付き / volume_v2_knobs_to_dict 形式) から knobs を復元する."""
    if "doctrine_mode" in params or "race_gates" in params:
        return volume_v2_knobs_from_dict(params)

    profile_raw = str(params.get("vol_bet_type_profile", "default"))
    bet_type_profile = cast(
        BetTypeProfile,
        profile_raw if profile_raw in {"default", "win_heavy", "exacta_only", "no_trio"} else "default",
    )
    race_gates = DeployRaceGateParams(
        min_total_expected_profit_jpy=int(as_float(params.get("vol_min_total_expected_profit_jpy")) or 0),
        gate_min_profit_p10_jpy=as_float(params.get("vol_gate_min_profit_p10_jpy")) or -1_000_000.0,
        gate_max_concentration_share=as_float(params.get("vol_gate_max_concentration_share")) or 1.0,
        gate_min_ticket_count=as_int(params.get("vol_gate_min_ticket_count")) or 1,
        min_distinct_horses=as_int(params.get("vol_min_distinct_horses")) or 1,
    )
    portfolio_levers = DeployPortfolioLevers(
        normalize_budget_jpy=as_int(params.get("vol_normalize_budget_jpy")) or 3000,
        single_race_max_tickets_total=as_int(params.get("vol_max_tickets_total")) or 20,
        ev_threshold_bump=as_float(params.get("vol_ev_threshold_bump")) or 0.0,
        bet_type_profile=bet_type_profile,
    )
    doctrine_raw = str(params.get("vol_doctrine_mode", "doctrine_volume_override"))
    objective_raw = str(params.get("vol_objective_mode", "max_expected_profit"))
    wide_raw = str(params.get("vol_wide_post_policy", "keep_all"))
    selector_raw = str(params.get("vol_selector_mode", "milp"))
    doctrine_choices = {"full_bt_doctrine", "doctrine_volume_override", "greedy_volume", "free_bet_types"}
    objective_choices = {"min_drawdown", "max_expected_profit", "max_hit_frequency"}
    doctrine_mode = cast(
        DoctrineMode,
        doctrine_raw if doctrine_raw in doctrine_choices else "doctrine_volume_override",
    )
    objective_mode = cast(
        TacticalObjectiveMode,
        objective_raw if objective_raw in objective_choices else "max_expected_profit",
    )
    return DeployStandardVolumeV2Knobs(
        doctrine_mode=doctrine_mode,
        objective_mode=objective_mode,
        wide_post_policy=cast(
            WidePostPolicy,
            wide_raw if wide_raw in {"exclude_wide", "keep_all"} else "keep_all",
        ),
        selector_mode=cast(
            SelectorMode,
            selector_raw if selector_raw in {"milp", "greedy"} else "milp",
        ),
        min_eri_delta=as_float(params.get("vol_min_eri_delta")) or 0.0,
        max_tickets_total=portfolio_levers.single_race_max_tickets_total,
        ev_threshold_relief=as_float(params.get("vol_ev_threshold_relief")) or 0.0,
        or_hit_weight=as_float(params.get("vol_or_hit_weight")) or 0.0,
        ticket_count_weight=as_float(params.get("vol_ticket_count_weight")) or 0.0,
        race_gates=race_gates,
        portfolio_levers=portfolio_levers,
    )


def _find_volume_v2_trial_record(payload: dict[str, Any], trial_number: int) -> dict[str, Any]:
    """volume_v2 Optuna JSON から trial レコードを探す."""
    best_raw = payload.get("best_trial")
    best = cast(dict[str, Any], best_raw) if isinstance(best_raw, dict) else {}
    best_num = best.get("trial", best.get("number"))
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

    msg = f"volume_v2 trial #{trial_number} が Optuna JSON に無い"
    raise ValueError(msg)


def load_volume_v2_best_knobs(
    optuna_json_path: Path = DEFAULT_VOLUME_V2_OPTUNA_JSON,
    *,
    trial_number: int = DEFAULT_VOLUME_V2_TRIAL_NUMBER,
    extended_block_path: Path = DEFAULT_VOLUME_V2_EXTENDED_BLOCK,
) -> tuple[DeployStandardVolumeV2Knobs, dict[str, Any]]:
    """volume_v2 Optuna JSON (または拡張ブロック) から best knobs を読み込む."""
    if optuna_json_path.is_file():
        payload = json.loads(optuna_json_path.read_text(encoding="utf-8"))
        record = _find_volume_v2_trial_record(payload, trial_number)
        params_raw = record.get("params")
        if isinstance(params_raw, dict):
            knobs = volume_v2_knobs_from_optuna_trial_params(cast(dict[str, object], params_raw))
            meta = {
                "trial_number": trial_number,
                "score": record.get("score", record.get("value")),
                "standard_uplift_success": record.get("standard_uplift_success"),
                "source": str(optuna_json_path),
            }
            return knobs, meta

    if extended_block_path.is_file():
        block = json.loads(extended_block_path.read_text(encoding="utf-8"))
        knobs = volume_v2_knobs_from_dict(block)
        meta = {
            "trial_number": trial_number,
            "source": str(extended_block_path),
            "fallback": "extended_block",
        }
        return knobs, meta

    msg = f"volume_v2 knobs の読み込み元が無い: {optuna_json_path} / {extended_block_path}"
    raise FileNotFoundError(msg)


def collect_volume_v2_triple_preset_purchased(
    knobs: DeployStandardVolumeV2Knobs,
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    fixed_focus_config_path: Path = DEFAULT_FOCUS_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path,
    max_races_per_window: int = 0,
) -> dict[PresetKey, pd.DataFrame]:
    """volume_v2 標準 + Stage1 固定集中 + FPA009 守備で全窓購入行を収集する."""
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

    standard = collect_standard_volume_v2_purchased(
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
    defensive = collect_baseline_defensive_purchased(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    return {"standard": standard, "focus": focus, "defensive": defensive}


def write_volume_v2_purchased_cache(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
    output_root: Path,
) -> dict[PresetKey, str]:
    """volume_v2 全窓購入 CSV を output_root に書き出す."""
    output_root.mkdir(parents=True, exist_ok=True)
    paths: dict[PresetKey, str] = {}
    for key, frame in purchased_by_key.items():
        cache_path = output_root / VOLUME_V2_CACHE_FILENAMES[key]
        frame.to_csv(cache_path, index=False)
        paths[key] = str(cache_path)
        logger.info("volume_v2_cache_written", preset_key=key, n_bets=len(frame), path=str(cache_path))
    return paths


def _evaluate_frames_as_metrics(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
    *,
    n_total_races: int,
) -> dict[PresetKey, PresetGatedMetrics]:
    """ゲート無し (identity) で各プリセット指標を算出する."""
    return {
        key: evaluate_preset_gated_metrics(
            purchased,
            _IDENTITY_GATE,
            preset_key=key,
            n_total_races=n_total_races,
        )
        for key, purchased in purchased_by_key.items()
    }


def _goal_summary(
    metrics: dict[PresetKey, PresetGatedMetrics],
    pairwise: list[dict[str, Any]],
) -> dict[str, Any]:
    """G-ROI / G-YEAR / G-PR / G-BAND / G-CORR の充足状況."""
    keys: tuple[PresetKey, ...] = ("standard", "focus", "defensive")
    g_roi = all((m.recovery_pct("overall") or 0.0) >= 100.0 for m in metrics.values())
    g_year = all(
        (metrics[k].recovery_pct("year_2025") or 0.0) >= 100.0
        and (metrics[k].recovery_pct("year_2026_ytd") or 0.0) >= 100.0
        for k in keys
    )
    pr_foc = metrics["focus"].purchase_rate
    pr_std = metrics["standard"].purchase_rate
    pr_def = metrics["defensive"].purchase_rate
    g_pr = g_pr_product_order(pr_foc, pr_std, pr_def)
    g_corr = True
    for row in pairwise:
        corr = row.get("return_correlation")
        if isinstance(corr, (int, float)) and abs(float(corr)) >= 0.4:
            g_corr = False
        ov_a = row.get("overlap_pct_of_a")
        if isinstance(ov_a, (int, float)) and float(ov_a) >= 0.4:
            g_corr = False
    return {
        "g_roi": g_roi,
        "g_year": g_year,
        "g_pr_product_order": g_pr,
        "g_band_met": g_band_met(metrics),
        "g_corr": g_corr,
        "purchase_rates": {"standard": pr_std, "focus": pr_foc, "defensive": pr_def},
        "preset_pr_reference_bands": {k: list(v) for k, v in PRESET_PR_REFERENCE_BANDS.items()},
    }


def run_volume_v2_best_full_window_with_gates(
    *,
    volume_v2_optuna_json: Path = DEFAULT_VOLUME_V2_OPTUNA_JSON,
    volume_v2_trial_number: int = DEFAULT_VOLUME_V2_TRIAL_NUMBER,
    pg3_optuna_json: Path = DEFAULT_PG3_V3_OPTUNA_JSON,
    pg3_gate_trial_number: int = DEFAULT_PG3_GATE_TRIAL_NUMBER,
    pg3_gate_choice_note: str | None = None,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    fixed_focus_config_path: Path = DEFAULT_FOCUS_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    output_json_name: str = DEFAULT_OUTPUT_JSON,
    skip_milp_recollect: bool = False,
) -> dict[str, Any]:
    """volume_v2 best 全窓 MILP 再収集 + PG-3 購入後ゲート適用評価."""
    knobs, volume_v2_meta = load_volume_v2_best_knobs(
        volume_v2_optuna_json,
        trial_number=volume_v2_trial_number,
    )
    gate_configs, gate_trial_meta = load_pg3_trial_gate_bundle(
        pg3_optuna_json,
        trial_number=pg3_gate_trial_number,
    )

    resolved_work = work_root or (output_root / "_work_volume_v2_full_window")
    cache_root = output_root / "volume_v2_purchased_cache"
    cache_paths = {key: cache_root / VOLUME_V2_CACHE_FILENAMES[key] for key in VOLUME_V2_CACHE_FILENAMES}

    if skip_milp_recollect and all(path.is_file() for path in cache_paths.values()):
        purchased_by_key = {key: pd.read_csv(path) for key, path in cache_paths.items()}
        logger.info("volume_v2_full_window_cache_hit", cache_root=str(cache_root))
    else:
        logger.info("volume_v2_full_window_milp_recollect_start", n_races=PERFORMANCE_AUDIT_N_RACES)
        purchased_by_key = collect_volume_v2_triple_preset_purchased(
            knobs,
            oof_path=oof_path,
            remediation_config_path=remediation_config_path,
            fixed_focus_config_path=fixed_focus_config_path,
            params_toml=params_toml,
            work_root=resolved_work,
            max_races_per_window=0,
        )
        write_volume_v2_purchased_cache(purchased_by_key, cache_root)

    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    n_total_races = int(oof_df["race_id"].nunique()) if not oof_df.empty else PERFORMANCE_AUDIT_N_RACES

    before_metrics = _evaluate_frames_as_metrics(purchased_by_key, n_total_races=n_total_races)
    before_pairwise = compute_preset_pairwise_stats(purchased_by_key)
    before_goals = _goal_summary(before_metrics, before_pairwise)

    after_metrics, after_pairwise, gate_score, adoption_tier = evaluate_trial_gate_bundle(
        purchased_by_key,
        gate_configs,
        objective_mode="v3_g_band",
    )
    after_goals = _goal_summary(after_metrics, after_pairwise)

    gate_choice = pg3_gate_choice_note or (
        f"PG-3 v3 G-BAND best #{pg3_gate_trial_number} を採用 — "
        "G-BAND 目的で探索済み · 製品 G-PR 順 (focus>standard>defensive) と整合 · "
        f"v2 #{DEFAULT_PG3_GATE_TRIAL_V2} (FPA012 監査) は FPA009 baseline MILP 向け · "
        "volume_v2 併用評価には v3 を優先"
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "volume_v2_best_full_window_with_postpurchase_gates",
        "n_total_races": n_total_races,
        "volume_v2": {
            "optuna_json": str(volume_v2_optuna_json),
            "trial_number": volume_v2_trial_number,
            "trial_meta": volume_v2_meta,
            "knobs": volume_v2_knobs_to_dict(knobs),
            "optuna_500_race_standard_pr": 0.182,
        },
        "postpurchase_gates": {
            "optuna_json": str(pg3_optuna_json),
            "trial_number": pg3_gate_trial_number,
            "trial_meta": gate_trial_meta,
            "gate_configs": {key: gate_configs[key].to_dict() for key in gate_configs},
            "choice_rationale": gate_choice,
            "objective_mode": "v3_g_band",
            "gate_score": gate_score,
            "adoption_tier": adoption_tier,
        },
        "cache_paths": dict(cache_paths),
        "before_gates": {
            "per_preset_metrics": _metrics_to_dict(before_metrics),
            "pairwise_stats": before_pairwise,
            "goal_assessment": before_goals,
        },
        "after_gates": {
            "per_preset_metrics": _metrics_to_dict(after_metrics),
            "pairwise_stats": after_pairwise,
            "goal_assessment": after_goals,
        },
        "delta_after_minus_before": {
            key: {
                "purchase_rate": after_metrics[key].purchase_rate - before_metrics[key].purchase_rate,
                "overall_recovery_rate_pct": (after_metrics[key].recovery_pct("overall") or 0.0)
                - (before_metrics[key].recovery_pct("overall") or 0.0),
                "year_2025_recovery_rate_pct": (after_metrics[key].recovery_pct("year_2025") or 0.0)
                - (before_metrics[key].recovery_pct("year_2025") or 0.0),
                "year_2026_ytd_recovery_rate_pct": (after_metrics[key].recovery_pct("year_2026_ytd") or 0.0)
                - (before_metrics[key].recovery_pct("year_2026_ytd") or 0.0),
            }
            for key in ("standard", "focus", "defensive")
        },
    }

    output_root.mkdir(parents=True, exist_ok=True)
    json_path = output_root / output_json_name
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["json_path"] = str(json_path)

    logger.info(
        "volume_v2_full_window_with_gates_complete",
        json_path=str(json_path),
        g_band_before=before_goals["g_band_met"],
        g_band_after=after_goals["g_band_met"],
        g_pr_after=after_goals["g_pr_product_order"],
        tier=adoption_tier,
    )
    return artifact
