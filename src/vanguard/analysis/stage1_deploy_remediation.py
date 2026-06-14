"""deploy Stage1 校正後の joint 是正 (集中再最適化 · 守備 diff · 監査連携)."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    load_performance_audit_oof,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u4_focus_design_v31 import (
    FOCUS_V0_SPECS,
    RACE_BUDGET_JPY,
    FocusConcentrationSpec,
    WidePolicy,
    _evaluate_focus_candidate,
    _gamble_spec,
    _portfolio_summary,
    _summarize_optuna_plateau,
    focus_spec_from_params,
    simulate_focus_from_gamble_purchased,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import ExperimentPresetRunSpec
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames
from vanguard.analysis.u4_production_lineup_audit import _defensive_audit_spec

logger = structlog.get_logger()

DEFAULT_CALIBRATED_V2_OOF = Path(
    "artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v2_for_audit.csv"
)
DEFAULT_CALIBRATED_V3_OOF = Path(
    "artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv"
)
DEFAULT_CALIBRATED_V1_OOF = Path(
    "artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_for_audit.csv"
)
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_remediation")
DEFAULT_FPA010_REMEDIATION_CONFIG = DEFAULT_OUTPUT_ROOT / "deploy_remediation_config_fpa010.json"
EVAL_WINDOW_KEY = "performance_audit"

TARGET_ROI_PCT = 100.0
MIN_PURCHASE_RATE_FLOOR = 0.10
TUNE_TEST_START = "2025-01-01"
TUNE_TEST_END = "2025-12-31"
SEALED_TEST_START = "2026-01-01"
SEALED_TEST_END = "2026-06-07"

DEFAULT_MIN_ERI_EXTRA_GRID: tuple[float, ...] = (
    -0.02,
    0.0,
    0.02,
    0.04,
    0.06,
    0.08,
    0.10,
    0.12,
    0.14,
    0.16,
)

DEFAULT_MIN_ERI_CACHE_GRID: tuple[float, ...] = (
    0.06,
    0.08,
    0.10,
    0.12,
    0.14,
    0.16,
    0.18,
    0.20,
    0.22,
    0.24,
    0.26,
    0.28,
    0.30,
    0.32,
    0.34,
)
DEFAULT_OPTUNA_TRIALS = 120
DEFAULT_OPTUNA_SEED = 42
FocusSearchMode = Literal["optuna", "grid"]
BetTypeProfile = Literal[
    "default",
    "win_heavy",
    "exacta_only",
    "no_trio",
    "show_heavy",
    "wide_heavy",
    "all_adopt",
]

DEPLOY_OPTUNA_STUDY_NAME = "deploy_focus_remediation_v4"
_EV_THRESHOLD_FIELDS: tuple[str, ...] = (
    "ev_threshold_win",
    "ev_threshold_show",
    "ev_threshold_wide",
    "ev_threshold_frame_quinella",
    "ev_threshold_quinella",
    "ev_threshold_exacta",
    "ev_threshold_trio",
    "ev_threshold_trifecta",
)
_BET_TYPE_PROFILE_UPDATES: dict[BetTypeProfile, dict[str, float | int]] = {
    "default": {},
    "win_heavy": {
        "w_win": 0.7,
        "w_exacta": 0.2,
        "w_wide": 0.1,
        "w_trio": 0.0,
        "w_trifecta": 0.0,
        "single_race_max_tickets_per_bet_type": 2,
    },
    "exacta_only": {
        "w_win": 0.35,
        "w_exacta": 0.55,
        "w_wide": 0.1,
        "w_trio": 0.0,
        "w_trifecta": 0.0,
    },
    "no_trio": {
        "w_trio": 0.0,
        "w_trifecta": 0.0,
    },
    # PG-9: 券種自由探索 — 三連系以外をすべて MILP 配分候補に載せる
    "show_heavy": {
        "w_show": 0.45,
        "w_wide": 0.25,
        "w_win": 0.15,
        "w_quinella": 0.08,
        "w_exacta": 0.08,
        "w_frame_quinella": 0.05,
        "w_trio": 0.0,
        "w_trifecta": 0.0,
    },
    "wide_heavy": {
        "w_wide": 0.45,
        "w_show": 0.25,
        "w_win": 0.1,
        "w_quinella": 0.1,
        "w_exacta": 0.1,
        "w_trio": 0.0,
        "w_trifecta": 0.0,
    },
    "all_adopt": {
        "w_show": 0.22,
        "w_wide": 0.18,
        "w_win": 0.15,
        "w_quinella": 0.12,
        "w_exacta": 0.12,
        "w_frame_quinella": 0.08,
        "w_trio": 0.08,
        "w_trifecta": 0.05,
    },
}
DEPLOY_OPTUNA_MIN_EV_PCTILE_MAX = 0.85
DEPLOY_OPTUNA_MIN_PROXY_PCTILE_MAX = 0.85
DEPLOY_OPTUNA_MAX_TICKETS_PER_RACE_MAX = 8
DEPLOY_OPTUNA_EXACTA_MAX = 6

DEPLOY_FOCUS_EXTRA_SPECS: tuple[FocusConcentrationSpec, ...] = (
    focus_spec_from_params(
        key="deploy_focus_strict_a",
        label="Deploy Strict A",
        min_quality_pctile_keep=0.35,
        max_tickets_per_race=4,
        max_tickets_per_anchor_group=1,
        wide_policy="exclude",
        wide_max=0,
        exacta_max=2,
        cut_correlated_in_anchor=True,
    ),
    focus_spec_from_params(
        key="deploy_focus_strict_b",
        label="Deploy Strict B",
        min_quality_pctile_keep=0.45,
        max_tickets_per_race=3,
        max_tickets_per_anchor_group=1,
        wide_policy="exclude",
        wide_max=0,
        exacta_max=1,
        cut_correlated_in_anchor=True,
    ),
    focus_spec_from_params(
        key="deploy_focus_strict_c",
        label="Deploy Strict C",
        min_quality_pctile_keep=0.55,
        max_tickets_per_race=2,
        max_tickets_per_anchor_group=1,
        wide_policy="exclude",
        wide_max=0,
        exacta_max=1,
        cut_correlated_in_anchor=True,
    ),
    focus_spec_from_params(
        key="deploy_focus_strict_d",
        label="Deploy Strict D",
        min_quality_pctile_keep=0.65,
        max_tickets_per_race=2,
        max_tickets_per_anchor_group=1,
        wide_policy="exclude",
        wide_max=0,
        exacta_max=1,
        cut_correlated_in_anchor=True,
    ),
    focus_spec_from_params(
        key="deploy_focus_strict_e",
        label="Deploy Strict E",
        min_quality_pctile_keep=0.75,
        max_tickets_per_race=1,
        max_tickets_per_anchor_group=1,
        wide_policy="exclude",
        wide_max=0,
        exacta_max=1,
        cut_correlated_in_anchor=True,
    ),
)


@dataclass(frozen=True, slots=True)
class DeployRaceGateParams:
    """勝負 MILP 前のレース単位ゲート (探索対象)."""

    min_total_expected_profit_jpy: int = 0
    gate_min_profit_p10_jpy: float = -1_000_000.0
    gate_max_concentration_share: float = 1.0
    gate_min_ticket_count: int = 1
    min_distinct_horses: int = 1


@dataclass(frozen=True, slots=True)
class DeployPortfolioLevers:
    """勝負 MILP の予算 · 券種 · EV 閾値レバー (探索対象)."""

    normalize_budget_jpy: int = RACE_BUDGET_JPY
    single_race_max_tickets_total: int = 6
    ev_threshold_bump: float = 0.0
    bet_type_profile: BetTypeProfile = "default"


@dataclass(frozen=True, slots=True)
class DeployTicketGateParams:
    """MILP 前の券種オッズ帯 · 月次停止ゲート (FPA010)."""

    excluded_odds_bands: tuple[str, ...] = ()
    halt_months: tuple[int, ...] = ()


FPA010_Q3_TICKET_GATES = DeployTicketGateParams(
    excluded_odds_bands=("10〜20",),
    halt_months=(8, 9),
)


@dataclass(frozen=True, slots=True)
class GambleSnapshot:
    """勝負 MILP 結果のキャッシュ (Optuna trial 再利用用)."""

    min_eri_extra: float
    race_gates: DeployRaceGateParams
    portfolio_levers: DeployPortfolioLevers
    purchased: pd.DataFrame
    summary: dict[str, object]


@dataclass(frozen=True, slots=True)
class DeployStandardParticipation:
    """標準スロット向け MILP 参戦率レバー (PG-8)."""

    min_eri_delta: float = 0.0
    max_tickets_total: int = 10
    ev_threshold_relief: float = 0.0
    gate_min_ticket_count: int = 1


@dataclass(frozen=True, slots=True)
class DeployDefensiveParticipation:
    """守備スロット向け MILP 参戦率レバー (PG-8)."""

    min_expected_return_index: float = 1.06
    max_tickets_total: int = 3
    min_odds_wide: float = 4.0


@dataclass(frozen=True, slots=True)
class DeployFocusRemediation:
    """集中スロット向け deploy 是正."""

    focus_spec: FocusConcentrationSpec
    gamble_min_eri_extra: float = 0.0
    race_gates: DeployRaceGateParams | None = None
    portfolio_levers: DeployPortfolioLevers | None = None
    ticket_gates: DeployTicketGateParams | None = None


@dataclass(frozen=True, slots=True)
class DeployRemediationConfig:
    """deploy Stage1 校正後の U4 監査是正設定."""

    focus: DeployFocusRemediation | None = None
    standard: DeployStandardParticipation | None = None
    defensive: DeployDefensiveParticipation | None = None
    calibrated_oof_path: Path = DEFAULT_CALIBRATED_V2_OOF
    generated_at: str | None = None
    notes: str | None = None


def standard_participation_to_dict(knobs: DeployStandardParticipation) -> dict[str, object]:
    """DeployStandardParticipation を JSON 保存可能な dict に変換する."""
    return {
        "min_eri_delta": knobs.min_eri_delta,
        "max_tickets_total": knobs.max_tickets_total,
        "ev_threshold_relief": knobs.ev_threshold_relief,
        "gate_min_ticket_count": knobs.gate_min_ticket_count,
    }


def standard_participation_from_saved_dict(data: Mapping[str, object] | None) -> DeployStandardParticipation | None:
    """保存済み dict から DeployStandardParticipation を復元する."""
    if not data:
        return None
    return DeployStandardParticipation(
        min_eri_delta=as_float(data.get("min_eri_delta")) or 0.0,
        max_tickets_total=as_int(data.get("max_tickets_total")) or 10,
        ev_threshold_relief=as_float(data.get("ev_threshold_relief")) or 0.0,
        gate_min_ticket_count=as_int(data.get("gate_min_ticket_count")) or 1,
    )


def defensive_participation_to_dict(knobs: DeployDefensiveParticipation) -> dict[str, object]:
    """DeployDefensiveParticipation を JSON 保存可能な dict に変換する."""
    return {
        "min_expected_return_index": knobs.min_expected_return_index,
        "max_tickets_total": knobs.max_tickets_total,
        "min_odds_wide": knobs.min_odds_wide,
    }


def defensive_participation_from_saved_dict(data: Mapping[str, object] | None) -> DeployDefensiveParticipation | None:
    """保存済み dict から DeployDefensiveParticipation を復元する."""
    if not data:
        return None
    return DeployDefensiveParticipation(
        min_expected_return_index=as_float(data.get("min_expected_return_index")) or 1.06,
        max_tickets_total=as_int(data.get("max_tickets_total")) or 3,
        min_odds_wide=as_float(data.get("min_odds_wide")) or 4.0,
    )


def race_gate_params_to_dict(gates: DeployRaceGateParams) -> dict[str, object]:
    """DeployRaceGateParams を JSON 保存可能な dict に変換する."""
    return {
        "min_total_expected_profit_jpy": gates.min_total_expected_profit_jpy,
        "gate_min_profit_p10_jpy": gates.gate_min_profit_p10_jpy,
        "gate_max_concentration_share": gates.gate_max_concentration_share,
        "gate_min_ticket_count": gates.gate_min_ticket_count,
        "min_distinct_horses": gates.min_distinct_horses,
    }


def race_gate_params_from_saved_dict(data: Mapping[str, object] | None) -> DeployRaceGateParams | None:
    """保存済み dict から DeployRaceGateParams を復元する."""
    if not data:
        return None
    return DeployRaceGateParams(
        min_total_expected_profit_jpy=as_int(data.get("min_total_expected_profit_jpy")) or 0,
        gate_min_profit_p10_jpy=as_float(data.get("gate_min_profit_p10_jpy")) or -1_000_000.0,
        gate_max_concentration_share=as_float(data.get("gate_max_concentration_share")) or 1.0,
        gate_min_ticket_count=as_int(data.get("gate_min_ticket_count")) or 1,
        min_distinct_horses=as_int(data.get("min_distinct_horses")) or 1,
    )


def _saved_dict_mapping(value: object) -> Mapping[str, object] | None:
    """JSON 由来の object を Mapping[str, object] に狭める."""
    if isinstance(value, dict):
        return cast(Mapping[str, object], value)
    return None


def portfolio_levers_to_dict(levers: DeployPortfolioLevers) -> dict[str, object]:
    """DeployPortfolioLevers を JSON 保存可能な dict に変換する."""
    return {
        "normalize_budget_jpy": levers.normalize_budget_jpy,
        "single_race_max_tickets_total": levers.single_race_max_tickets_total,
        "ev_threshold_bump": levers.ev_threshold_bump,
        "bet_type_profile": levers.bet_type_profile,
    }


def ticket_gate_params_to_dict(gates: DeployTicketGateParams) -> dict[str, object]:
    """DeployTicketGateParams を JSON 保存可能な dict に変換する."""
    return {
        "excluded_odds_bands": list(gates.excluded_odds_bands),
        "halt_months": list(gates.halt_months),
    }


def ticket_gate_params_from_saved_dict(data: Mapping[str, object] | None) -> DeployTicketGateParams | None:
    """保存済み dict から DeployTicketGateParams を復元する."""
    if not data:
        return None
    bands_raw = data.get("excluded_odds_bands")
    months_raw = data.get("halt_months")
    bands = tuple(str(v) for v in bands_raw) if isinstance(bands_raw, list) else ()
    months = tuple(as_int(v) for v in months_raw) if isinstance(months_raw, list) else ()
    if not bands and not months:
        return None
    return DeployTicketGateParams(excluded_odds_bands=bands, halt_months=months)


def portfolio_levers_from_saved_dict(data: Mapping[str, object] | None) -> DeployPortfolioLevers | None:
    """保存済み dict から DeployPortfolioLevers を復元する."""
    if not data:
        return None
    profile_raw = str(data.get("bet_type_profile", "default"))
    profile = cast(BetTypeProfile, profile_raw if profile_raw in _BET_TYPE_PROFILE_UPDATES else "default")
    return DeployPortfolioLevers(
        normalize_budget_jpy=as_int(data.get("normalize_budget_jpy")) or RACE_BUDGET_JPY,
        single_race_max_tickets_total=as_int(data.get("single_race_max_tickets_total")) or 6,
        ev_threshold_bump=as_float(data.get("ev_threshold_bump")) or 0.0,
        bet_type_profile=profile,
    )


def apply_portfolio_levers_to_params(params: PortfolioParams, levers: DeployPortfolioLevers) -> PortfolioParams:
    """DeployPortfolioLevers を PortfolioParams に反映する."""
    updates: dict[str, object] = {
        "single_race_max_tickets_total": levers.single_race_max_tickets_total,
    }
    if levers.ev_threshold_bump:
        for field in _EV_THRESHOLD_FIELDS:
            updates[field] = float(getattr(params, field)) + levers.ev_threshold_bump
    updates.update(_BET_TYPE_PROFILE_UPDATES.get(levers.bet_type_profile, {}))
    return params.model_copy(update=updates)


def focus_spec_to_dict(spec: FocusConcentrationSpec) -> dict[str, object]:
    """FocusConcentrationSpec を JSON 保存可能な dict に変換する."""
    return {
        "key": spec.key,
        "label": spec.label,
        "max_tickets_per_race": spec.max_tickets_per_race,
        "max_per_bet_type": spec.max_per_bet_type,
        "min_ev_pctile_keep": spec.min_ev_pctile_keep,
        "min_proxy_rank_pctile_keep": spec.min_proxy_rank_pctile_keep,
        "wide_policy": spec.wide_policy,
        "max_tickets_per_anchor_group": spec.max_tickets_per_anchor_group,
        "cut_correlated_in_anchor": spec.cut_correlated_in_anchor,
    }


def focus_spec_from_saved_dict(data: Mapping[str, object]) -> FocusConcentrationSpec:
    """保存済み dict から FocusConcentrationSpec を復元する."""
    max_per = data.get("max_per_bet_type")
    max_per_bet_type = dict(max_per) if isinstance(max_per, dict) else None
    return FocusConcentrationSpec(
        key=str(data.get("key", "deploy_focus_restored")),
        label=str(data.get("label", "Deploy Focus Restored")),
        max_tickets_per_race=as_int(data.get("max_tickets_per_race")),
        max_per_bet_type=max_per_bet_type,
        min_ev_pctile_keep=as_float(data.get("min_ev_pctile_keep")) or 0.0,
        min_proxy_rank_pctile_keep=as_float(data.get("min_proxy_rank_pctile_keep")) or 0.0,
        wide_policy=cast(WidePolicy, str(data.get("wide_policy", "exclude"))),
        max_tickets_per_anchor_group=as_int(data.get("max_tickets_per_anchor_group")) or 1,
        cut_correlated_in_anchor=bool(data.get("cut_correlated_in_anchor", True)),
    )


def deploy_remediation_to_dict(cfg: DeployRemediationConfig) -> dict[str, object]:
    """DeployRemediationConfig を dict に変換する."""
    focus_payload: dict[str, object] | None = None
    if cfg.focus is not None:
        focus_payload = {
            "gamble_min_eri_extra": cfg.focus.gamble_min_eri_extra,
            "focus_spec": focus_spec_to_dict(cfg.focus.focus_spec),
        }
        if cfg.focus.race_gates is not None:
            focus_payload["race_gates"] = race_gate_params_to_dict(cfg.focus.race_gates)
        if cfg.focus.portfolio_levers is not None:
            focus_payload["portfolio_levers"] = portfolio_levers_to_dict(cfg.focus.portfolio_levers)
        if cfg.focus.ticket_gates is not None:
            focus_payload["ticket_gates"] = ticket_gate_params_to_dict(cfg.focus.ticket_gates)
    standard_payload: dict[str, object] | None = None
    if cfg.standard is not None:
        standard_payload = standard_participation_to_dict(cfg.standard)
    defensive_payload: dict[str, object] | None = None
    if cfg.defensive is not None:
        defensive_payload = defensive_participation_to_dict(cfg.defensive)
    return {
        "generated_at": cfg.generated_at or datetime.now(tz=UTC).isoformat(),
        "calibrated_oof_path": str(cfg.calibrated_oof_path),
        "focus": focus_payload,
        "standard": standard_payload,
        "defensive": defensive_payload,
        "notes": cfg.notes,
    }


def load_deploy_remediation_config(path: Path) -> DeployRemediationConfig:
    """JSON から DeployRemediationConfig を読み込む."""
    if not path.is_file():
        msg = f"是正設定 JSON が無い: {path}"
        raise FileNotFoundError(msg)
    raw = json.loads(path.read_text(encoding="utf-8"))
    focus_raw = raw.get("focus")
    focus: DeployFocusRemediation | None = None
    if isinstance(focus_raw, dict):
        spec_raw = focus_raw.get("focus_spec")
        if isinstance(spec_raw, dict):
            race_gates = race_gate_params_from_saved_dict(
                focus_raw.get("race_gates") if isinstance(focus_raw.get("race_gates"), dict) else None
            )
            portfolio_levers = portfolio_levers_from_saved_dict(
                focus_raw.get("portfolio_levers") if isinstance(focus_raw.get("portfolio_levers"), dict) else None
            )
            ticket_gates = ticket_gate_params_from_saved_dict(
                focus_raw.get("ticket_gates") if isinstance(focus_raw.get("ticket_gates"), dict) else None
            )
            focus = DeployFocusRemediation(
                focus_spec=focus_spec_from_saved_dict(spec_raw),
                gamble_min_eri_extra=as_float(focus_raw.get("gamble_min_eri_extra")) or 0.0,
                race_gates=race_gates,
                portfolio_levers=portfolio_levers,
                ticket_gates=ticket_gates,
            )
    standard = standard_participation_from_saved_dict(
        raw.get("standard") if isinstance(raw.get("standard"), dict) else None
    )
    defensive = defensive_participation_from_saved_dict(
        raw.get("defensive") if isinstance(raw.get("defensive"), dict) else None
    )
    return DeployRemediationConfig(
        focus=focus,
        standard=standard,
        defensive=defensive,
        calibrated_oof_path=Path(str(raw.get("calibrated_oof_path", DEFAULT_CALIBRATED_V2_OOF))),
        generated_at=str(raw.get("generated_at")) if raw.get("generated_at") else None,
        notes=str(raw.get("notes")) if raw.get("notes") else None,
    )


def save_deploy_remediation_config(path: Path, cfg: DeployRemediationConfig) -> Path:
    """DeployRemediationConfig を JSON に保存する."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(deploy_remediation_to_dict(cfg), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info("deploy_remediation_config_saved", path=str(path))
    return path


def gamble_spec_with_focus_gates(
    min_eri_extra: float,
    race_gates: DeployRaceGateParams | None = None,
    portfolio_levers: DeployPortfolioLevers | None = None,
) -> ExperimentPresetRunSpec:
    """勝負 spec に min_eri オフセット · レースゲート · ポートフォリオレバーを載せる."""
    base = _gamble_spec()
    extra_val = float(min_eri_extra)
    gates = race_gates or DeployRaceGateParams()
    levers = portfolio_levers or DeployPortfolioLevers()

    def _resolve(base_params: PortfolioParams) -> PortfolioParams:
        params = base.resolve_params(base_params)
        params = apply_portfolio_levers_to_params(params, levers)
        current = float(params.single_race_min_expected_return_index)
        return params.model_copy(
            update={
                "single_race_min_expected_return_index": round(current + extra_val, 3),
                "single_race_min_total_expected_profit_jpy": gates.min_total_expected_profit_jpy,
                "single_race_gate_min_profit_p10_jpy": gates.gate_min_profit_p10_jpy,
                "single_race_gate_max_concentration_share": gates.gate_max_concentration_share,
                "single_race_gate_min_ticket_count": gates.gate_min_ticket_count,
                "single_race_min_distinct_horses": gates.min_distinct_horses,
            },
        )

    return ExperimentPresetRunSpec(
        key=base.key,
        label=base.label,
        pro_race_tactic=base.pro_race_tactic,
        resolve_params=_resolve,
        candidate_tuning=base.candidate_tuning,
        enforce_tactic_gates=base.enforce_tactic_gates,
        scale_stakes_to_budget=base.scale_stakes_to_budget,
        force_milp=base.force_milp,
    )


def gamble_spec_with_min_eri_extra(extra: float) -> ExperimentPresetRunSpec:
    """勝負 spec に min_eri 追加オフセットを載せる."""
    return gamble_spec_with_focus_gates(extra, race_gates=None)


def apply_focus_remediation_to_gamble_purchased(
    gamble_purchased: pd.DataFrame,
    *,
    focus_spec: FocusConcentrationSpec,
    oof_grouped: Mapping[str, pd.DataFrame],
) -> pd.DataFrame:
    """勝負購入済み行に集中フィルタを適用する."""
    if gamble_purchased.empty or "race_id" not in gamble_purchased.columns:
        return gamble_purchased.iloc[0:0].copy()
    portfolio_df, _, _ = simulate_focus_from_gamble_purchased(
        gamble_purchased,
        focus_spec,
        oof_grouped=dict(oof_grouped),
    )
    return portfolio_df


def _prepare_audit_eval_paths(
    oof_path: Path,
    *,
    performance_test_start: str,
    performance_test_end: str,
    tmp_root: Path,
) -> tuple[dict[str, Path], dict[str, Path], dict[str, pd.DataFrame]]:
    """性能監査期間の eval window と settlement supplement を準備する."""
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=performance_test_start,
        performance_test_end=performance_test_end,
    )
    oof_df, _ = load_performance_audit_oof(cfg)
    eval_paths = write_eval_set_oof_window(oof_df, output_root=tmp_root, eval_key=EVAL_WINDOW_KEY)
    supplements = resolve_settlement_supplements(
        window_to_path=eval_paths,
        settlement_dir=tmp_root / "settlement_supplements",
        export_missing=True,
    )
    oof_grouped = {str(rid): grp for rid, grp in oof_df.groupby("race_id", observed=True)}
    return eval_paths, supplements, oof_grouped


def _collect_gamble_purchased(
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path,
    normalize_budget_jpy: int,
    min_eri_extra: float,
    race_gates: DeployRaceGateParams | None = None,
    portfolio_levers: DeployPortfolioLevers | None = None,
    ticket_gates: DeployTicketGateParams | None = None,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """勝負購入済み DataFrame を収集する."""
    base_params = load_params_from_toml(params_toml)
    levers = portfolio_levers or DeployPortfolioLevers(normalize_budget_jpy=normalize_budget_jpy)
    budget = levers.normalize_budget_jpy if portfolio_levers is not None else normalize_budget_jpy
    spec = gamble_spec_with_focus_gates(min_eri_extra, race_gates=race_gates, portfolio_levers=levers)
    excluded_odds = frozenset(ticket_gates.excluded_odds_bands) if ticket_gates is not None else None
    halt_months = frozenset(ticket_gates.halt_months) if ticket_gates is not None else None
    purchased, _, _ = collect_preset_audit_frames(
        spec=spec,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=budget,
        excluded_odds_bands=excluded_odds,
        halt_months=halt_months,
    )
    return purchased


def _collect_defensive_purchased(
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path,
    normalize_budget_jpy: int,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """守備購入済み DataFrame を収集する."""
    base_params = load_params_from_toml(params_toml)
    spec = _defensive_audit_spec()
    purchased, _, _ = collect_preset_audit_frames(
        spec=spec,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=normalize_budget_jpy,
    )
    return purchased


def _race_profit_table(purchased: pd.DataFrame) -> pd.DataFrame:
    """レース単位の profit / bet 集計表."""
    if purchased.empty or "race_id" not in purchased.columns:
        return pd.DataFrame(columns=["race_id", "profit", "bet", "n_bets"])
    grouped = purchased.groupby("race_id", observed=True)
    out = grouped.agg(
        profit=("profit", "sum"),
        bet=("bet_amount", "sum"),
        n_bets=("bet_amount", "count"),
    ).reset_index()
    if "race_date" in purchased.columns:
        dates = grouped["race_date"].first().reset_index(drop=True)
        out["race_date"] = dates
    return out


def _candidate_score(
    *,
    purchase_rate: float,
    roi_pct: float | None,
    sealed_roi_pct: float | None = None,
) -> tuple[float, float, float]:
    """回収率 100% 超 · 1 桁購入率回避 · 封印窓を順にソートキーとする."""
    roi = roi_pct if roi_pct is not None else -1.0
    sealed = sealed_roi_pct if sealed_roi_pct is not None else -1.0
    roi_pass = 1.0 if roi >= TARGET_ROI_PCT else 0.0
    sealed_pass = 1.0 if sealed >= TARGET_ROI_PCT else 0.0
    pr_factor = 1.0 if purchase_rate >= MIN_PURCHASE_RATE_FLOOR else purchase_rate / MIN_PURCHASE_RATE_FLOOR
    composite = roi * pr_factor + 0.15 * max(0.0, sealed)
    return (roi_pass, sealed_pass, composite)


def race_gates_from_deploy_optuna_trial(trial: object) -> DeployRaceGateParams:
    """deploy Optuna trial からレース単位ゲートを構築する."""
    import optuna

    t = cast(optuna.Trial, trial)
    return DeployRaceGateParams(
        min_total_expected_profit_jpy=int(
            t.suggest_categorical(
                "min_total_expected_profit_jpy",
                [0, 2500, 5000, 9375, 12500, 18750, 25000, 37500, 50000],
            )
        ),
        gate_min_profit_p10_jpy=float(
            t.suggest_categorical(
                "gate_min_profit_p10_jpy",
                [-1_000_000.0, -50_000.0, -10_000.0, 0.0, 5000.0, 10_000.0, 25_000.0],
            )
        ),
        gate_max_concentration_share=float(t.suggest_float("gate_max_concentration_share", 0.3, 0.85)),
        gate_min_ticket_count=int(t.suggest_int("gate_min_ticket_count", 1, 3)),
        min_distinct_horses=int(t.suggest_int("min_distinct_horses", 1, 4)),
    )


def portfolio_levers_from_deploy_optuna_trial(trial: object) -> DeployPortfolioLevers:
    """deploy Optuna trial からポートフォリオレバーを構築する."""
    import optuna

    t = cast(optuna.Trial, trial)
    profile_raw = t.suggest_categorical("bet_type_profile", ["default", "win_heavy", "exacta_only", "no_trio"])
    profile = cast(BetTypeProfile, profile_raw)
    return DeployPortfolioLevers(
        normalize_budget_jpy=int(t.suggest_categorical("normalize_budget_jpy", [2000, 2500, 3000])),
        single_race_max_tickets_total=int(t.suggest_categorical("single_race_max_tickets_total", [3, 4, 5, 6])),
        ev_threshold_bump=float(t.suggest_categorical("ev_threshold_bump", [0.0, 0.02, 0.04, 0.06, 0.08, 0.10])),
        bet_type_profile=profile,
    )


def _gamble_snapshot_cache_key(
    min_eri_extra: float,
    race_gates: DeployRaceGateParams,
    portfolio_levers: DeployPortfolioLevers,
) -> tuple[object, ...]:
    return (
        float(min_eri_extra),
        race_gates.min_total_expected_profit_jpy,
        race_gates.gate_min_profit_p10_jpy,
        race_gates.gate_max_concentration_share,
        race_gates.gate_min_ticket_count,
        race_gates.min_distinct_horses,
        portfolio_levers.normalize_budget_jpy,
        portfolio_levers.single_race_max_tickets_total,
        portfolio_levers.ev_threshold_bump,
        portfolio_levers.bet_type_profile,
    )


@dataclass
class _GambleSnapshotCache:
    """(min_eri, race_gates) ごとに勝負 MILP を遅延キャッシュする."""

    eval_paths: dict[str, Path]
    supplements: dict[str, Path]
    params_toml: Path
    normalize_budget_jpy: int
    n_oof_races: int
    max_races_per_window: int = 0
    _cache: dict[tuple[object, ...], GambleSnapshot] | None = None

    def __post_init__(self) -> None:
        if self._cache is None:
            self._cache = {}

    def get(
        self,
        min_eri_extra: float,
        race_gates: DeployRaceGateParams,
        portfolio_levers: DeployPortfolioLevers | None = None,
    ) -> GambleSnapshot:
        levers = portfolio_levers or DeployPortfolioLevers(normalize_budget_jpy=self.normalize_budget_jpy)
        key = _gamble_snapshot_cache_key(min_eri_extra, race_gates, levers)
        cache = self._cache
        assert cache is not None
        if key not in cache:
            purchased = _collect_gamble_purchased(
                eval_paths=self.eval_paths,
                supplements=self.supplements,
                params_toml=self.params_toml,
                normalize_budget_jpy=self.normalize_budget_jpy,
                min_eri_extra=min_eri_extra,
                race_gates=race_gates,
                portfolio_levers=levers,
                max_races_per_window=self.max_races_per_window,
            )
            summary = _portfolio_summary(purchased)
            if purchased.empty or "race_id" not in purchased.columns:
                purchase_rate = 0.0
            else:
                purchase_rate = float(purchased["race_id"].nunique() / self.n_oof_races) if self.n_oof_races else 0.0
            summary["purchase_rate"] = purchase_rate
            cache[key] = GambleSnapshot(
                min_eri_extra=float(min_eri_extra),
                race_gates=race_gates,
                portfolio_levers=levers,
                purchased=purchased,
                summary=summary,
            )
            logger.info(
                "deploy_gamble_snapshot_cached",
                min_eri_extra=min_eri_extra,
                race_gates=race_gate_params_to_dict(race_gates),
                portfolio_levers=portfolio_levers_to_dict(levers),
                purchase_rate=summary.get("purchase_rate"),
                roi_pct=summary.get("roi_pct"),
            )
        return cache[key]


def focus_spec_from_deploy_optuna_trial(trial: object, *, key: str, label: str) -> FocusConcentrationSpec:
    """deploy 集中是正向け Optuna trial から FocusConcentrationSpec を構築する."""
    import optuna

    t = cast(optuna.Trial, trial)
    min_ev = t.suggest_float("min_ev_pctile_keep", 0.0, DEPLOY_OPTUNA_MIN_EV_PCTILE_MAX)
    min_proxy = t.suggest_float("min_proxy_rank_pctile_keep", 0.0, DEPLOY_OPTUNA_MIN_PROXY_PCTILE_MAX)
    max_tickets = t.suggest_int("max_tickets_per_race", 1, DEPLOY_OPTUNA_MAX_TICKETS_PER_RACE_MAX)
    max_anchor = t.suggest_int("max_tickets_per_anchor_group", 1, 4)
    wide_policy = t.suggest_categorical("wide_policy", ["keep", "decay", "exclude"])
    wide_max = t.suggest_int("wide_max", 0, 2)
    exacta_max = t.suggest_int("exacta_max", 1, DEPLOY_OPTUNA_EXACTA_MAX)
    cut_corr = t.suggest_categorical("cut_correlated_in_anchor", [True, False])
    max_per_bet_type, wide_policy_resolved = _resolve_max_per_bet_type_for_focus(
        wide_policy=cast(WidePolicy, wide_policy),
        wide_max=wide_max,
        exacta_max=exacta_max,
    )
    return FocusConcentrationSpec(
        key=key,
        label=label,
        max_tickets_per_race=max_tickets,
        max_per_bet_type=max_per_bet_type,
        min_ev_pctile_keep=min_ev,
        min_proxy_rank_pctile_keep=min_proxy,
        wide_policy=wide_policy_resolved,
        max_tickets_per_anchor_group=max_anchor,
        cut_correlated_in_anchor=cut_corr,
    )


def _resolve_max_per_bet_type_for_focus(
    *,
    wide_policy: WidePolicy,
    wide_max: int,
    exacta_max: int,
) -> tuple[dict[str, int] | None, WidePolicy]:
    """wide / exacta 上限から max_per_bet_type と wide_policy を解決する."""
    max_per_bet_type: dict[str, int] = {"exacta": exacta_max}
    if wide_policy == "exclude" or wide_max <= 0:
        max_per_bet_type["wide"] = 0
        return max_per_bet_type, "exclude"
    max_per_bet_type["wide"] = wide_max
    return max_per_bet_type, wide_policy


def _plateau_center_spec_deploy(study: object, *, key: str = "deploy_focus_optuna_plateau") -> FocusConcentrationSpec:
    """deploy Optuna study の top50 中央から FocusConcentrationSpec を構築する."""
    import optuna

    s = cast(optuna.Study, study)
    completed = [t for t in s.trials if t.state == optuna.trial.TrialState.COMPLETE and t.value is not None]
    ranked = sorted(completed, key=lambda t: t.value or 0.0, reverse=True)
    top = ranked[:50]
    if not top:
        return FOCUS_V0_SPECS[0]

    def _median_param(name: str, default: float) -> float:
        vals = [t.params.get(name, default) for t in top]
        if isinstance(vals[0], bool):
            return float(max(set(vals), key=vals.count))
        return float(pd.Series(vals).median())

    wide_policy_vals = [t.params.get("wide_policy", "exclude") for t in top]
    wide_policy_raw = max(set(wide_policy_vals), key=wide_policy_vals.count)
    cut_vals = [t.params.get("cut_correlated_in_anchor", True) for t in top]
    cut_corr = max(set(cut_vals), key=cut_vals.count)
    wide_max = round(_median_param("wide_max", 0))
    exacta_max = round(_median_param("exacta_max", 1))
    max_per_bet_type, wide_policy_resolved = _resolve_max_per_bet_type_for_focus(
        wide_policy=cast(WidePolicy, str(wide_policy_raw)),
        wide_max=wide_max,
        exacta_max=exacta_max,
    )
    return FocusConcentrationSpec(
        key=key,
        label="Optuna plateau center",
        max_tickets_per_race=round(_median_param("max_tickets_per_race", 4)),
        max_per_bet_type=max_per_bet_type,
        min_ev_pctile_keep=_median_param("min_ev_pctile_keep", 0.0),
        min_proxy_rank_pctile_keep=_median_param("min_proxy_rank_pctile_keep", 0.0),
        wide_policy=wide_policy_resolved,
        max_tickets_per_anchor_group=round(_median_param("max_tickets_per_anchor_group", 1)),
        cut_correlated_in_anchor=bool(cut_corr),
    )


def _deploy_focus_optuna_objective_score(
    result: Mapping[str, object],
    *,
    purchase_rate: float,
    roi_pct: float | None,
    sealed_roi_pct: float | None = None,
    sealed_purchase_rate: float | None = None,
) -> float:
    """deploy 集中 Optuna 目的スコア (2025 調整窓回収率 100% 超を最優先)."""
    roi = roi_pct if roi_pct is not None else 0.0
    score = roi / TARGET_ROI_PCT

    if roi >= TARGET_ROI_PCT:
        score += 1.0 + max(0.0, (roi - TARGET_ROI_PCT) / 100.0)
    else:
        ratio = max(0.01, roi / TARGET_ROI_PCT)
        score *= ratio * ratio

    if purchase_rate < MIN_PURCHASE_RATE_FLOOR:
        score *= max(0.05, purchase_rate / MIN_PURCHASE_RATE_FLOOR)

    if sealed_roi_pct is not None and roi >= TARGET_ROI_PCT:
        if sealed_roi_pct >= TARGET_ROI_PCT:
            score += 0.15
        elif sealed_roi_pct < 70.0:
            score *= 0.75
        elif roi > 0 and sealed_roi_pct < roi - 20.0:
            score *= 0.90

    if sealed_purchase_rate is not None and sealed_purchase_rate < MIN_PURCHASE_RATE_FLOOR:
        score *= 0.92

    objective = as_dict(result.get("objective_score"))
    base = as_float(objective.get("composite_score")) or 0.0
    score += 0.08 * base

    acceptance = as_dict(result.get("acceptance"))
    if not acceptance.get("passes_dd_not_worse"):
        score *= 0.10
    if not acceptance.get("passes_removed_lower_roi_flat100"):
        score *= 0.50
    return score


def _build_gamble_snapshots(
    *,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    params_toml: Path,
    normalize_budget_jpy: int,
    min_eri_cache_grid: Sequence[float],
    n_oof_races: int,
    max_races_per_window: int = 0,
    default_race_gates: DeployRaceGateParams | None = None,
) -> list[GambleSnapshot]:
    """min_eri ごとに既定レースゲートで勝負 MILP を 1 回ずつ実行しキャッシュする."""
    cache = _GambleSnapshotCache(
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
        n_oof_races=n_oof_races,
        max_races_per_window=max_races_per_window,
    )
    gates = default_race_gates or DeployRaceGateParams()
    return [cache.get(float(min_eri_extra), gates) for min_eri_extra in min_eri_cache_grid]


def _snapshot_by_min_eri(snapshots: Sequence[GambleSnapshot]) -> dict[float, GambleSnapshot]:
    return {snap.min_eri_extra: snap for snap in snapshots}


def _plateau_min_eri_extra(study: object, *, eri_choices: Sequence[float]) -> float:
    """top50 trial の min_eri 中央値をキャッシュ grid 上の最近値へ snap する."""
    import optuna

    s = cast(optuna.Study, study)
    completed = [t for t in s.trials if t.state == optuna.trial.TrialState.COMPLETE and t.value is not None]
    ranked = sorted(completed, key=lambda t: t.value or 0.0, reverse=True)
    top = ranked[:50]
    if not top:
        return float(eri_choices[0])
    vals = [float(t.params.get("gamble_min_eri_extra", eri_choices[0])) for t in top]
    median = float(pd.Series(vals).median())
    return min(eri_choices, key=lambda v: abs(float(v) - median))


def _plateau_race_gates(study: object) -> DeployRaceGateParams:
    """top50 trial のレースゲート中央から DeployRaceGateParams を構築する."""
    import optuna

    s = cast(optuna.Study, study)
    completed = [t for t in s.trials if t.state == optuna.trial.TrialState.COMPLETE and t.value is not None]
    ranked = sorted(completed, key=lambda t: t.value or 0.0, reverse=True)
    top = ranked[:50]
    if not top:
        return DeployRaceGateParams()

    def _median_param(name: str, default: float) -> float:
        vals = [t.params.get(name, default) for t in top]
        if isinstance(vals[0], bool):
            return float(max(set(vals), key=vals.count))
        return float(pd.Series(vals).median())

    profit_vals = [int(t.params.get("min_total_expected_profit_jpy", 0)) for t in top]
    p10_vals = [float(t.params.get("gate_min_profit_p10_jpy", -1_000_000.0)) for t in top]
    ticket_vals = [int(t.params.get("gate_min_ticket_count", 1)) for t in top]
    distinct_vals = [int(t.params.get("min_distinct_horses", 1)) for t in top]
    return DeployRaceGateParams(
        min_total_expected_profit_jpy=int(pd.Series(profit_vals).median()),
        gate_min_profit_p10_jpy=float(pd.Series(p10_vals).median()),
        gate_max_concentration_share=_median_param("gate_max_concentration_share", 1.0),
        gate_min_ticket_count=int(pd.Series(ticket_vals).median()),
        min_distinct_horses=int(pd.Series(distinct_vals).median()),
    )


def _plateau_portfolio_levers(study: object) -> DeployPortfolioLevers:
    """top50 trial のポートフォリオレバー中央から DeployPortfolioLevers を構築する."""
    import optuna

    s = cast(optuna.Study, study)
    completed = [t for t in s.trials if t.state == optuna.trial.TrialState.COMPLETE and t.value is not None]
    ranked = sorted(completed, key=lambda t: t.value or 0.0, reverse=True)
    top = ranked[:50]
    if not top:
        return DeployPortfolioLevers()

    budget_vals = [int(t.params.get("normalize_budget_jpy", RACE_BUDGET_JPY)) for t in top]
    max_ticket_vals = [int(t.params.get("single_race_max_tickets_total", 6)) for t in top]
    bump_vals = [float(t.params.get("ev_threshold_bump", 0.0)) for t in top]
    profile_vals = [str(t.params.get("bet_type_profile", "default")) for t in top]
    profile = max(set(profile_vals), key=profile_vals.count)
    return DeployPortfolioLevers(
        normalize_budget_jpy=int(pd.Series(budget_vals).median()),
        single_race_max_tickets_total=int(pd.Series(max_ticket_vals).median()),
        ev_threshold_bump=float(pd.Series(bump_vals).median()),
        bet_type_profile=cast(BetTypeProfile, profile if profile in _BET_TYPE_PROFILE_UPDATES else "default"),
    )


def _candidate_row_from_evaluation(
    *,
    min_eri_extra: float,
    race_gates: DeployRaceGateParams | None,
    portfolio_levers: DeployPortfolioLevers | None,
    spec: FocusConcentrationSpec,
    result: Mapping[str, object],
    source: str,
    sealed_result: Mapping[str, object] | None = None,
) -> dict[str, object]:
    metrics = as_dict(result.get("portfolio_metrics"))
    purchase_rate = as_float(metrics.get("purchase_rate")) or 0.0
    roi_pct = as_float(metrics.get("roi_pct"))
    sealed_roi_pct: float | None = None
    if sealed_result is not None:
        sealed_metrics = as_dict(sealed_result.get("portfolio_metrics"))
        sealed_roi_pct = as_float(sealed_metrics.get("roi_pct"))
    row: dict[str, object] = {
        "source": source,
        "gamble_min_eri_extra": min_eri_extra,
        "race_gates": race_gate_params_to_dict(race_gates) if race_gates is not None else None,
        "portfolio_levers": portfolio_levers_to_dict(portfolio_levers) if portfolio_levers is not None else None,
        "focus_spec_key": spec.key,
        "focus_spec": focus_spec_to_dict(spec),
        "focus_spec_obj": spec,
        "purchase_rate": purchase_rate,
        "roi_pct": roi_pct,
        "total_profit": metrics.get("total_profit"),
        "n_bet_races": metrics.get("n_bet_races"),
        "acceptance": result.get("acceptance"),
        "objective_score": result.get("objective_score"),
        "optuna_score": None,
        "score_tuple": _candidate_score(
            purchase_rate=purchase_rate,
            roi_pct=roi_pct,
            sealed_roi_pct=sealed_roi_pct,
        ),
    }
    if sealed_result is not None:
        sealed_metrics = as_dict(sealed_result.get("portfolio_metrics"))
        row["sealed_metrics"] = sealed_metrics
    return row


def _empty_focus_candidate_result(
    spec: FocusConcentrationSpec,
    gamble_summary: Mapping[str, object],
) -> dict[str, object]:
    """勝負購入 0 件時の集中評価プレースホルダ."""
    from vanguard.analysis.phase_t_u4_focus_design_v31 import (
        _concentration_metrics,
        compute_focus_objective_score,
        evaluate_vs_gamble,
    )

    empty = pd.DataFrame()
    port_summary: dict[str, object] = {
        "purchase_rate": 0.0,
        "roi_pct": 0.0,
        "total_profit": 0,
        "n_bet_races": 0,
        "max_drawdown": 0.0,
        "mean_tickets_per_bet_race": 0.0,
    }
    flat_cmp: dict[str, object] = {}
    conc = _concentration_metrics(empty)
    acceptance = evaluate_vs_gamble(gamble_summary, port_summary, flat_cmp, conc)
    objective = compute_focus_objective_score(gamble_summary, port_summary, flat_cmp, conc)
    return {
        "key": spec.key,
        "label": spec.label,
        "config": focus_spec_to_dict(spec),
        "selector_proxy_rank_source": None,
        "portfolio_metrics": port_summary,
        "concentration_metrics": conc,
        "removed_ticket_metrics_flat100": flat_cmp,
        "monthly_metrics": [],
        "acceptance": acceptance,
        "objective_score": objective,
    }


def _evaluate_focus_candidate_safe(
    spec: FocusConcentrationSpec,
    gamble_purchased: pd.DataFrame,
    gamble_summary: Mapping[str, object],
    oof_grouped: Mapping[str, pd.DataFrame],
    n_oof_races: int,
) -> dict[str, object]:
    """空購入を許容する _evaluate_focus_candidate ラッパ."""
    if gamble_purchased.empty or "race_id" not in gamble_purchased.columns:
        return _empty_focus_candidate_result(spec, gamble_summary)
    return _evaluate_focus_candidate(
        spec,
        gamble_purchased,
        dict(gamble_summary),
        dict(oof_grouped),
        n_oof_races,
    )


def run_deploy_focus_optuna_search(
    tune_cache: _GambleSnapshotCache,
    oof_grouped: Mapping[str, pd.DataFrame],
    n_oof_races: int,
    *,
    min_eri_choices: Sequence[float],
    sealed_cache: _GambleSnapshotCache | None = None,
    sealed_oof_grouped: Mapping[str, pd.DataFrame] | None = None,
    n_sealed_races: int = 0,
    n_trials: int = DEFAULT_OPTUNA_TRIALS,
    seed: int = DEFAULT_OPTUNA_SEED,
    study_name: str = DEPLOY_OPTUNA_STUDY_NAME,
) -> dict[str, object]:
    """deploy 校正 OOF 上で集中フィルタ + レースゲートを Optuna 探索する."""
    import optuna

    if not min_eri_choices:
        msg = "min_eri_choices が空"
        raise ValueError(msg)

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    eri_choices = [float(v) for v in min_eri_choices]
    trial_rows: list[dict[str, object]] = []

    def objective(trial: optuna.Trial) -> float:
        min_eri_extra = float(trial.suggest_categorical("gamble_min_eri_extra", eri_choices))
        race_gates = race_gates_from_deploy_optuna_trial(trial)
        portfolio_levers = portfolio_levers_from_deploy_optuna_trial(trial)
        snap = tune_cache.get(min_eri_extra, race_gates, portfolio_levers)
        spec = focus_spec_from_deploy_optuna_trial(
            trial,
            key=f"deploy_focus_optuna_trial_{trial.number}",
            label=f"Deploy Optuna trial {trial.number}",
        )
        result = _evaluate_focus_candidate_safe(
            spec,
            snap.purchased,
            snap.summary,
            dict(oof_grouped),
            n_oof_races,
        )
        metrics = as_dict(result.get("portfolio_metrics"))
        purchase_rate = as_float(metrics.get("purchase_rate")) or 0.0
        roi_pct = as_float(metrics.get("roi_pct"))
        sealed_roi_pct: float | None = None
        sealed_purchase_rate: float | None = None
        if sealed_cache is not None and sealed_oof_grouped is not None and n_sealed_races > 0:
            sealed_snap = sealed_cache.get(min_eri_extra, race_gates, portfolio_levers)
            sealed_result = _evaluate_focus_candidate_safe(
                spec,
                sealed_snap.purchased,
                sealed_snap.summary,
                dict(sealed_oof_grouped),
                n_sealed_races,
            )
            sealed_metrics = as_dict(sealed_result.get("portfolio_metrics"))
            sealed_roi_pct = as_float(sealed_metrics.get("roi_pct"))
            sealed_purchase_rate = as_float(sealed_metrics.get("purchase_rate"))
            trial.set_user_attr("sealed_roi_pct", sealed_roi_pct)
            trial.set_user_attr("sealed_purchase_rate", sealed_purchase_rate)
        score = _deploy_focus_optuna_objective_score(
            result,
            purchase_rate=purchase_rate,
            roi_pct=roi_pct,
            sealed_roi_pct=sealed_roi_pct,
            sealed_purchase_rate=sealed_purchase_rate,
        )
        trial.set_user_attr("acceptance", as_dict(result.get("acceptance")))
        trial.set_user_attr("purchase_rate", purchase_rate)
        trial.set_user_attr("roi_pct", roi_pct)
        trial.set_user_attr("total_profit", metrics.get("total_profit"))
        trial.set_user_attr("focus_spec_key", spec.key)
        trial.set_user_attr("race_gates", race_gate_params_to_dict(race_gates))
        trial.set_user_attr("portfolio_levers", portfolio_levers_to_dict(portfolio_levers))
        trial_rows.append(
            {
                "trial": trial.number,
                "score": score,
                "params": dict(trial.params),
                "purchase_rate": purchase_rate,
                "roi_pct": roi_pct,
                "sealed_roi_pct": sealed_roi_pct,
                "sealed_purchase_rate": sealed_purchase_rate,
            }
        )
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        direction="maximize",
        sampler=sampler,
        study_name=study_name,
    )
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)

    plateau = _summarize_optuna_plateau(study)
    plateau_spec = _plateau_center_spec_deploy(study)
    plateau_min_eri = _plateau_min_eri_extra(study, eri_choices=eri_choices)
    plateau_gates = _plateau_race_gates(study)
    plateau_levers = _plateau_portfolio_levers(study)
    plateau_snap = tune_cache.get(plateau_min_eri, plateau_gates, plateau_levers)
    plateau_result = _evaluate_focus_candidate_safe(
        plateau_spec,
        plateau_snap.purchased,
        plateau_snap.summary,
        dict(oof_grouped),
        n_oof_races,
    )
    plateau_purchase_rate = as_float(as_dict(plateau_result.get("portfolio_metrics")).get("purchase_rate")) or 0.0
    plateau_roi_pct = as_float(as_dict(plateau_result.get("portfolio_metrics")).get("roi_pct"))
    plateau_sealed_result: dict[str, object] | None = None
    if sealed_cache is not None and sealed_oof_grouped is not None and n_sealed_races > 0:
        sealed_plateau_snap = sealed_cache.get(plateau_min_eri, plateau_gates, plateau_levers)
        plateau_sealed_result = _evaluate_focus_candidate_safe(
            plateau_spec,
            sealed_plateau_snap.purchased,
            sealed_plateau_snap.summary,
            dict(sealed_oof_grouped),
            n_sealed_races,
        )
    sealed_roi_for_score = (
        as_float(as_dict(plateau_sealed_result.get("portfolio_metrics")).get("roi_pct"))
        if plateau_sealed_result is not None
        else None
    )
    sealed_pr_for_score = (
        as_float(as_dict(plateau_sealed_result.get("portfolio_metrics")).get("purchase_rate"))
        if plateau_sealed_result is not None
        else None
    )
    plateau_optuna_score = _deploy_focus_optuna_objective_score(
        plateau_result,
        purchase_rate=plateau_purchase_rate,
        roi_pct=plateau_roi_pct,
        sealed_roi_pct=sealed_roi_for_score,
        sealed_purchase_rate=sealed_pr_for_score,
    )

    return {
        "study_name": study_name,
        "n_trials": n_trials,
        "seed": seed,
        "min_eri_cache_grid": list(eri_choices),
        "objective": {
            "target_roi_pct": TARGET_ROI_PCT,
            "min_purchase_rate_floor": MIN_PURCHASE_RATE_FLOOR,
        },
        "tune_period": f"{TUNE_TEST_START}--{TUNE_TEST_END}",
        "sealed_period": f"{SEALED_TEST_START}--{SEALED_TEST_END}",
        "best_trial_number": study.best_trial.number,
        "best_trial_score": study.best_value,
        "best_trial_params": dict(study.best_trial.params),
        "best_trial_user_attrs": dict(study.best_trial.user_attrs),
        "plateau_metrics": plateau,
        "plateau_center_min_eri_extra": plateau_min_eri,
        "plateau_center_race_gates": race_gate_params_to_dict(plateau_gates),
        "plateau_center_portfolio_levers": portfolio_levers_to_dict(plateau_levers),
        "plateau_center_spec": focus_spec_to_dict(plateau_spec),
        "plateau_center_candidate": plateau_result,
        "plateau_center_sealed_candidate": plateau_sealed_result,
        "plateau_center_optuna_score": plateau_optuna_score,
        "trial_log": trial_rows,
    }


def _select_best_focus_candidate(
    candidate_rows: list[dict[str, object]],
) -> dict[str, object]:
    if not candidate_rows:
        msg = "集中探索候補が空"
        raise ValueError(msg)
    candidate_rows.sort(
        key=lambda row: cast(tuple[float, float, float], row["score_tuple"]),
        reverse=True,
    )
    return candidate_rows[0]


def _save_focus_search_artifacts(
    *,
    output_root: Path,
    oof_path: Path,
    performance_test_start: str,
    performance_test_end: str,
    n_oof_races: int,
    best: Mapping[str, object],
    candidate_rows: Sequence[Mapping[str, object]],
    search_mode: FocusSearchMode,
    extra_payload: Mapping[str, object],
) -> tuple[Path, Path]:
    best_spec = cast(FocusConcentrationSpec, best["focus_spec_obj"])
    best_race_gates = race_gate_params_from_saved_dict(_saved_dict_mapping(best.get("race_gates")))
    best_portfolio_levers = portfolio_levers_from_saved_dict(_saved_dict_mapping(best.get("portfolio_levers")))
    remediation = DeployRemediationConfig(
        focus=DeployFocusRemediation(
            focus_spec=best_spec,
            gamble_min_eri_extra=as_float(best.get("gamble_min_eri_extra")) or 0.0,
            race_gates=best_race_gates,
            portfolio_levers=best_portfolio_levers,
        ),
        calibrated_oof_path=oof_path,
        notes=f"deploy Stage1 校正後 · 2025 回収率>{TARGET_ROI_PCT:.0f}% 最優先 · {search_mode} 探索",
    )
    config_path = save_deploy_remediation_config(output_root / "deploy_remediation_config.json", remediation)
    result_path = output_root / ("focus_optuna_search.json" if search_mode == "optuna" else "focus_grid_search.json")
    output_root.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "search_mode": search_mode,
        "oof_path": str(oof_path),
        "performance_test_period": f"{performance_test_start}--{performance_test_end}",
        "tune_period": f"{TUNE_TEST_START}--{TUNE_TEST_END}",
        "sealed_period": f"{SEALED_TEST_START}--{SEALED_TEST_END}",
        "objective": {
            "target_roi_pct": TARGET_ROI_PCT,
            "min_purchase_rate_floor": MIN_PURCHASE_RATE_FLOOR,
        },
        "n_oof_races": n_oof_races,
        "best_candidate": {k: v for k, v in best.items() if k not in {"score_tuple", "focus_spec_obj"}},
        "candidates": [
            {k: v for k, v in row.items() if k not in {"score_tuple", "focus_spec_obj"}} for row in candidate_rows
        ],
        **dict(extra_payload),
    }
    result_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "deploy_focus_search_complete",
        search_mode=search_mode,
        best_focus=best_spec.key,
        min_eri_extra=best.get("gamble_min_eri_extra"),
        purchase_rate=best.get("purchase_rate"),
        roi_pct=best.get("roi_pct"),
    )
    return config_path, result_path


def search_deploy_focus_remediation_optuna(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V2_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    performance_test_start: str = PERFORMANCE_TEST_START,
    performance_test_end: str = PERFORMANCE_TEST_END,
    tune_test_start: str = TUNE_TEST_START,
    tune_test_end: str = TUNE_TEST_END,
    sealed_test_start: str = SEALED_TEST_START,
    sealed_test_end: str = SEALED_TEST_END,
    normalize_budget_jpy: int = RACE_BUDGET_JPY,
    min_eri_cache_grid: Sequence[float] = DEFAULT_MIN_ERI_CACHE_GRID,
    optuna_trials: int = DEFAULT_OPTUNA_TRIALS,
    optuna_seed: int = DEFAULT_OPTUNA_SEED,
    max_races_per_window: int = 0,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
) -> dict[str, object]:
    """deploy 校正 OOF 上で Optuna + plateau + 固定 spec を統合探索する."""
    tmp_root = output_root / "_tmp_focus_optuna"
    tune_paths, tune_supplements, tune_oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=tune_test_start,
        performance_test_end=tune_test_end,
        tmp_root=tmp_root / "tune",
    )
    sealed_paths, sealed_supplements, sealed_oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=sealed_test_start,
        performance_test_end=sealed_test_end,
        tmp_root=tmp_root / "sealed",
    )
    n_tune_races = int(pd.read_csv(next(iter(tune_paths.values())))["race_id"].nunique())
    n_sealed_races = int(pd.read_csv(next(iter(sealed_paths.values())))["race_id"].nunique())
    tune_cache = _GambleSnapshotCache(
        eval_paths=tune_paths,
        supplements=tune_supplements,
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
        n_oof_races=n_tune_races,
        max_races_per_window=max_races_per_window,
    )
    sealed_cache = _GambleSnapshotCache(
        eval_paths=sealed_paths,
        supplements=sealed_supplements,
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
        n_oof_races=n_sealed_races,
        max_races_per_window=max_races_per_window,
    )
    for min_eri_extra in min_eri_cache_grid:
        tune_cache.get(float(min_eri_extra), DeployRaceGateParams())

    optuna_result = run_deploy_focus_optuna_search(
        tune_cache,
        tune_oof_grouped,
        n_tune_races,
        min_eri_choices=min_eri_cache_grid,
        sealed_cache=sealed_cache,
        sealed_oof_grouped=sealed_oof_grouped,
        n_sealed_races=n_sealed_races,
        n_trials=optuna_trials,
        seed=optuna_seed,
    )

    candidate_rows: list[dict[str, object]] = []
    plateau_spec = focus_spec_from_saved_dict(as_dict(optuna_result.get("plateau_center_spec")))
    plateau_min_eri = as_float(optuna_result.get("plateau_center_min_eri_extra")) or float(min_eri_cache_grid[0])
    plateau_gates = race_gate_params_from_saved_dict(as_dict(optuna_result.get("plateau_center_race_gates")))
    plateau_levers = portfolio_levers_from_saved_dict(as_dict(optuna_result.get("plateau_center_portfolio_levers")))
    plateau_eval = as_dict(optuna_result.get("plateau_center_candidate"))
    plateau_sealed_eval = as_dict(optuna_result.get("plateau_center_sealed_candidate"))
    candidate_rows.append(
        _candidate_row_from_evaluation(
            min_eri_extra=plateau_min_eri,
            race_gates=plateau_gates,
            portfolio_levers=plateau_levers,
            spec=plateau_spec,
            result=plateau_eval,
            source="optuna_plateau_center",
            sealed_result=plateau_sealed_eval or None,
        )
    )

    plateau_snap = tune_cache.get(
        plateau_min_eri,
        plateau_gates or DeployRaceGateParams(),
        plateau_levers,
    )
    static_specs = list(FOCUS_V0_SPECS) + list(DEPLOY_FOCUS_EXTRA_SPECS)
    for spec in static_specs:
        result = _evaluate_focus_candidate_safe(
            spec,
            plateau_snap.purchased,
            plateau_snap.summary,
            dict(tune_oof_grouped),
            n_tune_races,
        )
        sealed_result: dict[str, object] | None = None
        if n_sealed_races > 0:
            sealed_plateau_snap = sealed_cache.get(
                plateau_min_eri,
                plateau_gates or DeployRaceGateParams(),
                plateau_levers,
            )
            sealed_result = _evaluate_focus_candidate_safe(
                spec,
                sealed_plateau_snap.purchased,
                sealed_plateau_snap.summary,
                dict(sealed_oof_grouped),
                n_sealed_races,
            )
        candidate_rows.append(
            _candidate_row_from_evaluation(
                min_eri_extra=plateau_min_eri,
                race_gates=plateau_gates,
                portfolio_levers=plateau_levers,
                spec=spec,
                result=result,
                source="static_spec_on_plateau_min_eri",
                sealed_result=sealed_result,
            )
        )

    best = _select_best_focus_candidate(candidate_rows)
    config_path, result_path = _save_focus_search_artifacts(
        output_root=output_root,
        oof_path=oof_path,
        performance_test_start=performance_test_start,
        performance_test_end=performance_test_end,
        n_oof_races=n_tune_races,
        best=best,
        candidate_rows=candidate_rows,
        search_mode="optuna",
        extra_payload={
            "search_space": {
                "min_ev_pctile_keep": [0.0, DEPLOY_OPTUNA_MIN_EV_PCTILE_MAX],
                "min_proxy_rank_pctile_keep": [0.0, DEPLOY_OPTUNA_MIN_PROXY_PCTILE_MAX],
                "max_tickets_per_race": [1, DEPLOY_OPTUNA_MAX_TICKETS_PER_RACE_MAX],
                "max_tickets_per_anchor_group": [1, 4],
                "exacta_max": [1, DEPLOY_OPTUNA_EXACTA_MAX],
                "race_gates": {
                    "min_total_expected_profit_jpy": [0, 2500, 5000, 9375, 12500, 18750, 25000, 37500, 50000],
                    "gate_min_profit_p10_jpy": [-1_000_000.0, -50_000.0, -10_000.0, 0.0, 5000.0, 10_000.0, 25_000.0],
                    "gate_max_concentration_share": [0.3, 0.85],
                    "gate_min_ticket_count": [1, 3],
                    "min_distinct_horses": [1, 4],
                },
                "portfolio_levers": {
                    "normalize_budget_jpy": [2000, 2500, 3000],
                    "single_race_max_tickets_total": [3, 4, 5, 6],
                    "ev_threshold_bump": [0.0, 0.02, 0.04, 0.06, 0.08, 0.10],
                    "bet_type_profile": ["default", "win_heavy", "exacta_only", "no_trio"],
                },
            },
            "optuna": {
                "trials": optuna_trials,
                "seed": optuna_seed,
                "min_eri_cache_grid": list(min_eri_cache_grid),
                "study_name": optuna_result.get("study_name"),
                "best_trial_number": optuna_result.get("best_trial_number"),
                "best_trial_score": optuna_result.get("best_trial_score"),
                "plateau_center_optuna_score": optuna_result.get("plateau_center_optuna_score"),
                "plateau_metrics": optuna_result.get("plateau_metrics"),
            },
            "trial_log": optuna_result.get("trial_log"),
        },
    )
    return {
        "remediation_config_path": str(config_path),
        "focus_optuna_search_path": str(result_path),
        "best_candidate": best,
        "n_candidates": len(candidate_rows),
        "optuna_result": optuna_result,
        "n_tune_races": n_tune_races,
        "n_sealed_races": n_sealed_races,
    }


def search_deploy_focus_remediation(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V2_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    performance_test_start: str = PERFORMANCE_TEST_START,
    performance_test_end: str = PERFORMANCE_TEST_END,
    normalize_budget_jpy: int = RACE_BUDGET_JPY,
    min_eri_extra_grid: Sequence[float] = DEFAULT_MIN_ERI_EXTRA_GRID,
    focus_specs: Sequence[FocusConcentrationSpec] | None = None,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
) -> dict[str, object]:
    """deploy 校正 OOF 上で集中プリセットの grid 探索を行う."""
    tmp_root = output_root / "_tmp_focus_search"
    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=performance_test_start,
        performance_test_end=performance_test_end,
        tmp_root=tmp_root,
    )
    n_oof_races = int(pd.read_csv(next(iter(eval_paths.values())))["race_id"].nunique())
    specs = list(FOCUS_V0_SPECS) + list(DEPLOY_FOCUS_EXTRA_SPECS)
    if focus_specs is not None:
        specs = list(focus_specs)

    candidate_rows: list[dict[str, object]] = []
    for min_eri_extra in min_eri_extra_grid:
        gamble_purchased = _collect_gamble_purchased(
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=params_toml,
            normalize_budget_jpy=normalize_budget_jpy,
            min_eri_extra=min_eri_extra,
        )
        gamble_summary = _portfolio_summary(gamble_purchased)
        gamble_summary["purchase_rate"] = (
            float(gamble_purchased["race_id"].nunique() / n_oof_races) if n_oof_races else 0.0
        )
        for spec in specs:
            result = _evaluate_focus_candidate_safe(
                spec,
                gamble_purchased,
                gamble_summary,
                oof_grouped,
                n_oof_races,
            )
            metrics = as_dict(result.get("portfolio_metrics"))
            purchase_rate = as_float(metrics.get("purchase_rate")) or 0.0
            roi_pct = as_float(metrics.get("roi_pct"))
            candidate_rows.append(
                {
                    "source": "grid",
                    "gamble_min_eri_extra": min_eri_extra,
                    "focus_spec_key": spec.key,
                    "focus_spec": focus_spec_to_dict(spec),
                    "focus_spec_obj": spec,
                    "purchase_rate": purchase_rate,
                    "roi_pct": roi_pct,
                    "total_profit": metrics.get("total_profit"),
                    "n_bet_races": metrics.get("n_bet_races"),
                    "acceptance": result.get("acceptance"),
                    "objective_score": result.get("objective_score"),
                    "score_tuple": _candidate_score(purchase_rate=purchase_rate, roi_pct=roi_pct),
                }
            )

    if not candidate_rows:
        msg = "集中 grid 探索の候補が空"
        raise ValueError(msg)

    best = _select_best_focus_candidate(candidate_rows)
    config_path, grid_path = _save_focus_search_artifacts(
        output_root=output_root,
        oof_path=oof_path,
        performance_test_start=performance_test_start,
        performance_test_end=performance_test_end,
        n_oof_races=n_oof_races,
        best=best,
        candidate_rows=candidate_rows,
        search_mode="grid",
        extra_payload={"min_eri_extra_grid": list(min_eri_extra_grid)},
    )
    return {
        "remediation_config_path": str(config_path),
        "focus_grid_search_path": str(grid_path),
        "best_candidate": best,
        "n_candidates": len(candidate_rows),
    }


def analyze_defensive_calibrated_race_diff(
    *,
    baseline_oof_path: Path = DEFAULT_CALIBRATED_V1_OOF,
    remediated_oof_path: Path = DEFAULT_CALIBRATED_V2_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    performance_test_start: str = PERFORMANCE_TEST_START,
    performance_test_end: str = PERFORMANCE_TEST_END,
    normalize_budget_jpy: int = RACE_BUDGET_JPY,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
) -> dict[str, object]:
    """守備プリセットの校正 v1→v2 レース単位 diff を分析する."""
    baseline_tmp = output_root / "_tmp_defensive_baseline"
    remediated_tmp = output_root / "_tmp_defensive_remediated"
    baseline_paths, baseline_sup, _ = _prepare_audit_eval_paths(
        baseline_oof_path,
        performance_test_start=performance_test_start,
        performance_test_end=performance_test_end,
        tmp_root=baseline_tmp,
    )
    remediated_paths, remediated_sup, _ = _prepare_audit_eval_paths(
        remediated_oof_path,
        performance_test_start=performance_test_start,
        performance_test_end=performance_test_end,
        tmp_root=remediated_tmp,
    )
    baseline_purchased = _collect_defensive_purchased(
        eval_paths=baseline_paths,
        supplements=baseline_sup,
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
    )
    remediated_purchased = _collect_defensive_purchased(
        eval_paths=remediated_paths,
        supplements=remediated_sup,
        params_toml=params_toml,
        normalize_budget_jpy=normalize_budget_jpy,
    )
    baseline_races = _race_profit_table(baseline_purchased)
    remediated_races = _race_profit_table(remediated_purchased)
    baseline_ids = set(baseline_races["race_id"].astype(str))
    remediated_ids = set(remediated_races["race_id"].astype(str))
    only_baseline = sorted(baseline_ids - remediated_ids)
    only_remediated = sorted(remediated_ids - baseline_ids)
    both = sorted(baseline_ids & remediated_ids)

    merged = baseline_races.merge(
        remediated_races,
        on="race_id",
        how="outer",
        suffixes=("_baseline", "_remediated"),
    )
    merged["profit_delta"] = merged["profit_remediated"].fillna(0) - merged["profit_baseline"].fillna(0)
    merged["category"] = "both"
    merged.loc[merged["race_id"].astype(str).isin(only_baseline), "category"] = "only_baseline"
    merged.loc[merged["race_id"].astype(str).isin(only_remediated), "category"] = "only_remediated"

    diff_csv = output_root / "defensive_race_diff.csv"
    output_root.mkdir(parents=True, exist_ok=True)
    merged.sort_values(["category", "profit_delta"], ascending=[True, True]).to_csv(diff_csv, index=False)

    baseline_summary = _portfolio_summary(baseline_purchased)
    remediated_summary = _portfolio_summary(remediated_purchased)
    profit_delta_total = (as_int(remediated_summary.get("total_profit")) or 0) - (
        as_int(baseline_summary.get("total_profit")) or 0
    )
    only_baseline_profit = int(merged.loc[merged["category"] == "only_baseline", "profit_baseline"].fillna(0).sum())
    only_remediated_profit = int(
        merged.loc[merged["category"] == "only_remediated", "profit_remediated"].fillna(0).sum()
    )
    both_delta = int(merged.loc[merged["category"] == "both", "profit_delta"].fillna(0).sum())

    summary = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "baseline_oof_path": str(baseline_oof_path),
        "remediated_oof_path": str(remediated_oof_path),
        "performance_test_period": f"{performance_test_start}--{performance_test_end}",
        "baseline_metrics": baseline_summary,
        "remediated_metrics": remediated_summary,
        "profit_delta_total": profit_delta_total,
        "race_counts": {
            "baseline": len(baseline_ids),
            "remediated": len(remediated_ids),
            "only_baseline": len(only_baseline),
            "only_remediated": len(only_remediated),
            "both": len(both),
        },
        "profit_attribution": {
            "only_baseline_lost": only_baseline_profit,
            "only_remediated_gained": only_remediated_profit,
            "both_races_delta": both_delta,
        },
        "top_negative_delta_races": merged.sort_values("profit_delta")
        .head(20)[["race_id", "category", "profit_baseline", "profit_remediated", "profit_delta"]]
        .to_dict(orient="records"),
        "top_positive_delta_races": merged.sort_values("profit_delta", ascending=False)
        .head(20)[["race_id", "category", "profit_baseline", "profit_remediated", "profit_delta"]]
        .to_dict(orient="records"),
        "diff_csv": str(diff_csv),
    }
    summary_path = output_root / "defensive_race_diff_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "defensive_race_diff_complete",
        profit_delta_total=profit_delta_total,
        only_baseline=len(only_baseline),
        only_remediated=len(only_remediated),
    )
    return summary


def run_deploy_joint_remediation(
    *,
    oof_path: Path = DEFAULT_CALIBRATED_V2_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    performance_test_start: str = PERFORMANCE_TEST_START,
    performance_test_end: str = PERFORMANCE_TEST_END,
    normalize_budget_jpy: int = RACE_BUDGET_JPY,
    baseline_oof_path: Path = DEFAULT_CALIBRATED_V1_OOF,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    skip_focus_search: bool = False,
    remediation_config_path: Path | None = None,
    focus_search_mode: FocusSearchMode = "optuna",
    optuna_trials: int = DEFAULT_OPTUNA_TRIALS,
    optuna_seed: int = DEFAULT_OPTUNA_SEED,
    min_eri_cache_grid: Sequence[float] = DEFAULT_MIN_ERI_CACHE_GRID,
    tune_test_start: str = TUNE_TEST_START,
    tune_test_end: str = TUNE_TEST_END,
    sealed_test_start: str = SEALED_TEST_START,
    sealed_test_end: str = SEALED_TEST_END,
    max_races_per_window: int = 0,
) -> dict[str, object]:
    """3 手 (集中探索 · 守備 diff · config 保存) を順に実行する."""
    output_root.mkdir(parents=True, exist_ok=True)
    focus_result: dict[str, object]
    if skip_focus_search and remediation_config_path is not None:
        focus_result = {"remediation_config_path": str(remediation_config_path), "skipped": True}
        config = load_deploy_remediation_config(remediation_config_path)
    elif focus_search_mode == "optuna":
        focus_result = search_deploy_focus_remediation_optuna(
            oof_path=oof_path,
            params_toml=params_toml,
            performance_test_start=performance_test_start,
            performance_test_end=performance_test_end,
            tune_test_start=tune_test_start,
            tune_test_end=tune_test_end,
            sealed_test_start=sealed_test_start,
            sealed_test_end=sealed_test_end,
            normalize_budget_jpy=normalize_budget_jpy,
            min_eri_cache_grid=min_eri_cache_grid,
            optuna_trials=optuna_trials,
            optuna_seed=optuna_seed,
            max_races_per_window=max_races_per_window,
            output_root=output_root,
        )
        config = load_deploy_remediation_config(Path(str(focus_result["remediation_config_path"])))
    else:
        focus_result = search_deploy_focus_remediation(
            oof_path=oof_path,
            params_toml=params_toml,
            performance_test_start=performance_test_start,
            performance_test_end=performance_test_end,
            normalize_budget_jpy=normalize_budget_jpy,
            output_root=output_root,
        )
        config = load_deploy_remediation_config(Path(str(focus_result["remediation_config_path"])))

    defensive_summary = analyze_defensive_calibrated_race_diff(
        baseline_oof_path=baseline_oof_path,
        remediated_oof_path=oof_path,
        params_toml=params_toml,
        performance_test_start=performance_test_start,
        performance_test_end=performance_test_end,
        normalize_budget_jpy=normalize_budget_jpy,
        output_root=output_root,
    )
    manifest = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "focus_search_mode": focus_search_mode,
        "focus_search": focus_result,
        "defensive_diff": {
            "summary_path": str(output_root / "defensive_race_diff_summary.json"),
            "profit_delta_total": defensive_summary.get("profit_delta_total"),
            "race_counts": defensive_summary.get("race_counts"),
        },
        "deploy_remediation_config": deploy_remediation_to_dict(config),
    }
    manifest_path = output_root / "joint_remediation_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    return {
        "manifest_path": str(manifest_path),
        "remediation_config_path": str(output_root / "deploy_remediation_config.json"),
        "focus_search": focus_result,
        "defensive_diff": defensive_summary,
    }


def build_fpa010_remediation_config(
    *,
    base_config_path: Path,
    output_path: Path = DEFAULT_FPA010_REMEDIATION_CONFIG,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    ticket_gates: DeployTicketGateParams = FPA010_Q3_TICKET_GATES,
) -> DeployRemediationConfig:
    """v4 是正正本 + Q3 ゲートを載せた FPA010 用 config を生成する."""
    base = load_deploy_remediation_config(base_config_path)
    if base.focus is None:
        msg = f"base config に focus がありません: {base_config_path}"
        raise ValueError(msg)
    focus = DeployFocusRemediation(
        focus_spec=base.focus.focus_spec,
        gamble_min_eri_extra=base.focus.gamble_min_eri_extra,
        race_gates=base.focus.race_gates,
        portfolio_levers=base.focus.portfolio_levers,
        ticket_gates=ticket_gates,
    )
    cfg = DeployRemediationConfig(
        focus=focus,
        calibrated_oof_path=oof_path,
        generated_at=datetime.now(tz=UTC).isoformat(),
        notes="FPA010 · v3 OOF · 10〜20 倍除外 · 8〜9 月停止",
    )
    save_deploy_remediation_config(output_path, cfg)
    return cfg
