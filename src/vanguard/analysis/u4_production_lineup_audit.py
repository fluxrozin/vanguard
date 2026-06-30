"""U4 本番ラインアップ (標準+集中+守備) の長期性能監査収集."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import pandas as pd
import structlog

if TYPE_CHECKING:
    from vanguard.analysis.stage1_deploy_remediation import DeployRemediationConfig

from vanguard.analysis.object_coercion import as_dict, as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML, resolve_oof_window_paths
from vanguard.analysis.phase_t_u4_focus_design_v31 import RACE_BUDGET_JPY, _gamble_spec
from vanguard.analysis.phase_t_u4_preset_helpers import exclude_wide_tickets
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import (
    ExperimentPresetRunSpec,
    _apply_normalize_budget,
)
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames
from vanguard.analysis.standard_v3_longterm_comparison import (
    LongtermRunConfig,
    build_extended_preset_metrics,
    count_oof_races_in_path,
)
from vanguard.analysis.standard_v3_unified_comparison import UnifiedQuadCollection
from vanguard.services.tactic_profile import StandardPsychProfile

logger = structlog.get_logger()

LineupMode = Literal["legacy_five", "u4_production", "u4_plus_trial"]

U4_PROMOTION_REFERENCE = "phase_t_u4_lane_closure_20260611"
U4_PRESET_PACKAGE_VERSION = "pro_tactic_u4_v1"

U4_PRESET_VERSION_BY_KEY: dict[str, str] = {
    "standard": "steady_trial_v1",
    "focus": "gamble_v1",
    "defensive": "def_s2_wide_exclude_v1",
}


@dataclass(frozen=True)
class AuditLineupSlot:
    """性能監査の比較スロット定義."""

    key: str
    label: str
    preset_version: str
    pro_race_tactic: str
    selector_id: str


U4_PRODUCTION_LINEUP_SLOTS: tuple[AuditLineupSlot, ...] = (
    AuditLineupSlot(
        key="standard",
        label="標準",
        preset_version=U4_PRESET_VERSION_BY_KEY["standard"],
        pro_race_tactic="standard",
        selector_id="milp_portfolio_selector",
    ),
    AuditLineupSlot(
        key="focus",
        label="集中",
        preset_version=U4_PRESET_VERSION_BY_KEY["focus"],
        pro_race_tactic="focus",
        selector_id="milp_portfolio_selector",
    ),
    AuditLineupSlot(
        key="defensive",
        label="守備",
        preset_version=U4_PRESET_VERSION_BY_KEY["defensive"],
        pro_race_tactic="defensive",
        selector_id="milp_portfolio_selector",
    ),
)


def _defensive_audit_spec() -> ExperimentPresetRunSpec:
    from vanguard.analysis.phase_t_u4_defensive_zerobase_design import build_defensive_candidates

    defensive_spec = next(c for c in build_defensive_candidates() if c.key == "def_s2_wide_exclude")
    return ExperimentPresetRunSpec(
        key="defensive",
        label="守備",
        pro_race_tactic="standard",
        resolve_params=defensive_spec.resolve_params,
    )


def _collect_u4_slot_frames(
    slot: AuditLineupSlot,
    *,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    cfg: LongtermRunConfig,
    remediation: DeployRemediationConfig | None = None,
    standard_psych_profile: StandardPsychProfile = "v1",
    standard_force_milp: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int], ExperimentPresetRunSpec]:
    """U4 本番スロット 1 件分の購入・見送り DataFrame を返す."""
    from vanguard.analysis.phase_t_u4_stake_accounting_unification import STANDARD_SLOT
    from vanguard.analysis.standard_v3_unified_comparison import _collect_slot_frames

    normalize = cfg.normalize_budget_jpy if cfg.normalize_budget_jpy is not None else RACE_BUDGET_JPY
    if slot.key == "standard":
        if remediation is not None and remediation.standard is not None:
            from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
                collect_standard_purchased_with_participation,
                standard_spec_with_participation,
            )

            normalize = cfg.normalize_budget_jpy if cfg.normalize_budget_jpy is not None else RACE_BUDGET_JPY
            supplements = settlement_supplements or {}
            purchased = collect_standard_purchased_with_participation(
                remediation.standard,
                eval_paths=window_to_path,
                supplements=supplements,
                params_toml=cfg.params_toml,
                normalize_budget_jpy=normalize,
                max_races_per_window=cfg.max_races_per_window,
                standard_psych_profile=standard_psych_profile,
                force_milp=standard_force_milp,
            )
            skipped = pd.DataFrame()
            audit_counters: dict[str, int] = {}
            spec = standard_spec_with_participation(
                remediation.standard,
                standard_psych_profile=standard_psych_profile,
                force_milp=standard_force_milp,
            )
            return purchased, skipped, audit_counters, spec
        purchased, skipped, audit_counters, spec = _collect_slot_frames(
            STANDARD_SLOT,
            window_to_path=window_to_path,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            cfg=cfg,
        )
        purchased = exclude_wide_tickets(purchased)
        return purchased, skipped, audit_counters, spec
    if slot.key == "focus":
        from vanguard.analysis.stage1_deploy_remediation import (
            apply_focus_remediation_to_gamble_purchased,
            gamble_spec_with_focus_gates,
        )

        focus_remediation = remediation.focus if remediation is not None else None
        min_eri_extra = focus_remediation.gamble_min_eri_extra if focus_remediation is not None else 0.0
        race_gates = focus_remediation.race_gates if focus_remediation is not None else None
        portfolio_levers = focus_remediation.portfolio_levers if focus_remediation is not None else None
        ticket_gates = focus_remediation.ticket_gates if focus_remediation is not None else None
        if portfolio_levers is not None:
            normalize = portfolio_levers.normalize_budget_jpy
        if min_eri_extra or race_gates is not None or portfolio_levers is not None:
            spec = gamble_spec_with_focus_gates(
                min_eri_extra,
                race_gates=race_gates,
                portfolio_levers=portfolio_levers,
            )
        else:
            spec = _gamble_spec()
        excluded_odds = frozenset(ticket_gates.excluded_odds_bands) if ticket_gates is not None else None
        halt_months = frozenset(ticket_gates.halt_months) if ticket_gates is not None else None
        purchased, skipped, audit_counters = collect_preset_audit_frames(
            spec=spec,
            window_to_path=window_to_path,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            max_races_per_window=cfg.max_races_per_window,
            normalize_budget_jpy=normalize,
            excluded_odds_bands=excluded_odds,
            halt_months=halt_months,
        )
        if focus_remediation is not None:
            oof_frames = [pd.read_csv(path) for path in window_to_path.values()]
            oof_df = pd.concat(oof_frames, ignore_index=True) if oof_frames else pd.DataFrame()
            oof_grouped = {str(rid): grp for rid, grp in oof_df.groupby("race_id", observed=True)}
            purchased = apply_focus_remediation_to_gamble_purchased(
                purchased,
                focus_spec=focus_remediation.focus_spec,
                oof_grouped=oof_grouped,
            )
        return purchased, skipped, audit_counters, spec
    if slot.key == "defensive":
        normalize = cfg.normalize_budget_jpy if cfg.normalize_budget_jpy is not None else RACE_BUDGET_JPY
        if remediation is not None and remediation.defensive is not None:
            from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
                collect_defensive_purchased_with_participation,
                defensive_spec_with_participation,
            )

            supplements = settlement_supplements or {}
            spec = defensive_spec_with_participation(remediation.defensive)
            purchased = collect_defensive_purchased_with_participation(
                remediation.defensive,
                eval_paths=window_to_path,
                supplements=supplements,
                params_toml=cfg.params_toml,
                normalize_budget_jpy=normalize,
                max_races_per_window=cfg.max_races_per_window,
            )
            skipped = pd.DataFrame()
            audit_counters: dict[str, int] = {}
            return purchased, skipped, audit_counters, spec
        spec = _defensive_audit_spec()
        purchased, skipped, audit_counters = collect_preset_audit_frames(
            spec=spec,
            window_to_path=window_to_path,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            max_races_per_window=cfg.max_races_per_window,
            normalize_budget_jpy=normalize,
        )
        return purchased, skipped, audit_counters, spec
    msg = f"未知の U4 スロット: {slot.key}"
    raise ValueError(msg)


def collect_u4_production_audit_run(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    base_params: PortfolioParams | None = None,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    slots: Sequence[AuditLineupSlot] = U4_PRODUCTION_LINEUP_SLOTS,
    remediation: DeployRemediationConfig | None = None,
    standard_psych_profile: StandardPsychProfile = "v1",
    standard_force_milp: bool = False,
) -> UnifiedQuadCollection:
    """U4 本番 3 プリセットを 1 パスずつ収集する (指南書フルレビュー共用)."""
    from vanguard.analysis.guide_backtest_metrics import (
        build_equity_curve_jpy,
        compute_advanced_risk_metrics,
        compute_rolling_roi_metrics,
        summarize_skip_reason_roi,
    )
    from vanguard.analysis.standard_v3_backtest_review import (
        _payout_concentration,
        _preset_guide_analysis,
        _skip_metrics,
    )

    cfg = config or LongtermRunConfig()
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if base_params is None:
        if not params_toml.is_file():
            msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
            raise FileNotFoundError(msg)
        base_params = load_params_from_toml(params_toml)
    oof_counts = {k: count_oof_races_in_path(p) for k, p in resolved.items()}
    oof_total = sum(oof_counts.values())

    presets_out: list[dict[str, object]] = []
    by_window_out: dict[str, list[dict[str, object]]] = {k: [] for k in oof_counts}
    skip_metrics: dict[str, dict[str, object]] = {}
    payout_concentration: dict[str, dict[str, object]] = {}
    preset_guide_analysis: dict[str, dict[str, object]] = {}
    preset_extended: dict[str, dict[str, object]] = {}
    purchased_frames: dict[str, pd.DataFrame] = {}

    for slot in slots:
        logger.info("U4 本番 BT 開始", preset=slot.key)
        purchased, skipped, audit_counters, spec = _collect_u4_slot_frames(
            slot,
            window_to_path=resolved,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            cfg=cfg,
            remediation=remediation,
            standard_psych_profile=standard_psych_profile,
            standard_force_milp=standard_force_milp,
        )
        params = spec.resolve_params(base_params)
        if cfg.normalize_budget_jpy is not None:
            params = _apply_normalize_budget(params, cfg.normalize_budget_jpy)
        race_budget = max(int(params.single_race_max_bet_per_race), 100)
        n_bet = int(purchased["race_id"].nunique()) if not purchased.empty and "race_id" in purchased.columns else 0
        skip_block = _skip_metrics(
            n_bet_races=n_bet,
            oof_race_count=oof_total,
            skipped_df=skipped,
            audit_counters=audit_counters,
        )
        skip_block["by_skip_reason"] = summarize_skip_reason_roi(skipped)
        skip_metrics[slot.key] = skip_block
        payout_concentration[slot.key] = _payout_concentration(purchased)
        preset_guide_analysis[slot.key] = _preset_guide_analysis(purchased=purchased, skipped=skipped)

        metrics = build_extended_preset_metrics(
            spec=spec,
            tickets=purchased,
            race_budget_jpy=race_budget,
            target_tickets_min=cfg.target_tickets_min,
            target_tickets_max=cfg.target_tickets_max,
            oof_race_count_total=oof_total,
            oof_race_counts=oof_counts,
            selector_mode=str(params.single_race_selector_mode),
        )
        metrics["key"] = slot.key
        metrics["label"] = slot.label
        presets_out.append(metrics)
        preset_extended[slot.key] = {
            "risk_advanced": compute_advanced_risk_metrics(
                purchased,
                total_profit=as_int(metrics.get("total_profit")),
                max_drawdown_ratio=as_float(metrics.get("max_drawdown")),
            ),
            "rolling_roi": compute_rolling_roi_metrics(purchased),
            "equity_curve": build_equity_curve_jpy(purchased),
        }
        purchased_frames[slot.key] = purchased

        if isinstance(metrics.get("by_window"), dict):
            by_window_metrics = as_dict(metrics.get("by_window"))
            for wk, wm in by_window_metrics.items():
                if isinstance(wm, dict):
                    row = as_dict(wm)
                    row["key"] = slot.key
                    row["label"] = slot.label
                    by_window_out.setdefault(str(wk), []).append(row)

        logger.info(
            "U4 本番 BT 完了",
            preset=slot.key,
            roi=metrics.get("roi"),
            total_profit=metrics.get("total_profit"),
            purchase_rate=metrics.get("purchase_rate"),
        )

    from vanguard.analysis.guide_comparison_statistics import build_guide_comparison_statistics

    slot_labels = {s.key: s.label for s in slots}
    guide_comparison_stats = dict(
        build_guide_comparison_statistics(
            purchased_frames,
            slot_labels=slot_labels,
            by_window=by_window_out,
        )
    )

    return UnifiedQuadCollection(
        resolved=resolved,
        oof_counts=oof_counts,
        oof_total=oof_total,
        presets_out=presets_out,
        by_window_out=by_window_out,
        skip_metrics=skip_metrics,
        payout_concentration=payout_concentration,
        preset_guide_analysis=preset_guide_analysis,
        preset_extended=preset_extended,
        guide_comparison_stats=guide_comparison_stats,
        purchased_frames=purchased_frames,
    )
