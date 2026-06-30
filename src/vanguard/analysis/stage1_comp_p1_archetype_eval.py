"""COMP-P1: アーキタイプ単位の Shadow BT 評価 (候補生成窓)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    EVAL_WINDOW_KEY,
    PerformanceAuditConfig,
    _ensure_fresh_settlement_supplements,
    load_performance_audit_oof,
)
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest_milp import portfolio_params_for_preset_milp
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_defensive_zerobase_design import CANDIDATE_GEN_END, CANDIDATE_GEN_START
from vanguard.analysis.phase_t_u4_focus_design_v31 import FOCUS_V0_SPECS, RACE_BUDGET_JPY, _gamble_spec
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.stage1_comp_p1_archetype_manifest import (
    DEFAULT_BASE_REMEDIATION,
    DEFAULT_L4_HYBRID_JSON,
    DEFAULT_STEADY_REMEDIATION,
    archetype_definition,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    PRESET_UI_LABELS,
    apply_standard_participation_to_params,
    collect_defensive_purchased_with_participation,
    collect_standard_purchased_with_participation,
    defensive_spec_with_participation,
    standard_spec_with_participation,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DeployDefensiveParticipation,
    DeployFocusRemediation,
    DeployRemediationConfig,
    DeployStandardParticipation,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_preset_trial_observation import _load_json_metrics
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig, build_extended_preset_metrics
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRESET_VERSION_BY_KEY,
    AuditLineupSlot,
    collect_u4_production_audit_run,
)
from vanguard.services.tactic_profile import StandardPsychProfile

logger = structlog.get_logger()


def filter_oof_to_date_window(oof_df: pd.DataFrame, *, start: str, end: str) -> pd.DataFrame:
    """race_date で OOF を期間フィルタする."""
    if oof_df.empty or "race_date" not in oof_df.columns:
        return oof_df
    dates = pd.to_datetime(oof_df["race_date"], errors="coerce")
    mask = (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
    return oof_df.loc[mask].copy()


def prepare_comp_p1_eval_paths(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    work_root: Path,
    window_start: str = CANDIDATE_GEN_START,
    window_end: str = CANDIDATE_GEN_END,
) -> tuple[dict[str, Path], dict[str, Path], int]:
    """候補生成窓の eval_paths と settlement supplements を用意する."""
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=window_start,
        performance_test_end=window_end,
    )
    oof_df, _coverage = load_performance_audit_oof(cfg)
    sliced = filter_oof_to_date_window(oof_df, start=window_start, end=window_end)
    eval_paths = write_eval_set_oof_window(sliced, output_root=work_root, eval_key=EVAL_WINDOW_KEY)
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=eval_paths,
        settlement_dir=work_root / "settlement",
    )
    oof_total = int(sliced["race_id"].nunique()) if not sliced.empty and "race_id" in sliced.columns else 0
    return eval_paths, supplements, oof_total


def _utility_row(
    *,
    purchase_rate: float,
    roi_pct: float,
    total_profit_jpy: int,
    n_bets: int,
    extra: dict[str, object] | None = None,
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "purchase_rate": purchase_rate,
        "roi_pct": roi_pct,
        "total_profit_jpy": total_profit_jpy,
        "n_bets": n_bets,
        "utility_pr_x_excess_roi": purchase_rate * (roi_pct - 100.0),
    }
    if extra:
        row.update(extra)
    return row


def _metrics_from_purchased(
    *,
    purchased: pd.DataFrame,
    spec: Any,
    base_params: PortfolioParams,
    oof_total: int,
    cfg: LongtermRunConfig,
    key: str,
    label: str,
) -> dict[str, Any]:
    params = spec.resolve_params(base_params)
    race_budget = max(int(params.single_race_max_bet_per_race), 100)
    metrics = build_extended_preset_metrics(
        spec=spec,
        tickets=purchased,
        race_budget_jpy=race_budget,
        target_tickets_min=cfg.target_tickets_min,
        target_tickets_max=cfg.target_tickets_max,
        oof_race_count_total=oof_total,
        oof_race_counts={EVAL_WINDOW_KEY: oof_total},
        selector_mode=str(params.single_race_selector_mode),
    )
    roi_pct = as_float(metrics.get("roi")) * 100.0
    return _utility_row(
        purchase_rate=as_float(metrics.get("purchase_rate")),
        roi_pct=roi_pct,
        total_profit_jpy=as_int(metrics.get("total_profit")),
        n_bets=as_int(metrics.get("n_bets")),
        extra={"key": key, "label": label},
    )


def _evaluate_gamble(
    *,
    pg8: DeployStandardParticipation,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_total: int,
    cfg: LongtermRunConfig,
) -> dict[str, Any]:
    base_params = load_params_from_toml(cfg.params_toml)

    def _resolve(params: PortfolioParams) -> PortfolioParams:
        resolved = portfolio_params_for_preset_milp(params, "gamble", force_milp=True)
        resolved = apply_standard_participation_to_params(resolved, pg8)
        return resolved.model_copy(update={"single_race_max_tickets_total": pg8.max_tickets_total})

    spec = replace(
        _gamble_spec(),
        resolve_params=_resolve,
        force_milp=True,
    )
    purchased, _skipped, _counters = collect_preset_audit_frames(
        spec=spec,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy or RACE_BUDGET_JPY,
    )
    return _metrics_from_purchased(
        purchased=purchased,
        spec=spec,
        base_params=base_params,
        oof_total=oof_total,
        cfg=cfg,
        key="AT-01",
        label="U0 勝負",
    )


def _evaluate_steady(
    *,
    pg8: DeployStandardParticipation,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_total: int,
    cfg: LongtermRunConfig,
    psych_profile: StandardPsychProfile = "v1",
) -> dict[str, Any]:
    purchased = collect_standard_purchased_with_participation(
        pg8,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=cfg.params_toml,
        normalize_budget_jpy=cfg.normalize_budget_jpy or RACE_BUDGET_JPY,
        max_races_per_window=cfg.max_races_per_window,
        standard_psych_profile=psych_profile,
        force_milp=pg8.gate_min_ticket_count >= 1,
    )
    base_params = load_params_from_toml(cfg.params_toml)
    spec = standard_spec_with_participation(
        pg8,
        standard_psych_profile=psych_profile,
        force_milp=False,
    )
    return _metrics_from_purchased(
        purchased=purchased,
        spec=spec,
        base_params=base_params,
        oof_total=oof_total,
        cfg=cfg,
        key="AT-02",
        label="堅実",
    )


def _evaluate_defensive(
    *,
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
    return _metrics_from_purchased(
        purchased=purchased,
        spec=spec,
        base_params=base_params,
        oof_total=oof_total,
        cfg=cfg,
        key="AT-03",
        label="別券種",
    )


def _evaluate_focus(
    *,
    pg8: DeployStandardParticipation,
    gamble_min_eri_extra: float,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_total: int,
    cfg: LongtermRunConfig,
    base_remediation: DeployRemediationConfig,
) -> dict[str, Any]:
    focus_block = base_remediation.focus
    focus_spec = focus_block.focus_spec if focus_block is not None else FOCUS_V0_SPECS[0]
    if focus_block is None:
        focus_block = DeployFocusRemediation(focus_spec=focus_spec)
    remediation = DeployRemediationConfig(
        focus=replace(focus_block, gamble_min_eri_extra=gamble_min_eri_extra, focus_spec=focus_spec),
        standard=base_remediation.standard,
        defensive=base_remediation.defensive,
        calibrated_oof_path=base_remediation.calibrated_oof_path,
        generated_at=base_remediation.generated_at,
        notes=base_remediation.notes,
    )
    slot = AuditLineupSlot(
        key="focus",
        label="利益最大",
        preset_version=U4_PRESET_VERSION_BY_KEY["focus"],
        pro_race_tactic="focus",
        selector_id="milp_portfolio_selector",
    )
    run = collect_u4_production_audit_run(
        window_to_path=eval_paths,
        params_toml=cfg.params_toml,
        settlement_supplements=supplements,
        config=cfg,
        slots=[slot],
        remediation=remediation,
    )
    m = run.presets_out[0]
    roi_pct = as_float(m.get("roi")) * 100.0
    return _utility_row(
        purchase_rate=as_float(m.get("purchase_rate")),
        roi_pct=roi_pct,
        total_profit_jpy=as_int(m.get("total_profit")),
        n_bets=as_int(m.get("n_bets")),
        extra={
            "key": "AT-05",
            "label": "利益最大",
            "gamble_min_eri_extra": gamble_min_eri_extra,
            "min_eri_delta": pg8.min_eri_delta,
            "ev_threshold_relief": pg8.ev_threshold_relief,
            "max_tickets_total": pg8.max_tickets_total,
            "gate_min_ticket_count": pg8.gate_min_ticket_count,
        },
    )


def evaluate_l4_hybrid_baseline(*, hybrid_json: Path = DEFAULT_L4_HYBRID_JSON) -> dict[str, Any]:
    """AT-04: キャッシュ hybrid JSON から baseline メトリクスのみ返す."""
    metrics = _load_json_metrics(hybrid_json, preset_key="standard")
    return _utility_row(
        purchase_rate=float(metrics["purchase_rate"]),
        roi_pct=float(metrics["roi_pct"]),
        total_profit_jpy=int(metrics["total_profit_jpy"]),
        n_bets=int(metrics["n_bets"]),
        extra={
            "key": "AT-04",
            "label": PRESET_UI_LABELS["l4_participation"],
            "hybrid_json": str(hybrid_json),
            "optuna_skipped": True,
        },
    )


def evaluate_comp_p1_archetype_trial(
    *,
    archetype_id: str,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_total: int,
    cfg: LongtermRunConfig | None = None,
    base_remediation_path: Path = DEFAULT_BASE_REMEDIATION,
    steady_remediation_path: Path = DEFAULT_STEADY_REMEDIATION,
    hybrid_json: Path = DEFAULT_L4_HYBRID_JSON,
    pg8: DeployStandardParticipation | None = None,
    defensive: DeployDefensiveParticipation | None = None,
    gamble_min_eri_extra: float = 0.0,
    psych_profile: StandardPsychProfile = "v1",
) -> dict[str, Any]:
    """1 trial 分のアーキタイプ評価を返す."""
    definition = archetype_definition(archetype_id)
    run_cfg = cfg or LongtermRunConfig()
    base_remediation = load_deploy_remediation_config(base_remediation_path)
    std = pg8 or DeployStandardParticipation()
    def_knobs = defensive or DeployDefensiveParticipation()

    if definition.eval_mode == "gamble_experiment":
        row = _evaluate_gamble(
            pg8=std,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_total=oof_total,
            cfg=run_cfg,
        )
    elif definition.eval_mode == "standard_participation_steady":
        _ = steady_remediation_path  # 正本パス · 将来 steady 専用 remediation 差替用
        row = _evaluate_steady(
            pg8=std,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_total=oof_total,
            cfg=run_cfg,
            psych_profile=psych_profile,
        )
    elif definition.eval_mode == "defensive_participation":
        row = _evaluate_defensive(
            defensive=def_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_total=oof_total,
            cfg=run_cfg,
        )
    elif definition.eval_mode == "l4_hybrid_baseline":
        return evaluate_l4_hybrid_baseline(hybrid_json=hybrid_json)
    elif definition.eval_mode == "focus_remediation":
        row = _evaluate_focus(
            pg8=std,
            gamble_min_eri_extra=gamble_min_eri_extra,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_total=oof_total,
            cfg=run_cfg,
            base_remediation=base_remediation,
        )
    elif definition.eval_mode == "reference_only":
        msg = f"参照専用アーキタイプは trial 評価不可: {archetype_id}"
        raise ValueError(msg)
    else:
        msg = f"未対応 eval_mode: {definition.eval_mode}"
        raise ValueError(msg)

    row["archetype_id"] = definition.archetype_id
    row["eval_mode"] = definition.eval_mode
    if definition.eval_mode in {"gamble_experiment", "standard_participation_steady", "focus_remediation"}:
        row["min_eri_delta"] = std.min_eri_delta
        row["ev_threshold_relief"] = std.ev_threshold_relief
        row["max_tickets_total"] = std.max_tickets_total
        row["gate_min_ticket_count"] = std.gate_min_ticket_count
    if definition.eval_mode == "defensive_participation":
        row["min_expected_return_index"] = def_knobs.min_expected_return_index
        row["max_tickets_total"] = def_knobs.max_tickets_total
        row["min_odds_wide"] = def_knobs.min_odds_wide
    return row


def trial_knobs_from_summary(
    row: Mapping[str, object],
    *,
    eval_mode: str,
) -> tuple[DeployStandardParticipation, DeployDefensiveParticipation, float]:
    """Optuna trial summary から PG-8 ノブを復元する."""
    if eval_mode == "defensive_participation":
        defensive = DeployDefensiveParticipation(
            min_expected_return_index=as_float(row["min_expected_return_index"]) or 0.0,
            max_tickets_total=as_int(row["max_tickets_total"]) or 0,
            min_odds_wide=as_float(row["min_odds_wide"]) or 0.0,
        )
        return DeployStandardParticipation(), defensive, 0.0
    std = DeployStandardParticipation(
        min_eri_delta=as_float(row["min_eri_delta"]) or 0.0,
        ev_threshold_relief=as_float(row["ev_threshold_relief"]) or 0.0,
        max_tickets_total=as_int(row["max_tickets_total"]) or 0,
        gate_min_ticket_count=as_int(row["gate_min_ticket_count"]) or 1,
    )
    gamble_min_eri_extra = as_float(row.get("gamble_min_eri_extra")) or 0.0
    return std, DeployDefensiveParticipation(), gamble_min_eri_extra


def collect_comp_p1_archetype_purchased(
    *,
    archetype_id: str,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    cfg: LongtermRunConfig | None = None,
    base_remediation_path: Path = DEFAULT_BASE_REMEDIATION,
    steady_remediation_path: Path = DEFAULT_STEADY_REMEDIATION,
    pg8: DeployStandardParticipation | None = None,
    defensive: DeployDefensiveParticipation | None = None,
    gamble_min_eri_extra: float = 0.0,
    psych_profile: StandardPsychProfile = "v1",
) -> pd.DataFrame:
    """1 trial 分の購入 ticket DataFrame を返す."""
    definition = archetype_definition(archetype_id)
    run_cfg = cfg or LongtermRunConfig()
    base_remediation = load_deploy_remediation_config(base_remediation_path)
    std = pg8 or DeployStandardParticipation()
    def_knobs = defensive or DeployDefensiveParticipation()

    if definition.eval_mode == "gamble_experiment":
        base_params = load_params_from_toml(run_cfg.params_toml)

        def _resolve(params: PortfolioParams) -> PortfolioParams:
            resolved = portfolio_params_for_preset_milp(params, "gamble", force_milp=True)
            resolved = apply_standard_participation_to_params(resolved, std)
            return resolved.model_copy(update={"single_race_max_tickets_total": std.max_tickets_total})

        spec = replace(_gamble_spec(), resolve_params=_resolve, force_milp=True)
        purchased, _, _ = collect_preset_audit_frames(
            spec=spec,
            window_to_path=eval_paths,
            base_params=base_params,
            settlement_supplements=supplements,
            max_races_per_window=run_cfg.max_races_per_window,
            normalize_budget_jpy=run_cfg.normalize_budget_jpy or RACE_BUDGET_JPY,
        )
        return purchased
    if definition.eval_mode == "standard_participation_steady":
        _ = steady_remediation_path
        return collect_standard_purchased_with_participation(
            std,
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=run_cfg.params_toml,
            normalize_budget_jpy=run_cfg.normalize_budget_jpy or RACE_BUDGET_JPY,
            max_races_per_window=run_cfg.max_races_per_window,
            standard_psych_profile=psych_profile,
            force_milp=std.gate_min_ticket_count >= 1,
        )
    if definition.eval_mode == "defensive_participation":
        return collect_defensive_purchased_with_participation(
            def_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=run_cfg.params_toml,
            normalize_budget_jpy=run_cfg.normalize_budget_jpy or RACE_BUDGET_JPY,
            max_races_per_window=run_cfg.max_races_per_window,
        )
    if definition.eval_mode == "focus_remediation":
        focus_block = base_remediation.focus
        focus_spec = focus_block.focus_spec if focus_block is not None else FOCUS_V0_SPECS[0]
        if focus_block is None:
            focus_block = DeployFocusRemediation(focus_spec=focus_spec)
        remediation = DeployRemediationConfig(
            focus=replace(focus_block, gamble_min_eri_extra=gamble_min_eri_extra, focus_spec=focus_spec),
            standard=base_remediation.standard,
            defensive=base_remediation.defensive,
            calibrated_oof_path=base_remediation.calibrated_oof_path,
            generated_at=base_remediation.generated_at,
            notes=base_remediation.notes,
        )
        slot = AuditLineupSlot(
            key="focus",
            label="利益最大",
            preset_version=U4_PRESET_VERSION_BY_KEY["focus"],
            pro_race_tactic="focus",
            selector_id="milp_portfolio_selector",
        )
        from vanguard.analysis.u4_production_lineup_audit import _collect_u4_slot_frames

        purchased, _, _, _ = _collect_u4_slot_frames(
            slot,
            window_to_path=eval_paths,
            base_params=load_params_from_toml(run_cfg.params_toml),
            settlement_supplements=supplements,
            cfg=run_cfg,
            remediation=remediation,
        )
        return purchased
    msg = f"購入 ticket 収集未対応: {archetype_id} ({definition.eval_mode})"
    raise ValueError(msg)
