"""L4 Phase 4 PG-L4-8b: 標準 MILP + joint ゲート束 Tier S 共同 Optuna."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u4_focus_design_v31 import _summarize_optuna_plateau
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    DEFAULT_OPTUNA_SEED,
    PresetGateConfig,
    PresetKey,
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    describe_search_space,
    evaluate_trial_gate_bundle,
    suggest_preset_gate_config,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    FocusConcentrationSpec,
    FocusThrottleKnobs,
    collect_focus_purchased_with_throttle_knobs,
    focus_throttle_knobs_from_dict,
    focus_throttle_knobs_to_dict,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    _prepare_audit_eval_paths,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_REMEDIATION_CONFIG,
    collect_standard_volume_v2_purchased,
    volume_v2_knobs_from_trial,
    volume_v2_knobs_to_dict,
)
from vanguard.analysis.stage1_deploy_volume_v2_gates_joint_optuna import volume_v2_knobs_to_trial_params
from vanguard.analysis.stage1_l4_focus_milp_v7_optuna import load_fixed_l4_standard_defensive_purchased
from vanguard.analysis.stage1_l4_joint_milp_gate_v8_goals import DEFAULT_SCORING_MODE, ScoringMode
from vanguard.analysis.stage1_l4_joint_milp_gate_v8_optuna import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_V8A_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_l4_joint_milp_gate_v8b_goals import (
    L4_JOINT_MILP_GATE_V8B_LANE_ID,
    L4_JOINT_MILP_GATE_V8B_SEARCH_SPACE_VERSION,
    describe_l4_joint_milp_gate_v8b_lane,
    score_l4_postpurchase_gate_v7_bundle,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_L4_STANDARD_OPTUNA_JSON,
    DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    build_l4_milp_purchased_cache,
    load_l4_milp_purchased_cache,
    load_l4_standard_trial_volume_knobs,
    resolve_l4_milp_cache_paths,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_optuna import (
    gate_configs_from_bundle_trial_params,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = DEFAULT_V8A_OUTPUT_ROOT / "standard_escalation"
DEFAULT_OUTPUT_JSON = "stage1_l4_joint_milp_gate_v8b_optuna.json"
DEFAULT_V8A_JSON = DEFAULT_V8A_OUTPUT_ROOT / "stage1_l4_joint_milp_gate_v8_optuna.json"
DEFAULT_TRIALS = 80
OPTUNA_STUDY_NAME = "stage1_l4_joint_milp_gate_v8b"
PRESET_KEYS: tuple[PresetKey, ...] = ("standard", "focus", "defensive")


def format_joint_milp_gate_v8b_command() -> str:
    """PG-L4-8b Optuna の再現コマンド正本を返す."""
    return "uv run task analysis:stage1-l4-joint-milp-gate-v8b-optuna"


def describe_l4_joint_milp_gate_v8b_search_space() -> dict[str, Any]:
    """PG-L4-8b 探索空間メタデータ."""
    gate_base = describe_search_space(objective_mode="v3_g_band")
    lane = describe_l4_joint_milp_gate_v8b_lane()
    gate_params = int(gate_base.get("params_per_preset", 0))
    return {
        "version": L4_JOINT_MILP_GATE_V8B_SEARCH_SPACE_VERSION,
        "lane": lane,
        "standard_volume_params": 14,
        "gate_params_per_preset": gate_params,
        "total_gate_params": gate_params * 3 if gate_params else None,
        "joint_study": True,
    }


def load_joint_v8a_best_trial_record(
    v8a_json: Path = DEFAULT_V8A_JSON,
    *,
    trial_number: int | None = None,
) -> dict[str, Any]:
    """PG-L4-8a JSON から best (または指定 trial) レコードを読み込む."""
    if not v8a_json.is_file():
        msg = f"PG-L4-8a Optuna JSON が無い: {v8a_json}"
        raise FileNotFoundError(msg)
    payload = json.loads(v8a_json.read_text(encoding="utf-8"))
    if trial_number is None:
        best_raw = payload.get("best_trial")
        if not isinstance(best_raw, dict):
            msg = f"best_trial が無い: {v8a_json}"
            raise ValueError(msg)
        return cast(dict[str, Any], best_raw)
    best_raw = payload.get("best_trial")
    if isinstance(best_raw, dict) and int(best_raw.get("number", -1)) == trial_number:
        return cast(dict[str, Any], best_raw)
    for row in payload.get("trial_summaries", []):
        if isinstance(row, dict) and int(row.get("trial", -1)) == trial_number:
            return cast(dict[str, Any], row)
    msg = f"trial #{trial_number} が無い: {v8a_json}"
    raise ValueError(msg)


def load_joint_v8a_fixed_focus_knobs(
    v8a_json: Path = DEFAULT_V8A_JSON,
    *,
    trial_number: int | None = None,
) -> FocusThrottleKnobs:
    """PG-L4-8a best から固定利益最大 MILP knobs を読み込む."""
    record = load_joint_v8a_best_trial_record(v8a_json, trial_number=trial_number)
    knobs_raw = record.get("focus_throttle_knobs")
    if not isinstance(knobs_raw, dict):
        msg = "focus_throttle_knobs が無い"
        raise ValueError(msg)
    return focus_throttle_knobs_from_dict(cast(dict[str, object], knobs_raw))


def joint_v8b_warm_start_trial_params(
    *,
    v8a_json: Path = DEFAULT_V8A_JSON,
    v8a_trial: int | None = None,
    standard_optuna_json: Path = DEFAULT_L4_STANDARD_OPTUNA_JSON,
    standard_trial: int = DEFAULT_L4_STANDARD_TRIAL_NUMBER,
) -> dict[str, Any]:
    """8a best ゲート束 + 標準 #56 volume + 8a 固定 focus params を enqueue 用に合成する."""
    v8a_record = load_joint_v8a_best_trial_record(v8a_json, trial_number=v8a_trial)
    v8a_params = v8a_record.get("params")
    if not isinstance(v8a_params, dict):
        msg = "8a trial params が無い"
        raise ValueError(msg)
    std_knobs, _ = load_l4_standard_trial_volume_knobs(
        standard_optuna_json,
        trial_number=standard_trial,
    )
    gate_only = {k: v for k, v in v8a_params.items() if not str(k).startswith("vol_")}
    return {
        **volume_v2_knobs_to_trial_params(std_knobs),
        **gate_only,
    }


def run_l4_joint_milp_gate_v8b_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    l4_cache_root: Path = DEFAULT_L4_CACHE_ROOT,
    v8a_json: Path = DEFAULT_V8A_JSON,
    v8a_trial: int | None = None,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
    standard_optuna_json: Path = DEFAULT_L4_STANDARD_OPTUNA_JSON,
    standard_warm_trial: int = DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    enqueue_v8b_warm_start: bool = True,
    regenerate_cache: bool = False,
) -> dict[str, Any]:
    """PG-L4-8b: 標準 MILP + joint ゲート束の Tier S 共同 Optuna を実行する."""
    import optuna

    cache_paths = resolve_l4_milp_cache_paths(l4_cache_root)
    if regenerate_cache or not all(path.is_file() for path in cache_paths.values()):
        build_l4_milp_purchased_cache(output_root=l4_cache_root)

    resolved_work = work_root or (output_root / "_work_joint_v8b")
    resolved_work.mkdir(parents=True, exist_ok=True)
    output_root.mkdir(parents=True, exist_ok=True)

    _fixed_standard, fixed_defensive, fixed_cache_meta = load_fixed_l4_standard_defensive_purchased(l4_cache_root)
    fixed_focus_knobs = load_joint_v8a_fixed_focus_knobs(v8a_json, trial_number=v8a_trial)
    v8a_record = load_joint_v8a_best_trial_record(v8a_json, trial_number=v8a_trial)
    v8a_trial_number = int(v8a_record.get("number", v8a_record.get("trial", 0)))

    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec: FocusConcentrationSpec | None = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )
    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=resolved_work,
    )

    scoring_baseline = compute_no_gate_baseline_from_cache(load_l4_milp_purchased_cache(l4_cache_root))

    trial_summaries: list[dict[str, Any]] = []
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    def objective(trial: optuna.Trial) -> float:
        volume_knobs = volume_v2_knobs_from_trial(trial)
        gate_configs: dict[PresetKey, PresetGateConfig] = {
            key: suggest_preset_gate_config(trial, key) for key in PRESET_KEYS
        }
        standard_purchased = collect_standard_volume_v2_purchased(
            volume_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=params_toml,
            max_races_per_window=0,
        )
        focus_purchased = collect_focus_purchased_with_throttle_knobs(
            fixed_focus_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_grouped=oof_grouped,
            focus_spec=focus_spec,
            params_toml=params_toml,
            max_races_per_window=0,
        )
        purchased_by_key: dict[PresetKey, pd.DataFrame] = {
            "standard": standard_purchased,
            "focus": focus_purchased,
            "defensive": fixed_defensive,
        }
        metrics, pairwise, _legacy_score, legacy_tier = evaluate_trial_gate_bundle(
            purchased_by_key,
            gate_configs,
            objective_mode="v3_g_band",
            scoring_baseline=scoring_baseline,
        )
        detail = score_l4_postpurchase_gate_v7_bundle(
            metrics,
            pairwise,
            scoring_mode=scoring_mode,
        )
        score = float(detail["score"])
        trial.set_user_attr("tier", detail["adoption_tier"])
        trial.set_user_attr("legacy_tier", legacy_tier)
        trial.set_user_attr("tier_s_pass", detail["tier_s_pass"])
        trial.set_user_attr("g_roi", detail["g_roi"])
        trial.set_user_attr("g_year", detail["g_year"])
        trial.set_user_attr("g_pr", detail["g_pr"])
        trial.set_user_attr("g_corr", detail["g_corr"])
        trial.set_user_attr("volume_v2_knobs", volume_v2_knobs_to_dict(volume_knobs))
        trial.set_user_attr("gate_configs", {k: v.to_dict() for k, v in gate_configs.items()})
        trial.set_user_attr("per_preset_metrics", _metrics_to_dict(metrics))
        trial.set_user_attr("pairwise", pairwise)
        trial.set_user_attr("score_detail", cast(dict[str, Any], dict(detail)))
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "tier": detail["adoption_tier"],
                "legacy_tier": legacy_tier,
                "tier_s_pass": detail["tier_s_pass"],
                "g_roi": detail["g_roi"],
                "g_year": detail["g_year"],
                "g_pr": detail["g_pr"],
                "g_corr": detail["g_corr"],
                "params": dict(trial.params),
                "volume_v2_knobs": volume_v2_knobs_to_dict(volume_knobs),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=OPTUNA_STUDY_NAME, sampler=sampler)

    if enqueue_v8b_warm_start:
        try:
            study.enqueue_trial(
                joint_v8b_warm_start_trial_params(
                    v8a_json=v8a_json,
                    v8a_trial=v8a_trial,
                    standard_optuna_json=standard_optuna_json,
                    standard_trial=standard_warm_trial,
                )
            )
            logger.info(
                "joint_v8b_warm_start_enqueued",
                v8a_trial=v8a_trial_number,
                standard_trial=standard_warm_trial,
            )
        except (FileNotFoundError, ValueError) as exc:
            logger.warning("joint_v8b_warm_start_skipped", error=str(exc))

    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_gate_configs = gate_configs_from_bundle_trial_params(dict(best_trial.params))
    best_volume_knobs = volume_v2_knobs_from_trial(best_trial)
    best_standard_purchased = collect_standard_volume_v2_purchased(
        best_volume_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=0,
    )
    best_focus_purchased = collect_focus_purchased_with_throttle_knobs(
        fixed_focus_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=0,
    )
    best_purchased: dict[PresetKey, pd.DataFrame] = {
        "standard": best_standard_purchased,
        "focus": best_focus_purchased,
        "defensive": fixed_defensive,
    }
    best_metrics, best_pairwise, _legacy_score, best_legacy_tier = evaluate_trial_gate_bundle(
        best_purchased,
        best_gate_configs,
        objective_mode="v3_g_band",
        scoring_baseline=scoring_baseline,
    )
    best_detail = score_l4_postpurchase_gate_v7_bundle(
        best_metrics,
        best_pairwise,
        scoring_mode=scoring_mode,
    )

    tier_s_pass_count = sum(1 for row in trial_summaries if row.get("tier_s_pass") is True)
    tier_groups: dict[str, list[dict[str, Any]]] = {t: [] for t in ("S", "A", "B", "C", "—")}
    for row in trial_summaries:
        tier_key = str(row.get("tier", "—"))
        if tier_key in tier_groups:
            tier_groups[tier_key].append(row)
    for tier_key in tier_groups:
        tier_groups[tier_key] = sorted(tier_groups[tier_key], key=lambda r: float(r.get("score", 0.0)), reverse=True)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "l4_joint_milp_gate_v8b_optuna",
        "lane_id": L4_JOINT_MILP_GATE_V8B_LANE_ID,
        "scoring_mode": scoring_mode,
        "fixed_cache_meta": fixed_cache_meta,
        "fixed_focus_from_v8a": {
            "json": str(v8a_json),
            "trial": v8a_trial_number,
            "focus_throttle_knobs": focus_throttle_knobs_to_dict(fixed_focus_knobs),
        },
        "search_space": describe_l4_joint_milp_gate_v8b_search_space(),
        "cache_paths": {k: str(cache_paths[k]) for k in cache_paths},
        "warm_start": {
            "v8a_json": str(v8a_json),
            "v8a_trial": v8a_trial_number,
            "standard_optuna_json": str(standard_optuna_json),
            "standard_trial": standard_warm_trial,
        },
        "scoring_baseline": scoring_baseline,
        "n_trials": n_trials,
        "seed": seed,
        "study_name": OPTUNA_STUDY_NAME,
        "tier_s_pass_count": tier_s_pass_count,
        "hard_pass_count": tier_s_pass_count if scoring_mode == "hard" else None,
        "best_trial": {
            "number": best_trial.number,
            "score": best_detail["score"],
            "tier": best_detail["adoption_tier"],
            "legacy_tier": best_legacy_tier,
            "tier_s_pass": best_detail["tier_s_pass"],
            "g_roi": best_detail["g_roi"],
            "g_year": best_detail["g_year"],
            "g_pr": best_detail["g_pr"],
            "g_corr": best_detail["g_corr"],
            "params": dict(best_trial.params),
            "volume_v2_knobs": volume_v2_knobs_to_dict(best_volume_knobs),
            "gate_configs": {k: v.to_dict() for k, v in best_gate_configs.items()},
            "per_preset_metrics": _metrics_to_dict(best_metrics),
            "pairwise": best_pairwise,
            "score_detail": dict(best_detail),
        },
        "plateau": plateau,
        "per_preset_metrics": _metrics_to_dict(best_metrics),
        "tier_summary": {tier: {"count": len(rows), "top_trials": rows[:10]} for tier, rows in tier_groups.items()},
        "trial_summaries": trial_summaries,
        "reproduction": format_joint_milp_gate_v8b_command(),
        "note": "Phase 4 PG-L4-8b · 標準 MILP エスカレーション · 本番 TOML 自動反映禁止",
    }

    json_path = output_root / DEFAULT_OUTPUT_JSON
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["json_path"] = str(json_path)

    logger.info(
        "joint_milp_gate_v8b_optuna_complete",
        json_path=str(json_path),
        best_score=best_detail["score"],
        best_tier=best_detail["adoption_tier"],
        tier_s_pass_count=tier_s_pass_count,
    )
    return artifact
