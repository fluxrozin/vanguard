"""COMP-P2: DEF-03 ③ 固定 · layer-2 Shadow BT 評価 (候補生成窓)."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, cast

import pandas as pd

from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.phase_t_u4_defensive_zerobase_design import (
    DefensiveCandidateSpec,
    build_defensive_candidates,
)
from vanguard.analysis.phase_t_u4_focus_design_v31 import RACE_BUDGET_JPY
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.stage1_comp_p1_archetype_eval import (
    _metrics_from_purchased,
    prepare_comp_p1_eval_paths,
)
from vanguard.analysis.stage1_comp_p2_def03_layer3_manifest import (
    COMP_P2_LANE_ID,
    DEFAULT_BASE_REMEDIATION,
    def03_definition,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    DeployDefensiveDecoupleKnobs,
    MilpBase,
    WidePolicy,
    collect_defensive_decouple_purchased,
    defensive_decouple_spec,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    collect_defensive_purchased_with_participation,
    defensive_spec_with_participation,
)
from vanguard.analysis.stage1_deploy_remediation import DeployDefensiveParticipation
from vanguard.analysis.standard_v3_audit_collect import ExperimentPresetRunSpec, collect_preset_audit_frames
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig

DEFAULT_PARAMS_TOML = Path("config/params.toml")


def defensive_candidate_by_key(key: str) -> DefensiveCandidateSpec:
    """守備 zerobase 候補 key から DefensiveCandidateSpec を返す."""
    for candidate in build_defensive_candidates():
        if candidate.key == key:
            return candidate
    msg = f"未知の defensive_candidate_key: {key}"
    raise KeyError(msg)


def zerobase_spec_with_light_participation(
    candidate: DefensiveCandidateSpec,
    knobs: DeployDefensiveParticipation,
) -> ExperimentPresetRunSpec:
    """③ 固定 zerobase 候補に PG-8 light 参戦レバーを載せる."""

    def _resolve(base_params: PortfolioParams) -> PortfolioParams:
        params = candidate.resolve_params(base_params)
        updates: dict[str, object] = {
            "single_race_min_expected_return_index": knobs.min_expected_return_index,
            "single_race_max_tickets_total": knobs.max_tickets_total,
        }
        if knobs.min_odds_wide > 0.0:
            updates["min_odds_wide"] = knobs.min_odds_wide
            updates["wide_min_odds_exclude_enabled"] = True
        return params.model_copy(update=updates)

    greedy_keys = {"def_s3_ultra_sparse", "def_s5_greedy_tight"}
    return ExperimentPresetRunSpec(
        key=candidate.key,
        label=candidate.label,
        pro_race_tactic=candidate.pro_race_tactic,
        resolve_params=_resolve,
        enforce_tactic_gates=False,
        scale_stakes_to_budget=False,
        force_milp=candidate.key not in greedy_keys,
    )


def comp_p2_decouple_knobs_from_trial(
    trial: object,
    *,
    wide_policy: WidePolicy,
    milp_base: MilpBase,
) -> DeployDefensiveDecoupleKnobs:
    """③ seed で固定した wide_policy · milp_base 付き PG-7 trial ノブを構築する."""
    import optuna

    from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
        BetTypeProfile,
        DeployPortfolioLevers,
        DeployRaceGateParams,
        SelectorMode,
    )

    t = cast(optuna.Trial, trial)
    selector_raw = t.suggest_categorical("def_selector_mode", ["milp", "greedy"])
    profile_raw = t.suggest_categorical("def_bet_type_profile", ["default", "win_heavy", "exacta_only", "no_trio"])
    race_gates = DeployRaceGateParams(
        min_total_expected_profit_jpy=int(
            t.suggest_categorical("def_min_total_expected_profit_jpy", [0, 80, 120, 2500, 5000])
        ),
        gate_min_profit_p10_jpy=float(
            t.suggest_categorical("def_gate_min_profit_p10_jpy", [-1_000_000.0, -50_000.0, -10_000.0, 0.0])
        ),
        gate_max_concentration_share=float(
            t.suggest_categorical("def_gate_max_concentration_share", [0.45, 0.55, 0.65, 0.75, 0.85])
        ),
        gate_min_ticket_count=int(t.suggest_categorical("def_gate_min_ticket_count", [1, 2, 3])),
        min_distinct_horses=int(t.suggest_categorical("def_min_distinct_horses", [1, 2, 3])),
    )
    portfolio_levers = DeployPortfolioLevers(
        normalize_budget_jpy=int(t.suggest_categorical("def_normalize_budget_jpy", [1500, 2000, 2500, 3000])),
        single_race_max_tickets_total=int(t.suggest_categorical("def_max_tickets_total", [2, 3, 4, 5])),
        ev_threshold_bump=float(t.suggest_categorical("def_ev_threshold_bump", [0.0, 0.02, 0.04, 0.06, 0.08])),
        bet_type_profile=cast(
            BetTypeProfile,
            profile_raw if profile_raw in {"default", "win_heavy", "exacta_only", "no_trio"} else "default",
        ),
    )
    return DeployDefensiveDecoupleKnobs(
        milp_base=milp_base,
        wide_policy=wide_policy,
        min_expected_return_index=float(
            t.suggest_categorical("def_min_expected_return_index", [1.04, 1.06, 1.08, 1.10, 1.12])
        ),
        max_tickets_total=portfolio_levers.single_race_max_tickets_total,
        min_odds_wide=float(t.suggest_categorical("def_min_odds_wide", [3.0, 3.5, 4.0, 4.5, 5.0])),
        gamble_min_eri_extra=float(t.suggest_float("def_gamble_min_eri_extra", 0.02, 0.18)),
        race_gates=race_gates,
        portfolio_levers=portfolio_levers,
        selector_mode=cast(SelectorMode, selector_raw),
        or_hit_weight=float(t.suggest_categorical("def_or_hit_weight", [0.0, 0.15, 0.25, 0.35])),
    )


def _evaluate_pg8_participation(
    *,
    variant_id: str,
    defensive: DeployDefensiveParticipation,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_total: int,
    cfg: LongtermRunConfig,
) -> dict[str, Any]:
    purchased = collect_defensive_purchased_with_participation(
        defensive,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=cfg.params_toml,
        normalize_budget_jpy=cfg.normalize_budget_jpy or RACE_BUDGET_JPY,
        max_races_per_window=cfg.max_races_per_window,
    )
    base_params = load_params_from_toml(cfg.params_toml)
    spec = defensive_spec_with_participation(defensive)
    row = _metrics_from_purchased(
        purchased=purchased,
        spec=spec,
        base_params=base_params,
        oof_total=oof_total,
        cfg=cfg,
        key=variant_id,
        label="別券種",
    )
    row["min_expected_return_index"] = defensive.min_expected_return_index
    row["max_tickets_total"] = defensive.max_tickets_total
    row["min_odds_wide"] = defensive.min_odds_wide
    return row


def _evaluate_decouple_pg7(
    *,
    variant_id: str,
    knobs: DeployDefensiveDecoupleKnobs,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_total: int,
    cfg: LongtermRunConfig,
) -> dict[str, Any]:
    purchased = collect_defensive_decouple_purchased(
        knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=cfg.params_toml,
        max_races_per_window=cfg.max_races_per_window,
    )
    base_params = load_params_from_toml(cfg.params_toml)
    spec = defensive_decouple_spec(knobs)
    row = _metrics_from_purchased(
        purchased=purchased,
        spec=spec,
        base_params=base_params,
        oof_total=oof_total,
        cfg=cfg,
        key=variant_id,
        label="別券種",
    )
    row["milp_base"] = knobs.milp_base
    row["wide_policy"] = knobs.wide_policy
    row["min_expected_return_index"] = knobs.min_expected_return_index
    row["max_tickets_total"] = knobs.max_tickets_total
    row["min_odds_wide"] = knobs.min_odds_wide
    return row


def _evaluate_zerobase_static(
    *,
    variant_id: str,
    candidate_key: str,
    defensive: DeployDefensiveParticipation,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_total: int,
    cfg: LongtermRunConfig,
) -> dict[str, Any]:
    candidate = defensive_candidate_by_key(candidate_key)
    base_params = load_params_from_toml(cfg.params_toml)
    spec = zerobase_spec_with_light_participation(candidate, defensive)
    purchased, _, _ = collect_preset_audit_frames(
        spec=spec,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy or RACE_BUDGET_JPY,
    )
    row = _metrics_from_purchased(
        purchased=purchased,
        spec=spec,
        base_params=base_params,
        oof_total=oof_total,
        cfg=cfg,
        key=variant_id,
        label=candidate.label,
    )
    row["defensive_candidate_key"] = candidate_key
    row["min_expected_return_index"] = defensive.min_expected_return_index
    row["max_tickets_total"] = defensive.max_tickets_total
    row["min_odds_wide"] = defensive.min_odds_wide
    return row


def evaluate_comp_p2_def03_trial(
    *,
    variant_id: str,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_total: int,
    cfg: LongtermRunConfig | None = None,
    defensive: DeployDefensiveParticipation | None = None,
    decouple: DeployDefensiveDecoupleKnobs | None = None,
) -> dict[str, Any]:
    """1 trial 分の DEF-03 評価を返す (objective D: purchase_rate * (roi_pct - 100))."""
    definition = def03_definition(variant_id)
    run_cfg = cfg or LongtermRunConfig()

    if definition.eval_mode == "defensive_participation_pg8":
        if defensive is None:
            msg = f"PG-8 参戦ノブが必要: {variant_id}"
            raise ValueError(msg)
        row = _evaluate_pg8_participation(
            variant_id=variant_id,
            defensive=defensive,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_total=oof_total,
            cfg=run_cfg,
        )
    elif definition.eval_mode == "defensive_decouple_pg7":
        if decouple is None:
            msg = f"PG-7 decouple ノブが必要: {variant_id}"
            raise ValueError(msg)
        row = _evaluate_decouple_pg7(
            variant_id=variant_id,
            knobs=decouple,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_total=oof_total,
            cfg=run_cfg,
        )
    elif definition.eval_mode == "defensive_zerobase_static":
        if defensive is None:
            msg = f"PG-8 light ノブが必要: {variant_id}"
            raise ValueError(msg)
        candidate_key = str(definition.seed.get("defensive_candidate_key", ""))
        if not candidate_key:
            msg = f"defensive_candidate_key 未設定: {variant_id}"
            raise ValueError(msg)
        row = _evaluate_zerobase_static(
            variant_id=variant_id,
            candidate_key=candidate_key,
            defensive=defensive,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_total=oof_total,
            cfg=run_cfg,
        )
    else:
        msg = f"未対応 eval_mode: {definition.eval_mode}"
        raise ValueError(msg)

    row["variant_id"] = definition.variant_id
    row["eval_mode"] = definition.eval_mode
    row["lane_id"] = COMP_P2_LANE_ID
    return row


def trial_knobs_from_summary(
    row: Mapping[str, object],
    *,
    eval_mode: str,
) -> tuple[DeployDefensiveParticipation | None, DeployDefensiveDecoupleKnobs | None]:
    """Optuna trial summary からノブを復元する."""
    if eval_mode == "defensive_decouple_pg7":
        from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import defensive_decouple_knobs_from_dict

        for key in ("decouple_params", "params"):
            params_raw = row.get(key)
            if isinstance(params_raw, dict) and "milp_base" in params_raw:
                return None, defensive_decouple_knobs_from_dict(cast(Mapping[str, object], params_raw))
        return None, None
    defensive = DeployDefensiveParticipation(
        min_expected_return_index=as_float(row.get("min_expected_return_index")) or 0.0,
        max_tickets_total=as_int(row.get("max_tickets_total")) or 0,
        min_odds_wide=as_float(row.get("min_odds_wide")) or 0.0,
    )
    return defensive, None


def collect_comp_p2_def03_purchased(
    *,
    variant_id: str,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    cfg: LongtermRunConfig | None = None,
    defensive: DeployDefensiveParticipation | None = None,
    decouple: DeployDefensiveDecoupleKnobs | None = None,
) -> pd.DataFrame:
    """1 trial 分の購入 ticket DataFrame を返す."""
    definition = def03_definition(variant_id)
    run_cfg = cfg or LongtermRunConfig()

    if definition.eval_mode == "defensive_participation_pg8":
        if defensive is None:
            msg = f"PG-8 参戦ノブが必要: {variant_id}"
            raise ValueError(msg)
        return collect_defensive_purchased_with_participation(
            defensive,
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=run_cfg.params_toml,
            normalize_budget_jpy=run_cfg.normalize_budget_jpy or RACE_BUDGET_JPY,
            max_races_per_window=run_cfg.max_races_per_window,
        )
    if definition.eval_mode == "defensive_decouple_pg7":
        if decouple is None:
            msg = f"PG-7 decouple ノブが必要: {variant_id}"
            raise ValueError(msg)
        return collect_defensive_decouple_purchased(
            decouple,
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=run_cfg.params_toml,
            max_races_per_window=run_cfg.max_races_per_window,
        )
    if definition.eval_mode == "defensive_zerobase_static":
        if defensive is None:
            msg = f"PG-8 light ノブが必要: {variant_id}"
            raise ValueError(msg)
        candidate_key = str(definition.seed.get("defensive_candidate_key", ""))
        if not candidate_key:
            msg = f"defensive_candidate_key 未設定: {variant_id}"
            raise ValueError(msg)
        candidate = defensive_candidate_by_key(candidate_key)
        base_params = load_params_from_toml(run_cfg.params_toml)
        spec = zerobase_spec_with_light_participation(candidate, defensive)
        purchased, _, _ = collect_preset_audit_frames(
            spec=spec,
            window_to_path=eval_paths,
            base_params=base_params,
            settlement_supplements=supplements,
            max_races_per_window=run_cfg.max_races_per_window,
            normalize_budget_jpy=run_cfg.normalize_budget_jpy or RACE_BUDGET_JPY,
        )
        return purchased
    msg = f"未対応 eval_mode: {definition.eval_mode}"
    raise ValueError(msg)


def prepare_comp_p2_eval_paths(
    *,
    oof_path: Path,
    work_root: Path,
) -> tuple[dict[str, Path], dict[str, Path], int]:
    """候補生成窓 eval_paths を COMP-P1 契約で用意する."""
    return prepare_comp_p1_eval_paths(oof_path=oof_path, work_root=work_root)


__all__ = [
    "DEFAULT_BASE_REMEDIATION",
    "collect_comp_p2_def03_purchased",
    "comp_p2_decouple_knobs_from_trial",
    "defensive_candidate_by_key",
    "evaluate_comp_p2_def03_trial",
    "prepare_comp_p2_eval_paths",
    "trial_knobs_from_summary",
    "zerobase_spec_with_light_participation",
]
