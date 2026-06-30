"""PG-8: 3 系 MILP 参戦率すり合わせ Optuna (G-PR · 回収率制約下で購入率最大化)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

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
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    portfolio_params_for_preset_milp,
)
from vanguard.analysis.phase_t_u4_focus_design_v31 import (
    RACE_BUDGET_JPY,
    FocusConcentrationSpec,
    _summarize_optuna_plateau,
)
from vanguard.analysis.phase_t_u4_preset_helpers import exclude_wide_tickets
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import ExperimentPresetRunSpec
from vanguard.analysis.stage1_deploy_q3_condition_analysis import _aggregate_purchased_slice
from vanguard.analysis.stage1_deploy_remediation import (
    _EV_THRESHOLD_FIELDS,
    DEFAULT_CALIBRATED_V3_OOF,
    DeployDefensiveParticipation,
    DeployFocusRemediation,
    DeployPortfolioLevers,
    DeployRaceGateParams,
    DeployRemediationConfig,
    DeployStandardParticipation,
    _collect_defensive_purchased,
    _collect_gamble_purchased,
    _prepare_audit_eval_paths,
    apply_focus_remediation_to_gamble_purchased,
    defensive_participation_to_dict,
    load_deploy_remediation_config,
    portfolio_levers_from_saved_dict,
    portfolio_levers_to_dict,
    race_gate_params_from_saved_dict,
    race_gate_params_to_dict,
    save_deploy_remediation_config,
    standard_participation_from_saved_dict,
    standard_participation_to_dict,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_REMEDIATION_ROOT,
)
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames
from vanguard.services.tactic_profile import StandardPsychProfile
from vanguard.services.tactical_policy import apply_standard_bt_doctrine_policy

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_preset_participation_alignment")
DEFAULT_REMEDIATION_CONFIG = DEFAULT_REMEDIATION_ROOT / "deploy_remediation_config.json"
DEFAULT_TRIALS = 80
DEFAULT_OPTUNA_SEED = 42
OPTUNA_STUDY_NAME = "stage1_deploy_preset_participation_alignment"
SEARCH_SPACE_VERSION = "v2"
FOCUS_THROTTLE_SEARCH_SPACE_VERSION = "stage1_focus_throttle_v1"
STANDARD_UPLIFT_SEARCH_SPACE_VERSION = "stage2_standard_uplift_v2"

StudyMode = Literal["full", "focus_throttle", "standard_uplift"]

ROI_TARGET_PCT = 100.0
MIN_PURCHASE_RATE_FLOOR = 0.05

PresetKey = Literal["standard", "focus", "defensive"]
PresetReferenceKey = Literal["standard", "steady", "focus", "defensive", "l4_participation"]
ParticipationTier = Literal["S", "A", "B", "—"]

PRODUCTION_PRESET_KEYS: tuple[PresetKey, ...] = ("standard", "focus", "defensive")

PERFORMANCE_AUDIT_N_RACES = 4961

FPA009_BASELINE_PURCHASE_RATE: dict[PresetKey, float] = {
    "standard": 0.1372707115500907,
    "focus": 0.4281394880064503,
    "defensive": 0.08224148357186051,
}

FPA009_BASELINE_RECOVERY_PCT: dict[PresetKey, float] = {
    "standard": 93.77452197665757,
    "focus": 91.12310879527905,
    "defensive": 92.54352898940944,
}

# 指南書 B03 / BA03: 購入率 10-30% (BA03 バランス目安 15-30%) · 枠別サブ帯は順位維持
# steady / l4_participation: 4-preset design candidates (plan 2.3, P1 closure)
PRESET_PR_REFERENCE_BANDS: dict[PresetReferenceKey, tuple[float, float]] = {
    "standard": (0.06, 0.08),
    "steady": (0.06, 0.08),
    "focus": (0.20, 0.32),
    "defensive": (0.10, 0.14),
    "l4_participation": (0.10, 0.14),
}

PRESET_UI_LABELS: dict[PresetReferenceKey, str] = {
    "standard": "標準",
    "steady": "堅実",
    "focus": "利益最大",
    "defensive": "別券種",
    "l4_participation": "機会最大",
}

# Stage 1 focus_throttle: 目標帯は参考ボーナスのみ (上限ペナルティなし)
FOCUS_THROTTLE_TARGET_BAND: tuple[float, float] = (0.10, 0.18)
FOCUS_THROTTLE_BAND_BONUS = 5.0
FOCUS_THROTTLE_ABOVE_FPA009_PENALTY_BASE = 50.0

DEFAULT_FOCUS_THROTTLE_EXPORT = "deploy_remediation_config_pg8_stage1_focus.json"
DEFAULT_STANDARD_UPLIFT_EXPORT = "deploy_remediation_config_pg8_stage2_standard.json"

# G-PR 順位の数値安定用バッファ。0.02 では Stage 1 固定 focus (~36%) に対し
# 標準 (~15%) が届かず success 0/20 だったため 0.01 に緩和 (v2 探索空間拡張と併用)。
STANDARD_UPLIFT_PR_MARGIN = 0.01
STANDARD_UPLIFT_MIN_ERI_DELTA_RANGE = (-0.35, -0.02)
STANDARD_UPLIFT_MAX_TICKETS_CHOICES = (10, 12, 14, 16, 18, 20, 22, 24, 28, 30)
STANDARD_UPLIFT_EV_THRESHOLD_RELIEF_CHOICES = (0.04, 0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20, 0.22, 0.24)


@dataclass(frozen=True, slots=True)
class FocusThrottleKnobs:
    """Stage 1: 集中スロットのみ探索するレバー."""

    focus_min_eri_extra: float
    focus_race_gates: DeployRaceGateParams
    focus_portfolio_levers: DeployPortfolioLevers


@dataclass(frozen=True, slots=True)
class ParticipationTrialKnobs:
    """1 trial 分の 3 系 MILP 参戦レバー."""

    standard: DeployStandardParticipation
    focus_min_eri_extra: float
    focus_race_gates: DeployRaceGateParams
    focus_portfolio_levers: DeployPortfolioLevers
    defensive: DeployDefensiveParticipation


@dataclass(frozen=True, slots=True)
class PresetParticipationMetrics:
    """プリセット別参戦率メトリクス."""

    preset_key: PresetKey
    purchase_rate: float
    n_bets: int
    n_races: int
    recovery_rate_pct: float | None = None


def recovery_rate_pct_from_purchased(purchased: pd.DataFrame) -> float | None:
    """購入済み DataFrame から全体回収率%を算出する."""
    summary = _aggregate_purchased_slice(purchased)
    val = summary.get("recovery_rate_pct")
    if val is None:
        return None
    return float(val)


def purchase_rate_floor_penalty(purchase_rate: float, floor: float = MIN_PURCHASE_RATE_FLOOR) -> float:
    """極端な低購入率のみ減点する (上限は設けない)."""
    if purchase_rate >= floor:
        return 0.0
    return (floor - purchase_rate) * 40.0


def roi_penalty(roi_pct: float | None, target: float = ROI_TARGET_PCT) -> float:
    """回収率が目標未達のとき減点する."""
    if roi_pct is None:
        return 25.0
    if roi_pct >= target:
        return 0.0
    ratio = max(0.0, roi_pct / target)
    return (1.0 - ratio) ** 2 * 12.0


def apply_standard_participation_to_params(
    params: PortfolioParams,
    knobs: DeployStandardParticipation,
) -> PortfolioParams:
    """標準 MILP 参戦レバーを PortfolioParams に反映する."""
    updates: dict[str, float | int] = {
        "single_race_max_tickets_total": knobs.max_tickets_total,
        "single_race_gate_min_ticket_count": knobs.gate_min_ticket_count,
        "single_race_min_expected_return_index": round(
            float(params.single_race_min_expected_return_index) + knobs.min_eri_delta,
            4,
        ),
    }
    if knobs.ev_threshold_relief > 0.0:
        for field in _EV_THRESHOLD_FIELDS:
            current = float(getattr(params, field))
            updates[field] = max(0.0, round(current - knobs.ev_threshold_relief, 4))
    return params.model_copy(update=updates)


def standard_spec_with_participation(
    knobs: DeployStandardParticipation,
    *,
    standard_psych_profile: StandardPsychProfile = "v1",
    force_milp: bool = False,
) -> ExperimentPresetRunSpec:
    """標準 preset spec に PG-8 参戦レバーを載せる."""

    def _resolve(base_params: PortfolioParams) -> PortfolioParams:
        params = portfolio_params_for_preset_milp(
            base_params,
            "standard",
            standard_psych_profile=standard_psych_profile,
            force_milp=force_milp,
        )
        return apply_standard_participation_to_params(params, knobs)

    return ExperimentPresetRunSpec(
        key="standard",
        label="標準 (PG-8 参戦)",
        pro_race_tactic="standard",
        resolve_params=_resolve,
        enforce_tactic_gates=False,
        scale_stakes_to_budget=False,
        force_milp=force_milp,
    )


def defensive_spec_with_participation(knobs: DeployDefensiveParticipation) -> ExperimentPresetRunSpec:
    """守備 preset spec に PG-8 参戦レバーを載せる."""

    def _resolve(base_params: PortfolioParams) -> PortfolioParams:
        params = portfolio_params_for_preset_milp(base_params, "standard")
        params = apply_standard_bt_doctrine_policy(params=params)
        return params.model_copy(
            update={
                "min_odds_wide": knobs.min_odds_wide,
                "wide_min_odds_exclude_enabled": True,
                "single_race_min_expected_return_index": knobs.min_expected_return_index,
                "single_race_max_tickets_total": knobs.max_tickets_total,
            }
        )

    return ExperimentPresetRunSpec(
        key="defensive",
        label="守備 (PG-8 参戦)",
        pro_race_tactic="standard",
        resolve_params=_resolve,
        enforce_tactic_gates=False,
        scale_stakes_to_budget=False,
        force_milp=True,
    )


def collect_standard_purchased_with_participation(
    knobs: DeployStandardParticipation,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path = DEFAULT_PARAMS_TOML,
    normalize_budget_jpy: int = RACE_BUDGET_JPY,
    max_races_per_window: int = 0,
    standard_psych_profile: StandardPsychProfile = "v1",
    force_milp: bool = False,
) -> pd.DataFrame:
    """標準購入済み行を PG-8 レバー付きで収集する."""
    base_params = load_params_from_toml(params_toml)
    spec = standard_spec_with_participation(
        knobs,
        standard_psych_profile=standard_psych_profile,
        force_milp=force_milp,
    )
    purchased, _, _ = collect_preset_audit_frames(
        spec=spec,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=normalize_budget_jpy,
    )
    return exclude_wide_tickets(purchased)


def collect_defensive_purchased_with_participation(
    knobs: DeployDefensiveParticipation,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path = DEFAULT_PARAMS_TOML,
    normalize_budget_jpy: int = RACE_BUDGET_JPY,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """守備購入済み行を PG-8 レバー付きで収集する."""
    base_params = load_params_from_toml(params_toml)
    spec = defensive_spec_with_participation(knobs)
    purchased, _, _ = collect_preset_audit_frames(
        spec=spec,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=normalize_budget_jpy,
    )
    return purchased


def collect_focus_purchased_with_participation(
    knobs: ParticipationTrialKnobs,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_grouped: dict[str, pd.DataFrame],
    focus_spec: FocusConcentrationSpec | None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """集中購入済み行を PG-8 レバー付きで収集する."""
    budget = knobs.focus_portfolio_levers.normalize_budget_jpy
    purchased = _collect_gamble_purchased(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        normalize_budget_jpy=budget,
        min_eri_extra=knobs.focus_min_eri_extra,
        race_gates=knobs.focus_race_gates,
        portfolio_levers=knobs.focus_portfolio_levers,
        max_races_per_window=max_races_per_window,
    )
    if focus_spec is not None:
        purchased = apply_focus_remediation_to_gamble_purchased(
            purchased,
            focus_spec=focus_spec,
            oof_grouped=oof_grouped,
        )
    return purchased


def compute_purchase_rate(purchased: pd.DataFrame, n_total_races: int) -> float:
    """購入率 (ユニーク race_id / 母数) を返す."""
    if n_total_races <= 0:
        return 0.0
    if purchased.empty or "race_id" not in purchased.columns:
        return 0.0
    return float(purchased["race_id"].nunique() / n_total_races)


def compute_participation_score(
    metrics: dict[PresetKey, PresetParticipationMetrics],
) -> float:
    """G-PR 順位を維持しつつ、回収率が許す範囲で購入率合計を最大化するスコア."""
    pr_std = metrics["standard"].purchase_rate
    pr_foc = metrics["focus"].purchase_rate
    pr_def = metrics["defensive"].purchase_rate
    score = (pr_std + pr_foc + pr_def) * 100.0

    if pr_std > pr_foc > pr_def:
        score += 20.0
        score += 3.0 * (pr_std - pr_foc) * 100.0
        score += 1.5 * (pr_foc - pr_def) * 100.0
    else:
        if pr_std <= pr_foc:
            score -= 20.0 + (pr_foc - pr_std) * 60.0
        if pr_foc <= pr_def:
            score -= 15.0 + (pr_def - pr_foc) * 60.0

    for key in ("standard", "focus", "defensive"):
        m = metrics[key]
        score -= roi_penalty(m.recovery_rate_pct)
        baseline_roi = FPA009_BASELINE_RECOVERY_PCT[key]
        roi = m.recovery_rate_pct
        if roi is not None and roi < baseline_roi:
            score -= (baseline_roi - roi) * 0.12
        score -= purchase_rate_floor_penalty(m.purchase_rate)

    return score


def collect_baseline_standard_purchased(
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path = DEFAULT_PARAMS_TOML,
    normalize_budget_jpy: int = RACE_BUDGET_JPY,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """FPA009 経路の標準購入済み行を収集する (PG-8 参戦レバーなし)."""
    from vanguard.analysis.phase_t_u4_stake_accounting_unification import STANDARD_SLOT
    from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
    from vanguard.analysis.standard_v3_unified_comparison import _collect_slot_frames

    base_params = load_params_from_toml(params_toml)
    cfg = LongtermRunConfig(
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
        max_races_per_window=max_races_per_window,
    )
    purchased, _, _, _ = _collect_slot_frames(
        STANDARD_SLOT,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=supplements,
        cfg=cfg,
    )
    return exclude_wide_tickets(purchased)


def collect_steady_standard_purchased(
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path = DEFAULT_PARAMS_TOML,
    normalize_budget_jpy: int = RACE_BUDGET_JPY,
    max_races_per_window: int = 0,
    remediation_config_path: Path | None = None,
) -> pd.DataFrame:
    """堅実試験スロット (trial_presets.steady) の標準購入済み行を収集する (PG-7 G-CORR 正本).

    manifest の remediation + bt_psych_profile を用いる。
    v3 性能監査 OOF では FPA009 標準スロットと購入集合が一致する場合がある。
    FPA005 / 独立性監査 (315 bets) と揃えるには呼び出し側で v2c OOF を渡すこと。
    """
    from vanguard.analysis.stage1_preset_trial_observation import steady_trial_bt_psych_profile
    from vanguard.services.preset_trial_runtime import load_trial_manifest

    manifest = load_trial_manifest()
    trial_presets = cast(dict[str, object], manifest["trial_presets"])
    steady_block = cast(dict[str, object], trial_presets["steady"])
    remediation_path = (
        remediation_config_path
        if remediation_config_path is not None
        else Path(str(steady_block["milp_remediation_path"]))
    )
    remediation_cfg = load_deploy_remediation_config(remediation_path)
    if remediation_cfg.standard is None:
        msg = f"堅実 remediation.standard が無い: {remediation_path}"
        raise ValueError(msg)
    psych = steady_trial_bt_psych_profile(cast(dict[str, Any], steady_block))
    return collect_standard_purchased_with_participation(
        remediation_cfg.standard,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
        max_races_per_window=max_races_per_window,
        standard_psych_profile=psych,
        force_milp=False,
    )


def collect_baseline_defensive_purchased(
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path = DEFAULT_PARAMS_TOML,
    normalize_budget_jpy: int = RACE_BUDGET_JPY,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """FPA009 経路の守備購入済み行を収集する (PG-8 参戦レバーなし)."""
    return _collect_defensive_purchased(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
        max_races_per_window=max_races_per_window,
    )


def collect_focus_purchased_with_throttle_knobs(
    knobs: FocusThrottleKnobs,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_grouped: dict[str, pd.DataFrame],
    focus_spec: FocusConcentrationSpec | None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """集中購入済み行を Stage 1 focus_throttle レバー付きで収集する."""
    budget = knobs.focus_portfolio_levers.normalize_budget_jpy
    purchased = _collect_gamble_purchased(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        normalize_budget_jpy=budget,
        min_eri_extra=knobs.focus_min_eri_extra,
        race_gates=knobs.focus_race_gates,
        portfolio_levers=knobs.focus_portfolio_levers,
        max_races_per_window=max_races_per_window,
    )
    if focus_spec is not None:
        purchased = apply_focus_remediation_to_gamble_purchased(
            purchased,
            focus_spec=focus_spec,
            oof_grouped=oof_grouped,
        )
    return purchased


def compute_focus_throttle_score(metrics: PresetParticipationMetrics) -> float:
    """集中購入率を最大化しつつ FPA009 回収率を下回らないスコア (上限帯ペナルティなし)."""
    pr = metrics.purchase_rate
    roi = metrics.recovery_rate_pct
    baseline_pr = FPA009_BASELINE_PURCHASE_RATE["focus"]
    baseline_roi = FPA009_BASELINE_RECOVERY_PCT["focus"]

    score = pr * 100.0
    score -= roi_penalty(roi)
    if roi is not None and roi < baseline_roi:
        score -= (baseline_roi - roi) * 0.12
    score -= purchase_rate_floor_penalty(pr)

    if pr >= baseline_pr:
        score -= FOCUS_THROTTLE_ABOVE_FPA009_PENALTY_BASE + (pr - baseline_pr) * 200.0

    band_low, band_high = FOCUS_THROTTLE_TARGET_BAND
    if band_low <= pr <= band_high:
        score += FOCUS_THROTTLE_BAND_BONUS

    return score


def focus_throttle_success(metrics: PresetParticipationMetrics) -> bool:
    """集中購入率が FPA009 より有意に低く、回収率が FPA009 以上であること."""
    pr = metrics.purchase_rate
    roi = metrics.recovery_rate_pct
    baseline_pr = FPA009_BASELINE_PURCHASE_RATE["focus"]
    baseline_roi = FPA009_BASELINE_RECOVERY_PCT["focus"]
    if pr >= baseline_pr:
        return False
    if roi is None:
        return False
    return roi >= baseline_roi


def compute_standard_uplift_score(metrics: dict[PresetKey, PresetParticipationMetrics]) -> float:
    """標準購入率を最大化し、標準>集中+margin と回収率制約を満たすスコア."""
    pr_std = metrics["standard"].purchase_rate
    pr_foc = metrics["focus"].purchase_rate
    pr_def = metrics["defensive"].purchase_rate
    margin = STANDARD_UPLIFT_PR_MARGIN

    score = pr_std * 100.0

    if pr_std > pr_foc + margin:
        score += 10.0 + (pr_std - pr_foc - margin) * 40.0
    else:
        score -= 30.0 + (pr_foc + margin - pr_std) * 80.0

    if pr_foc > pr_def:
        score += 2.0 + (pr_foc - pr_def) * 20.0
    else:
        score -= 15.0 + (pr_def - pr_foc) * 60.0

    for key in ("standard", "focus", "defensive"):
        m = metrics[key]
        score -= roi_penalty(m.recovery_rate_pct)
        baseline_roi = FPA009_BASELINE_RECOVERY_PCT[key]
        roi = m.recovery_rate_pct
        if roi is not None and roi < baseline_roi:
            score -= (baseline_roi - roi) * 0.12
        score -= purchase_rate_floor_penalty(m.purchase_rate)

    return score


def standard_uplift_success(metrics: dict[PresetKey, PresetParticipationMetrics]) -> bool:
    """標準購入率が集中+margin を超え、G-PR 順位が成立すること."""
    pr_std = metrics["standard"].purchase_rate
    pr_foc = metrics["focus"].purchase_rate
    pr_def = metrics["defensive"].purchase_rate
    return pr_std > pr_foc + STANDARD_UPLIFT_PR_MARGIN and pr_foc > pr_def


def assign_participation_tier(metrics: dict[PresetKey, PresetParticipationMetrics]) -> ParticipationTier:
    """参戦率 Tier (G-PR + 回収率 · 購入率は高め志向)."""
    pr_std = metrics["standard"].purchase_rate
    pr_foc = metrics["focus"].purchase_rate
    pr_def = metrics["defensive"].purchase_rate
    gpr_ok = pr_std > pr_foc > pr_def
    roi_ok = all(_recovery_at_least(metrics, key, ROI_TARGET_PCT) for key in ("standard", "focus", "defensive"))
    roi_non_worse_than_fpa009 = all(
        _recovery_at_least(metrics, key, FPA009_BASELINE_RECOVERY_PCT[key])
        for key in ("standard", "focus", "defensive")
    )
    if gpr_ok and roi_ok:
        return "S"
    if gpr_ok and roi_non_worse_than_fpa009:
        return "A"
    if gpr_ok:
        return "B"
    if pr_std > pr_foc or pr_foc > pr_def:
        return "B"
    return "—"


def participation_knobs_from_trial(trial: object) -> ParticipationTrialKnobs:
    """Optuna trial から ParticipationTrialKnobs を構築する."""
    import optuna

    t = cast(optuna.Trial, trial)
    standard = DeployStandardParticipation(
        min_eri_delta=float(t.suggest_float("std_min_eri_delta", -0.14, -0.02)),
        max_tickets_total=int(t.suggest_categorical("std_max_tickets_total", [10, 12, 14, 16, 18])),
        ev_threshold_relief=float(t.suggest_categorical("std_ev_threshold_relief", [0.04, 0.06, 0.08, 0.10, 0.12])),
        gate_min_ticket_count=int(t.suggest_int("std_gate_min_ticket_count", 1, 2)),
    )
    focus_min_eri = float(t.suggest_float("foc_min_eri_extra", 0.04, 0.20))
    focus_gates = DeployRaceGateParams(
        min_total_expected_profit_jpy=int(t.suggest_categorical("foc_min_total_expected_profit_jpy", [0, 2500, 5000])),
        gate_min_profit_p10_jpy=float(
            t.suggest_categorical("foc_gate_min_profit_p10_jpy", [-1_000_000.0, -50_000.0, -10_000.0, 0.0])
        ),
        gate_max_concentration_share=float(
            t.suggest_categorical("foc_gate_max_concentration_share", [0.55, 0.65, 0.75, 0.85])
        ),
        gate_min_ticket_count=int(t.suggest_categorical("foc_gate_min_ticket_count", [1, 2, 3])),
        min_distinct_horses=int(t.suggest_categorical("foc_min_distinct_horses", [1, 2, 3])),
    )
    profile_raw = t.suggest_categorical("foc_bet_type_profile", ["default", "win_heavy", "exacta_only"])
    focus_levers = DeployPortfolioLevers(
        normalize_budget_jpy=int(t.suggest_categorical("foc_normalize_budget_jpy", [2500, 3000])),
        single_race_max_tickets_total=int(t.suggest_categorical("foc_max_tickets_total", [4, 5, 6, 8])),
        ev_threshold_bump=float(t.suggest_categorical("foc_ev_threshold_bump", [0.0, 0.02, 0.04, 0.06])),
        bet_type_profile=cast(
            Literal["default", "win_heavy", "exacta_only", "no_trio"],
            profile_raw if profile_raw in {"default", "win_heavy", "exacta_only", "no_trio"} else "default",
        ),
    )
    defensive = DeployDefensiveParticipation(
        min_expected_return_index=float(
            t.suggest_categorical("def_min_expected_return_index", [1.04, 1.06, 1.08, 1.10])
        ),
        max_tickets_total=int(t.suggest_categorical("def_max_tickets_total", [3, 4, 5, 6])),
        min_odds_wide=float(t.suggest_categorical("def_min_odds_wide", [3.0, 3.5, 4.0, 4.5])),
    )
    return ParticipationTrialKnobs(
        standard=standard,
        focus_min_eri_extra=focus_min_eri,
        focus_race_gates=focus_gates,
        focus_portfolio_levers=focus_levers,
        defensive=defensive,
    )


def focus_throttle_knobs_from_trial(trial: object) -> FocusThrottleKnobs:
    """Optuna trial から集中スロットのみのレバーを構築する (Stage 1)."""
    import optuna

    t = cast(optuna.Trial, trial)
    focus_min_eri = float(t.suggest_float("foc_min_eri_extra", 0.12, 0.35))
    focus_gates = DeployRaceGateParams(
        min_total_expected_profit_jpy=int(
            t.suggest_categorical("foc_min_total_expected_profit_jpy", [0, 2500, 5000, 9375, 12500])
        ),
        gate_min_profit_p10_jpy=float(
            t.suggest_categorical("foc_gate_min_profit_p10_jpy", [-1_000_000.0, -50_000.0, -10_000.0, 0.0, 5000.0])
        ),
        gate_max_concentration_share=float(t.suggest_float("foc_gate_max_concentration_share", 0.35, 0.85)),
        gate_min_ticket_count=int(t.suggest_categorical("foc_gate_min_ticket_count", [1, 2, 3])),
        min_distinct_horses=int(t.suggest_categorical("foc_min_distinct_horses", [1, 2, 3, 4])),
    )
    profile_raw = t.suggest_categorical("foc_bet_type_profile", ["default", "win_heavy", "exacta_only", "no_trio"])
    focus_levers = DeployPortfolioLevers(
        normalize_budget_jpy=int(t.suggest_categorical("foc_normalize_budget_jpy", [2000, 2500, 3000])),
        single_race_max_tickets_total=int(t.suggest_categorical("foc_max_tickets_total", [3, 4, 5, 6])),
        ev_threshold_bump=float(t.suggest_categorical("foc_ev_threshold_bump", [0.0, 0.02, 0.04, 0.06, 0.08])),
        bet_type_profile=cast(
            Literal["default", "win_heavy", "exacta_only", "no_trio"],
            profile_raw if profile_raw in {"default", "win_heavy", "exacta_only", "no_trio"} else "default",
        ),
    )
    return FocusThrottleKnobs(
        focus_min_eri_extra=focus_min_eri,
        focus_race_gates=focus_gates,
        focus_portfolio_levers=focus_levers,
    )


def standard_uplift_knobs_from_trial(trial: object) -> DeployStandardParticipation:
    """Optuna trial から標準スロットのみのレバーを構築する (Stage 2)."""
    import optuna

    t = cast(optuna.Trial, trial)
    min_lo, min_hi = STANDARD_UPLIFT_MIN_ERI_DELTA_RANGE
    return DeployStandardParticipation(
        min_eri_delta=float(t.suggest_float("std_min_eri_delta", min_lo, min_hi)),
        max_tickets_total=int(
            t.suggest_categorical("std_max_tickets_total", list(STANDARD_UPLIFT_MAX_TICKETS_CHOICES))
        ),
        ev_threshold_relief=float(
            t.suggest_categorical("std_ev_threshold_relief", list(STANDARD_UPLIFT_EV_THRESHOLD_RELIEF_CHOICES))
        ),
        gate_min_ticket_count=int(t.suggest_int("std_gate_min_ticket_count", 1, 2)),
    )


def focus_throttle_knobs_from_dict(data: Mapping[str, object]) -> FocusThrottleKnobs:
    """保存済み focus_throttle knobs dict から FocusThrottleKnobs を復元する."""
    focus_gates_raw = data.get("focus_race_gates")
    focus_gates = (
        race_gate_params_from_saved_dict(
            cast(Mapping[str, object], focus_gates_raw) if isinstance(focus_gates_raw, dict) else None
        )
        or DeployRaceGateParams()
    )
    focus_levers_raw = data.get("focus_portfolio_levers")
    focus_levers = (
        portfolio_levers_from_saved_dict(
            cast(Mapping[str, object], focus_levers_raw) if isinstance(focus_levers_raw, dict) else None
        )
        or DeployPortfolioLevers()
    )
    return FocusThrottleKnobs(
        focus_min_eri_extra=as_float(data.get("focus_min_eri_extra")) or 0.0,
        focus_race_gates=focus_gates,
        focus_portfolio_levers=focus_levers,
    )


def focus_throttle_knobs_from_remediation_config(path: Path) -> FocusThrottleKnobs:
    """Stage 1 remediation export から固定集中レバーを読み込む."""
    cfg = load_deploy_remediation_config(path)
    if cfg.focus is None:
        msg = "remediation config に focus ブロックが無い"
        raise ValueError(msg)
    focus = cfg.focus
    return FocusThrottleKnobs(
        focus_min_eri_extra=focus.gamble_min_eri_extra,
        focus_race_gates=focus.race_gates or DeployRaceGateParams(),
        focus_portfolio_levers=focus.portfolio_levers or DeployPortfolioLevers(),
    )


def evaluate_focus_throttle_knobs(
    knobs: FocusThrottleKnobs,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_grouped: dict[str, pd.DataFrame],
    n_total_races: int,
    focus_spec: FocusConcentrationSpec | None,
    baseline_metrics: dict[PresetKey, PresetParticipationMetrics],
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
) -> tuple[dict[PresetKey, PresetParticipationMetrics], float, bool]:
    """集中のみ MILP 再収集し、標準・守備は baseline 固定でスコアを返す."""
    foc_purchased = collect_focus_purchased_with_throttle_knobs(
        knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    metrics: dict[PresetKey, PresetParticipationMetrics] = {
        "standard": baseline_metrics["standard"],
        "focus": PresetParticipationMetrics(
            preset_key="focus",
            purchase_rate=compute_purchase_rate(foc_purchased, n_total_races),
            n_bets=len(foc_purchased),
            n_races=int(foc_purchased["race_id"].nunique()) if not foc_purchased.empty else 0,
            recovery_rate_pct=recovery_rate_pct_from_purchased(foc_purchased),
        ),
        "defensive": baseline_metrics["defensive"],
    }
    score = compute_focus_throttle_score(metrics["focus"])
    success = focus_throttle_success(metrics["focus"])
    return metrics, score, success


def evaluate_standard_uplift_knobs(
    standard: DeployStandardParticipation,
    fixed_focus: FocusThrottleKnobs,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_grouped: dict[str, pd.DataFrame],
    n_total_races: int,
    focus_spec: FocusConcentrationSpec | None,
    baseline_defensive: PresetParticipationMetrics,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
) -> tuple[dict[PresetKey, PresetParticipationMetrics], float, bool]:
    """標準のみ MILP 再収集し、集中は Stage 1 固定 · 守備は baseline 固定でスコアを返す."""
    std_purchased = collect_standard_purchased_with_participation(
        standard,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    foc_purchased = collect_focus_purchased_with_throttle_knobs(
        fixed_focus,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    metrics: dict[PresetKey, PresetParticipationMetrics] = {
        "standard": PresetParticipationMetrics(
            preset_key="standard",
            purchase_rate=compute_purchase_rate(std_purchased, n_total_races),
            n_bets=len(std_purchased),
            n_races=int(std_purchased["race_id"].nunique()) if not std_purchased.empty else 0,
            recovery_rate_pct=recovery_rate_pct_from_purchased(std_purchased),
        ),
        "focus": PresetParticipationMetrics(
            preset_key="focus",
            purchase_rate=compute_purchase_rate(foc_purchased, n_total_races),
            n_bets=len(foc_purchased),
            n_races=int(foc_purchased["race_id"].nunique()) if not foc_purchased.empty else 0,
            recovery_rate_pct=recovery_rate_pct_from_purchased(foc_purchased),
        ),
        "defensive": baseline_defensive,
    }
    score = compute_standard_uplift_score(metrics)
    success = standard_uplift_success(metrics)
    return metrics, score, success


def evaluate_participation_knobs(
    knobs: ParticipationTrialKnobs,
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    oof_grouped: dict[str, pd.DataFrame],
    n_total_races: int,
    focus_spec: FocusConcentrationSpec | None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
) -> tuple[dict[PresetKey, PresetParticipationMetrics], float, ParticipationTier]:
    """3 系を MILP 再収集し参戦率スコアを返す."""
    std_purchased = collect_standard_purchased_with_participation(
        knobs.standard,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    foc_purchased = collect_focus_purchased_with_participation(
        knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    def_purchased = collect_defensive_purchased_with_participation(
        knobs.defensive,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    metrics: dict[PresetKey, PresetParticipationMetrics] = {
        "standard": PresetParticipationMetrics(
            preset_key="standard",
            purchase_rate=compute_purchase_rate(std_purchased, n_total_races),
            n_bets=len(std_purchased),
            n_races=int(std_purchased["race_id"].nunique()) if not std_purchased.empty else 0,
            recovery_rate_pct=recovery_rate_pct_from_purchased(std_purchased),
        ),
        "focus": PresetParticipationMetrics(
            preset_key="focus",
            purchase_rate=compute_purchase_rate(foc_purchased, n_total_races),
            n_bets=len(foc_purchased),
            n_races=int(foc_purchased["race_id"].nunique()) if not foc_purchased.empty else 0,
            recovery_rate_pct=recovery_rate_pct_from_purchased(foc_purchased),
        ),
        "defensive": PresetParticipationMetrics(
            preset_key="defensive",
            purchase_rate=compute_purchase_rate(def_purchased, n_total_races),
            n_bets=len(def_purchased),
            n_races=int(def_purchased["race_id"].nunique()) if not def_purchased.empty else 0,
            recovery_rate_pct=recovery_rate_pct_from_purchased(def_purchased),
        ),
    }
    score = compute_participation_score(metrics)
    tier = assign_participation_tier(metrics)
    return metrics, score, tier


def knobs_to_remediation_config(
    knobs: ParticipationTrialKnobs,
    *,
    base: DeployRemediationConfig,
    focus_spec: FocusConcentrationSpec,
) -> DeployRemediationConfig:
    """PG-8 best trial を DeployRemediationConfig に写す."""
    focus = DeployFocusRemediation(
        focus_spec=focus_spec,
        gamble_min_eri_extra=knobs.focus_min_eri_extra,
        race_gates=knobs.focus_race_gates,
        portfolio_levers=knobs.focus_portfolio_levers,
        ticket_gates=base.focus.ticket_gates if base.focus is not None else None,
    )
    return DeployRemediationConfig(
        focus=focus,
        standard=knobs.standard,
        defensive=knobs.defensive,
        calibrated_oof_path=base.calibrated_oof_path,
        generated_at=datetime.now(tz=UTC).isoformat(),
        notes="PG-8 preset participation alignment",
    )


def knobs_to_focus_remediation_config(
    knobs: FocusThrottleKnobs,
    *,
    base: DeployRemediationConfig,
    focus_spec: FocusConcentrationSpec,
) -> DeployRemediationConfig:
    """Stage 1 best trial を focus のみ更新した DeployRemediationConfig に写す."""
    focus = DeployFocusRemediation(
        focus_spec=focus_spec,
        gamble_min_eri_extra=knobs.focus_min_eri_extra,
        race_gates=knobs.focus_race_gates,
        portfolio_levers=knobs.focus_portfolio_levers,
        ticket_gates=base.focus.ticket_gates if base.focus is not None else None,
    )
    return DeployRemediationConfig(
        focus=focus,
        standard=base.standard,
        defensive=base.defensive,
        calibrated_oof_path=base.calibrated_oof_path,
        generated_at=datetime.now(tz=UTC).isoformat(),
        notes="PG-8 Stage 1 focus throttle",
    )


def _recovery_at_least(
    metrics: dict[PresetKey, PresetParticipationMetrics],
    key: PresetKey,
    threshold: float,
) -> bool:
    """回収率が閾値以上か."""
    roi = metrics[key].recovery_rate_pct
    return roi is not None and roi >= threshold


def participation_knobs_from_dict(data: Mapping[str, object]) -> ParticipationTrialKnobs:
    """保存済み knobs dict から ParticipationTrialKnobs を復元する."""
    standard_raw = data.get("standard")
    if not isinstance(standard_raw, dict):
        msg = "knobs.standard が dict でない"
        raise ValueError(msg)
    standard_map = cast(Mapping[str, object], standard_raw)
    standard = DeployStandardParticipation(
        min_eri_delta=as_float(standard_map.get("min_eri_delta")) or 0.0,
        max_tickets_total=as_int(standard_map.get("max_tickets_total")) or 10,
        ev_threshold_relief=as_float(standard_map.get("ev_threshold_relief")) or 0.0,
        gate_min_ticket_count=as_int(standard_map.get("gate_min_ticket_count")) or 1,
    )
    focus_gates_raw = data.get("focus_race_gates")
    focus_gates = (
        race_gate_params_from_saved_dict(
            cast(Mapping[str, object], focus_gates_raw) if isinstance(focus_gates_raw, dict) else None
        )
        or DeployRaceGateParams()
    )
    focus_levers_raw = data.get("focus_portfolio_levers")
    focus_levers = (
        portfolio_levers_from_saved_dict(
            cast(Mapping[str, object], focus_levers_raw) if isinstance(focus_levers_raw, dict) else None
        )
        or DeployPortfolioLevers()
    )
    defensive_raw = data.get("defensive")
    if not isinstance(defensive_raw, dict):
        msg = "knobs.defensive が dict でない"
        raise ValueError(msg)
    defensive_map = cast(Mapping[str, object], defensive_raw)
    defensive = DeployDefensiveParticipation(
        min_expected_return_index=as_float(defensive_map.get("min_expected_return_index")) or 1.06,
        max_tickets_total=as_int(defensive_map.get("max_tickets_total")) or 3,
        min_odds_wide=as_float(defensive_map.get("min_odds_wide")) or 4.0,
    )
    return ParticipationTrialKnobs(
        standard=standard,
        focus_min_eri_extra=as_float(data.get("focus_min_eri_extra")) or 0.0,
        focus_race_gates=focus_gates,
        focus_portfolio_levers=focus_levers,
        defensive=defensive,
    )


def run_participation_reevaluation(
    knobs: ParticipationTrialKnobs,
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    trial_number: int | None = None,
    label: str | None = None,
) -> dict[str, Any]:
    """固定 knobs で全窓 MILP 再収集し参戦率を再評価する (Optuna なし)."""
    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )
    resolved_work = work_root or (output_root / "_work_pg8_reeval")
    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=resolved_work,
    )
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    n_total_races = int(oof_df["race_id"].nunique()) if not oof_df.empty else PERFORMANCE_AUDIT_N_RACES

    metrics, score, tier = evaluate_participation_knobs(
        knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        n_total_races=n_total_races,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=0,
    )

    fpa009_comparison = {
        key: {
            "fpa009_purchase_rate": FPA009_BASELINE_PURCHASE_RATE[key],
            "pg8_purchase_rate": metrics[key].purchase_rate,
            "purchase_rate_delta": metrics[key].purchase_rate - FPA009_BASELINE_PURCHASE_RATE[key],
            "fpa009_recovery_rate_pct": FPA009_BASELINE_RECOVERY_PCT[key],
            "pg8_recovery_rate_pct": metrics[key].recovery_rate_pct,
            "recovery_rate_delta": (
                (metrics[key].recovery_rate_pct or 0.0) - FPA009_BASELINE_RECOVERY_PCT[key]
                if metrics[key].recovery_rate_pct is not None
                else None
            ),
        }
        for key in ("standard", "focus", "defensive")
    }

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "milp_participation_reevaluation_full_window",
        "trial_number": trial_number,
        "label": label,
        "n_total_races": n_total_races,
        "knobs": trial_knobs_to_dict(knobs),
        "per_preset_metrics": metrics_to_dict(metrics),
        "score": score,
        "tier": tier,
        "g_pr_order": (
            metrics["standard"].purchase_rate > metrics["focus"].purchase_rate > metrics["defensive"].purchase_rate
        ),
        "fpa009_comparison": fpa009_comparison,
    }
    output_root.mkdir(parents=True, exist_ok=True)
    suffix = f"trial{trial_number}" if trial_number is not None else "knobs"
    json_path = output_root / f"stage1_deploy_preset_participation_reeval_{suffix}_full.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "participation_reevaluation_complete",
        json_path=str(json_path),
        tier=tier,
        score=score,
    )
    artifact["json_path"] = str(json_path)
    return artifact


def run_focus_throttle_full_reevaluation(
    focus_knobs: FocusThrottleKnobs,
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    trial_number: int | None = None,
    label: str | None = None,
) -> dict[str, Any]:
    """Stage 1 focus_throttle knobs で全窓 MILP 再収集し参戦率を再評価する."""
    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )
    resolved_work = work_root or (output_root / "_work_pg8_stage1_reeval")
    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=resolved_work,
    )
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    n_total_races = int(oof_df["race_id"].nunique()) if not oof_df.empty else PERFORMANCE_AUDIT_N_RACES

    baseline_partial = _collect_baseline_preset_metrics(
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=0,
    )
    baseline_metrics: dict[PresetKey, PresetParticipationMetrics] = {
        "standard": baseline_partial["standard"],
        "focus": PresetParticipationMetrics(
            preset_key="focus",
            purchase_rate=FPA009_BASELINE_PURCHASE_RATE["focus"],
            n_bets=0,
            n_races=0,
            recovery_rate_pct=FPA009_BASELINE_RECOVERY_PCT["focus"],
        ),
        "defensive": baseline_partial["defensive"],
    }

    metrics, focus_score, focus_success = evaluate_focus_throttle_knobs(
        focus_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        n_total_races=n_total_races,
        focus_spec=focus_spec,
        baseline_metrics=baseline_metrics,
        params_toml=params_toml,
        max_races_per_window=0,
    )
    score = compute_participation_score(metrics)
    tier = assign_participation_tier(metrics)

    fpa009_comparison = {
        key: {
            "fpa009_purchase_rate": FPA009_BASELINE_PURCHASE_RATE[key],
            "pg8_purchase_rate": metrics[key].purchase_rate,
            "purchase_rate_delta": metrics[key].purchase_rate - FPA009_BASELINE_PURCHASE_RATE[key],
            "fpa009_recovery_rate_pct": FPA009_BASELINE_RECOVERY_PCT[key],
            "pg8_recovery_rate_pct": metrics[key].recovery_rate_pct,
            "recovery_rate_delta": (
                (metrics[key].recovery_rate_pct or 0.0) - FPA009_BASELINE_RECOVERY_PCT[key]
                if metrics[key].recovery_rate_pct is not None
                else None
            ),
        }
        for key in ("standard", "focus", "defensive")
    }

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "milp_focus_throttle_reevaluation_full_window",
        "study_mode": "focus_throttle",
        "trial_number": trial_number,
        "label": label,
        "n_total_races": n_total_races,
        "knobs": focus_throttle_knobs_to_dict(focus_knobs),
        "per_preset_metrics": metrics_to_dict(metrics),
        "focus_throttle_score": focus_score,
        "focus_throttle_success": focus_success,
        "score": score,
        "tier": tier,
        "g_pr_order": (
            metrics["standard"].purchase_rate > metrics["focus"].purchase_rate > metrics["defensive"].purchase_rate
        ),
        "fpa009_comparison": fpa009_comparison,
    }
    output_root.mkdir(parents=True, exist_ok=True)
    suffix = f"trial{trial_number}" if trial_number is not None else "knobs"
    json_path = output_root / f"stage1_deploy_preset_participation_reeval_{suffix}_full.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "focus_throttle_reevaluation_complete",
        json_path=str(json_path),
        tier=tier,
        g_pr_order=artifact["g_pr_order"],
    )
    artifact["json_path"] = str(json_path)
    return artifact


def run_standard_uplift_full_reevaluation(
    standard: DeployStandardParticipation,
    fixed_focus: FocusThrottleKnobs,
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    trial_number: int | None = None,
    label: str | None = None,
) -> dict[str, Any]:
    """Stage 2 standard_uplift knobs で全窓 MILP 再収集し参戦率を再評価する."""
    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )
    resolved_work = work_root or (output_root / "_work_pg8_stage2_reeval")
    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=resolved_work,
    )
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    n_total_races = int(oof_df["race_id"].nunique()) if not oof_df.empty else PERFORMANCE_AUDIT_N_RACES

    baseline_partial = _collect_baseline_preset_metrics(
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=0,
    )
    baseline_defensive = baseline_partial["defensive"]

    metrics, uplift_score, uplift_success = evaluate_standard_uplift_knobs(
        standard,
        fixed_focus,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        n_total_races=n_total_races,
        focus_spec=focus_spec,
        baseline_defensive=baseline_defensive,
        params_toml=params_toml,
        max_races_per_window=0,
    )
    tier = assign_participation_tier(metrics)

    fpa009_comparison = {
        key: {
            "fpa009_purchase_rate": FPA009_BASELINE_PURCHASE_RATE[key],
            "pg8_purchase_rate": metrics[key].purchase_rate,
            "purchase_rate_delta": metrics[key].purchase_rate - FPA009_BASELINE_PURCHASE_RATE[key],
            "fpa009_recovery_rate_pct": FPA009_BASELINE_RECOVERY_PCT[key],
            "pg8_recovery_rate_pct": metrics[key].recovery_rate_pct,
            "recovery_rate_delta": (
                (metrics[key].recovery_rate_pct or 0.0) - FPA009_BASELINE_RECOVERY_PCT[key]
                if metrics[key].recovery_rate_pct is not None
                else None
            ),
        }
        for key in ("standard", "focus", "defensive")
    }

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "milp_standard_uplift_reevaluation_full_window",
        "study_mode": "standard_uplift",
        "trial_number": trial_number,
        "label": label,
        "n_total_races": n_total_races,
        "knobs": {
            "standard": standard_participation_to_dict(standard),
            "fixed_focus": focus_throttle_knobs_to_dict(fixed_focus),
        },
        "per_preset_metrics": metrics_to_dict(metrics),
        "standard_uplift_score": uplift_score,
        "standard_uplift_success": uplift_success,
        "score": uplift_score,
        "tier": tier,
        "g_pr_order": standard_uplift_success(metrics),
        "fpa009_comparison": fpa009_comparison,
    }
    output_root.mkdir(parents=True, exist_ok=True)
    suffix = f"trial{trial_number}" if trial_number is not None else "knobs"
    json_path = output_root / f"stage1_deploy_preset_participation_reeval_{suffix}_full.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "standard_uplift_reevaluation_complete",
        json_path=str(json_path),
        tier=tier,
        g_pr_order=artifact["g_pr_order"],
        standard_uplift_success=uplift_success,
    )
    artifact["json_path"] = str(json_path)
    return artifact


def knobs_to_standard_uplift_remediation_config(
    standard: DeployStandardParticipation,
    fixed_focus: FocusThrottleKnobs,
    *,
    base: DeployRemediationConfig,
    focus_spec: FocusConcentrationSpec,
) -> DeployRemediationConfig:
    """Stage 2 best trial を standard + Stage 1 focus を載せた DeployRemediationConfig に写す."""
    focus = DeployFocusRemediation(
        focus_spec=focus_spec,
        gamble_min_eri_extra=fixed_focus.focus_min_eri_extra,
        race_gates=fixed_focus.focus_race_gates,
        portfolio_levers=fixed_focus.focus_portfolio_levers,
        ticket_gates=base.focus.ticket_gates if base.focus is not None else None,
    )
    return DeployRemediationConfig(
        focus=focus,
        standard=standard,
        defensive=base.defensive,
        calibrated_oof_path=base.calibrated_oof_path,
        generated_at=datetime.now(tz=UTC).isoformat(),
        notes="PG-8 Stage 2 standard uplift",
    )


def trial_knobs_to_dict(knobs: ParticipationTrialKnobs) -> dict[str, object]:
    """ParticipationTrialKnobs を JSON 用 dict に変換する."""
    return {
        "standard": standard_participation_to_dict(knobs.standard),
        "focus_min_eri_extra": knobs.focus_min_eri_extra,
        "focus_race_gates": race_gate_params_to_dict(knobs.focus_race_gates),
        "focus_portfolio_levers": portfolio_levers_to_dict(knobs.focus_portfolio_levers),
        "defensive": defensive_participation_to_dict(knobs.defensive),
    }


def focus_throttle_knobs_to_dict(knobs: FocusThrottleKnobs) -> dict[str, object]:
    """FocusThrottleKnobs を JSON 用 dict に変換する."""
    return {
        "focus_min_eri_extra": knobs.focus_min_eri_extra,
        "focus_race_gates": race_gate_params_to_dict(knobs.focus_race_gates),
        "focus_portfolio_levers": portfolio_levers_to_dict(knobs.focus_portfolio_levers),
    }


def metrics_to_dict(metrics: dict[PresetKey, PresetParticipationMetrics]) -> dict[str, object]:
    """PresetParticipationMetrics 群を JSON 用 dict に変換する."""
    return {
        key: {
            "preset_key": m.preset_key,
            "purchase_rate": m.purchase_rate,
            "n_bets": m.n_bets,
            "n_races": m.n_races,
            "recovery_rate_pct": m.recovery_rate_pct,
            "reference_band_low": PRESET_PR_REFERENCE_BANDS[key][0],
            "reference_band_high": PRESET_PR_REFERENCE_BANDS[key][1],
            "fpa009_recovery_rate_pct": FPA009_BASELINE_RECOVERY_PCT[key],
        }
        for key, m in metrics.items()
    }


def describe_search_space() -> dict[str, object]:
    """探索空間メタデータ."""
    return {
        "version": SEARCH_SPACE_VERSION,
        "objective": "g_pr_order_maximize_purchase_rate_under_roi",
        "roi_target_pct": ROI_TARGET_PCT,
        "min_purchase_rate_floor": MIN_PURCHASE_RATE_FLOOR,
        "preset_pr_reference_bands": {k: list(v) for k, v in PRESET_PR_REFERENCE_BANDS.items()},
        "fpa009_baseline_purchase_rate": FPA009_BASELINE_PURCHASE_RATE,
        "fpa009_baseline_recovery_pct": FPA009_BASELINE_RECOVERY_PCT,
        "note": "購入率は上限帯で抑えない · 回収率100%未満とFPA009比悪化で減点",
    }


def describe_focus_throttle_search_space() -> dict[str, object]:
    """Stage 1 focus_throttle 探索空間メタデータ."""
    return {
        "version": FOCUS_THROTTLE_SEARCH_SPACE_VERSION,
        "objective": "maximize_focus_purchase_rate_under_fpa009_recovery",
        "study_mode": "focus_throttle",
        "roi_target_pct": ROI_TARGET_PCT,
        "min_purchase_rate_floor": MIN_PURCHASE_RATE_FLOOR,
        "focus_throttle_target_band": list(FOCUS_THROTTLE_TARGET_BAND),
        "focus_throttle_band_bonus": FOCUS_THROTTLE_BAND_BONUS,
        "fpa009_baseline_purchase_rate": FPA009_BASELINE_PURCHASE_RATE["focus"],
        "fpa009_baseline_recovery_pct": FPA009_BASELINE_RECOVERY_PCT["focus"],
        "note": "集中のみ探索 · 標準・守備は FPA009 baseline 固定 · 上限帯ペナルティなし",
    }


def describe_standard_uplift_search_space() -> dict[str, object]:
    """Stage 2 standard_uplift 探索空間メタデータ."""
    return {
        "version": STANDARD_UPLIFT_SEARCH_SPACE_VERSION,
        "objective": "maximize_standard_purchase_rate_under_pr_margin",
        "study_mode": "standard_uplift",
        "roi_target_pct": ROI_TARGET_PCT,
        "min_purchase_rate_floor": MIN_PURCHASE_RATE_FLOOR,
        "standard_uplift_pr_margin": STANDARD_UPLIFT_PR_MARGIN,
        "standard_knob_bounds": {
            "min_eri_delta": list(STANDARD_UPLIFT_MIN_ERI_DELTA_RANGE),
            "max_tickets_total": list(STANDARD_UPLIFT_MAX_TICKETS_CHOICES),
            "ev_threshold_relief": list(STANDARD_UPLIFT_EV_THRESHOLD_RELIEF_CHOICES),
            "gate_min_ticket_count": [1, 2],
        },
        "fpa009_baseline_purchase_rate": FPA009_BASELINE_PURCHASE_RATE,
        "fpa009_baseline_recovery_pct": FPA009_BASELINE_RECOVERY_PCT,
        "note": (
            "標準のみ探索 · 集中は Stage 1 固定 · 守備は FPA009 baseline 固定 · "
            "v2: ERI/EV/点数探索を拡張 · margin 0.02→0.01 (v1 では success 0/20)"
        ),
    }


def standard_uplift_knobs_from_reeval_row(
    row: Mapping[str, object],
    *,
    fixed_focus_fallback: Mapping[str, object] | None = None,
) -> tuple[DeployStandardParticipation, FocusThrottleKnobs]:
    """Optuna 成果 JSON の trial 行から Stage 2 再評価用 knobs を復元する."""
    standard_raw = row.get("params") or row.get("standard")
    if isinstance(row.get("knobs"), dict):
        nested = cast(Mapping[str, object], row["knobs"])
        standard_raw = nested.get("standard") or standard_raw
        focus_raw = nested.get("fixed_focus")
    else:
        focus_raw = row.get("fixed_focus")
    if focus_raw is None and fixed_focus_fallback is not None:
        focus_raw = fixed_focus_fallback
    if not isinstance(standard_raw, dict):
        msg = "standard_uplift reeval: standard params が dict でない"
        raise ValueError(msg)
    if not isinstance(focus_raw, dict):
        msg = "standard_uplift reeval: fixed_focus が dict でない"
        raise ValueError(msg)
    standard = standard_participation_from_saved_dict(cast(Mapping[str, object], standard_raw))
    if standard is None:
        msg = "standard_uplift reeval: standard params の復元に失敗"
        raise ValueError(msg)
    fixed_focus = focus_throttle_knobs_from_dict(cast(Mapping[str, object], focus_raw))
    return standard, fixed_focus


def _collect_baseline_preset_metrics(
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    n_total_races: int,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    max_races_per_window: int = 0,
) -> dict[PresetKey, PresetParticipationMetrics]:
    """標準・守備の baseline 参戦率メトリクスを 1 回だけ収集する."""
    std_purchased = collect_baseline_standard_purchased(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    def_purchased = collect_baseline_defensive_purchased(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    return {
        "standard": PresetParticipationMetrics(
            preset_key="standard",
            purchase_rate=compute_purchase_rate(std_purchased, n_total_races),
            n_bets=len(std_purchased),
            n_races=int(std_purchased["race_id"].nunique()) if not std_purchased.empty else 0,
            recovery_rate_pct=recovery_rate_pct_from_purchased(std_purchased),
        ),
        "defensive": PresetParticipationMetrics(
            preset_key="defensive",
            purchase_rate=compute_purchase_rate(def_purchased, n_total_races),
            n_bets=len(def_purchased),
            n_races=int(def_purchased["race_id"].nunique()) if not def_purchased.empty else 0,
            recovery_rate_pct=recovery_rate_pct_from_purchased(def_purchased),
        ),
    }


def run_focus_throttle_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    study_name: str = OPTUNA_STUDY_NAME,
    max_races_per_window: int = 0,
    remediation_export_name: str = DEFAULT_FOCUS_THROTTLE_EXPORT,
) -> dict[str, Any]:
    """PG-8 Stage 1: 集中購入率抑制 Optuna を実行する."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )

    resolved_work = work_root or (output_root / "_work_pg8_stage1_focus")
    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=resolved_work,
    )
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    n_total_races = int(oof_df["race_id"].nunique()) if not oof_df.empty else PERFORMANCE_AUDIT_N_RACES
    if max_races_per_window > 0:
        n_total_races = min(n_total_races, max_races_per_window)

    baseline_partial = _collect_baseline_preset_metrics(
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    baseline_metrics: dict[PresetKey, PresetParticipationMetrics] = {
        "standard": baseline_partial["standard"],
        "focus": PresetParticipationMetrics(
            preset_key="focus",
            purchase_rate=FPA009_BASELINE_PURCHASE_RATE["focus"],
            n_bets=0,
            n_races=0,
            recovery_rate_pct=FPA009_BASELINE_RECOVERY_PCT["focus"],
        ),
        "defensive": baseline_partial["defensive"],
    }

    trial_summaries: list[dict[str, object]] = []

    def objective(trial: optuna.Trial) -> float:
        knobs = focus_throttle_knobs_from_trial(trial)
        metrics, score, success = evaluate_focus_throttle_knobs(
            knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_grouped=oof_grouped,
            n_total_races=n_total_races,
            focus_spec=focus_spec,
            baseline_metrics=baseline_metrics,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
        )
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "focus_throttle_success": success,
                "params": focus_throttle_knobs_to_dict(knobs),
                "per_preset_metrics": metrics_to_dict(metrics),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        direction="maximize",
        study_name=f"{study_name}_focus_throttle",
        sampler=sampler,
    )
    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_knobs = focus_throttle_knobs_from_trial(best_trial)
    best_metrics, best_score, best_success = evaluate_focus_throttle_knobs(
        best_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        n_total_races=n_total_races,
        focus_spec=focus_spec,
        baseline_metrics=baseline_metrics,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )

    success_trials = [row for row in trial_summaries if bool(row.get("focus_throttle_success"))]
    success_trials = sorted(success_trials, key=lambda r: float(r.get("score", 0.0)), reverse=True)

    remediation_export_path = output_root / remediation_export_name
    if base_remediation is not None and focus_spec is not None:
        pg8_cfg = knobs_to_focus_remediation_config(
            best_knobs,
            base=base_remediation,
            focus_spec=focus_spec,
        )
        save_deploy_remediation_config(remediation_export_path, pg8_cfg)

    focus_metrics = best_metrics["focus"]
    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "milp_focus_throttle_optuna",
        "study_mode": "focus_throttle",
        "search_space": describe_focus_throttle_search_space(),
        "oof_path": str(oof_path),
        "remediation_config_path": str(remediation_config_path),
        "n_total_races": n_total_races,
        "max_races_per_window": max_races_per_window,
        "n_trials": n_trials,
        "seed": seed,
        "study_name": f"{study_name}_focus_throttle",
        "baseline_standard_defensive_metrics": metrics_to_dict(
            {"standard": baseline_metrics["standard"], "defensive": baseline_metrics["defensive"]}
        ),
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "focus_throttle_success": best_success,
            "knobs": focus_throttle_knobs_to_dict(best_knobs),
            "per_preset_metrics": metrics_to_dict(best_metrics),
        },
        "focus_vs_fpa009": {
            "fpa009_purchase_rate": FPA009_BASELINE_PURCHASE_RATE["focus"],
            "pg8_purchase_rate": focus_metrics.purchase_rate,
            "purchase_rate_delta": focus_metrics.purchase_rate - FPA009_BASELINE_PURCHASE_RATE["focus"],
            "fpa009_recovery_rate_pct": FPA009_BASELINE_RECOVERY_PCT["focus"],
            "pg8_recovery_rate_pct": focus_metrics.recovery_rate_pct,
            "recovery_rate_delta": (
                (focus_metrics.recovery_rate_pct or 0.0) - FPA009_BASELINE_RECOVERY_PCT["focus"]
                if focus_metrics.recovery_rate_pct is not None
                else None
            ),
        },
        "plateau": plateau,
        "per_preset_metrics": metrics_to_dict(best_metrics),
        "success_trial_count": len(success_trials),
        "success_trials_top10": success_trials[:10],
        "trial_summaries": trial_summaries,
        "remediation_export_path": str(remediation_export_path) if remediation_export_path.is_file() else None,
    }
    output_root.mkdir(parents=True, exist_ok=True)
    json_path = output_root / "stage1_deploy_preset_participation_alignment.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "focus_throttle_optuna_complete",
        json_path=str(json_path),
        best_score=best_score,
        focus_throttle_success=best_success,
    )
    artifact["json_path"] = str(json_path)
    return artifact


def run_standard_uplift_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    study_name: str = OPTUNA_STUDY_NAME,
    max_races_per_window: int = 0,
    fixed_focus_config_path: Path | None = None,
    remediation_export_name: str = DEFAULT_STANDARD_UPLIFT_EXPORT,
) -> dict[str, Any]:
    """PG-8 Stage 2: 標準購入率引上げ Optuna を実行する (集中は Stage 1 固定)."""
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )

    resolved_focus_path = fixed_focus_config_path or (output_root / DEFAULT_FOCUS_THROTTLE_EXPORT)
    if not resolved_focus_path.is_file():
        msg = f"Stage 1 focus remediation が無い: {resolved_focus_path}"
        raise FileNotFoundError(msg)
    fixed_focus = focus_throttle_knobs_from_remediation_config(resolved_focus_path)

    resolved_work = work_root or (output_root / "_work_pg8_stage2_standard")
    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=resolved_work,
    )
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    n_total_races = int(oof_df["race_id"].nunique()) if not oof_df.empty else PERFORMANCE_AUDIT_N_RACES
    if max_races_per_window > 0:
        n_total_races = min(n_total_races, max_races_per_window)

    baseline_partial = _collect_baseline_preset_metrics(
        eval_paths=eval_paths,
        supplements=supplements,
        n_total_races=n_total_races,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    baseline_defensive = baseline_partial["defensive"]

    trial_summaries: list[dict[str, object]] = []

    def objective(trial: optuna.Trial) -> float:
        standard = standard_uplift_knobs_from_trial(trial)
        metrics, score, success = evaluate_standard_uplift_knobs(
            standard,
            fixed_focus,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_grouped=oof_grouped,
            n_total_races=n_total_races,
            focus_spec=focus_spec,
            baseline_defensive=baseline_defensive,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
        )
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "standard_uplift_success": success,
                "params": standard_participation_to_dict(standard),
                "fixed_focus": focus_throttle_knobs_to_dict(fixed_focus),
                "per_preset_metrics": metrics_to_dict(metrics),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        direction="maximize",
        study_name=f"{study_name}_standard_uplift",
        sampler=sampler,
    )
    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_standard = standard_uplift_knobs_from_trial(best_trial)
    best_metrics, best_score, best_success = evaluate_standard_uplift_knobs(
        best_standard,
        fixed_focus,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        n_total_races=n_total_races,
        focus_spec=focus_spec,
        baseline_defensive=baseline_defensive,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )

    success_trials = [row for row in trial_summaries if bool(row.get("standard_uplift_success"))]
    success_trials = sorted(success_trials, key=lambda r: float(r.get("score", 0.0)), reverse=True)

    remediation_export_path = output_root / remediation_export_name
    if base_remediation is not None and focus_spec is not None:
        pg8_cfg = knobs_to_standard_uplift_remediation_config(
            best_standard,
            fixed_focus,
            base=base_remediation,
            focus_spec=focus_spec,
        )
        save_deploy_remediation_config(remediation_export_path, pg8_cfg)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "milp_standard_uplift_optuna",
        "study_mode": "standard_uplift",
        "search_space": describe_standard_uplift_search_space(),
        "fixed_focus_config_path": str(resolved_focus_path),
        "oof_path": str(oof_path),
        "remediation_config_path": str(remediation_config_path),
        "n_total_races": n_total_races,
        "max_races_per_window": max_races_per_window,
        "n_trials": n_trials,
        "seed": seed,
        "study_name": f"{study_name}_standard_uplift",
        "baseline_defensive_metrics": metrics_to_dict({"defensive": baseline_defensive}),
        "fixed_focus_knobs": focus_throttle_knobs_to_dict(fixed_focus),
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "standard_uplift_success": best_success,
            "knobs": {
                "standard": standard_participation_to_dict(best_standard),
                "fixed_focus": focus_throttle_knobs_to_dict(fixed_focus),
            },
            "per_preset_metrics": metrics_to_dict(best_metrics),
        },
        "g_pr_order": standard_uplift_success(best_metrics),
        "plateau": plateau,
        "per_preset_metrics": metrics_to_dict(best_metrics),
        "success_trial_count": len(success_trials),
        "success_trials_top10": success_trials[:10],
        "trial_summaries": trial_summaries,
        "remediation_export_path": str(remediation_export_path) if remediation_export_path.is_file() else None,
    }
    output_root.mkdir(parents=True, exist_ok=True)
    json_path = output_root / "stage1_deploy_preset_participation_alignment.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "standard_uplift_optuna_complete",
        json_path=str(json_path),
        best_score=best_score,
        standard_uplift_success=best_success,
    )
    artifact["json_path"] = str(json_path)
    return artifact


def run_participation_alignment_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    work_root: Path | None = None,
    n_trials: int = DEFAULT_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    study_name: str = OPTUNA_STUDY_NAME,
    max_races_per_window: int = 0,
    study_mode: StudyMode = "full",
) -> dict[str, Any]:
    """PG-8: 3 系 MILP 参戦率 Optuna を実行する."""
    if study_mode == "focus_throttle":
        return run_focus_throttle_optuna(
            oof_path=oof_path,
            remediation_config_path=remediation_config_path,
            params_toml=params_toml,
            output_root=output_root,
            work_root=work_root,
            n_trials=n_trials,
            seed=seed,
            study_name=study_name,
            max_races_per_window=max_races_per_window,
        )
    if study_mode == "standard_uplift":
        return run_standard_uplift_optuna(
            oof_path=oof_path,
            remediation_config_path=remediation_config_path,
            params_toml=params_toml,
            output_root=output_root,
            work_root=work_root,
            n_trials=n_trials,
            seed=seed,
            study_name=study_name,
            max_races_per_window=max_races_per_window,
        )

    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )

    resolved_work = work_root or (output_root / "_work_pg8")
    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=resolved_work,
    )
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    n_total_races = int(oof_df["race_id"].nunique()) if not oof_df.empty else PERFORMANCE_AUDIT_N_RACES
    if max_races_per_window > 0:
        n_total_races = min(n_total_races, max_races_per_window)

    trial_summaries: list[dict[str, object]] = []

    def objective(trial: optuna.Trial) -> float:
        knobs = participation_knobs_from_trial(trial)
        metrics, score, tier = evaluate_participation_knobs(
            knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_grouped=oof_grouped,
            n_total_races=n_total_races,
            focus_spec=focus_spec,
            params_toml=params_toml,
            max_races_per_window=max_races_per_window,
        )
        trial_summaries.append(
            {
                "trial": trial.number,
                "score": score,
                "tier": tier,
                "params": trial_knobs_to_dict(knobs),
                "per_preset_metrics": metrics_to_dict(metrics),
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(direction="maximize", study_name=study_name, sampler=sampler)
    study.optimize(objective, n_trials=n_trials)

    plateau = _summarize_optuna_plateau(study)
    best_trial = study.best_trial
    best_knobs = participation_knobs_from_trial(best_trial)
    best_metrics, best_score, best_tier = evaluate_participation_knobs(
        best_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        n_total_races=n_total_races,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )

    tier_groups: dict[str, list[dict[str, object]]] = {t: [] for t in ("S", "A", "B", "—")}
    for row in trial_summaries:
        tier_key = str(row.get("tier", "—"))
        if tier_key in tier_groups:
            tier_groups[tier_key].append(row)
    for tier_key in tier_groups:
        tier_groups[tier_key] = sorted(tier_groups[tier_key], key=lambda r: float(r.get("score", 0.0)), reverse=True)

    remediation_export_path = output_root / "deploy_remediation_config_pg8.json"
    if base_remediation is not None and focus_spec is not None:
        pg8_cfg = knobs_to_remediation_config(
            best_knobs,
            base=base_remediation,
            focus_spec=focus_spec,
        )
        save_deploy_remediation_config(remediation_export_path, pg8_cfg)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "milp_participation_alignment_optuna",
        "study_mode": "full",
        "search_space": describe_search_space(),
        "oof_path": str(oof_path),
        "remediation_config_path": str(remediation_config_path),
        "n_total_races": n_total_races,
        "max_races_per_window": max_races_per_window,
        "n_trials": n_trials,
        "seed": seed,
        "study_name": study_name,
        "best_trial": {
            "number": best_trial.number,
            "score": best_score,
            "tier": best_tier,
            "knobs": trial_knobs_to_dict(best_knobs),
            "per_preset_metrics": metrics_to_dict(best_metrics),
        },
        "plateau": plateau,
        "per_preset_metrics": metrics_to_dict(best_metrics),
        "tier_summary": {tier: {"count": len(rows), "top_trials": rows[:10]} for tier, rows in tier_groups.items()},
        "trial_summaries": trial_summaries,
        "remediation_export_path": str(remediation_export_path) if remediation_export_path.is_file() else None,
    }
    output_root.mkdir(parents=True, exist_ok=True)
    json_path = output_root / "stage1_deploy_preset_participation_alignment.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "participation_alignment_optuna_complete",
        json_path=str(json_path),
        best_score=best_score,
        best_tier=best_tier,
    )
    artifact["json_path"] = str(json_path)
    return artifact
