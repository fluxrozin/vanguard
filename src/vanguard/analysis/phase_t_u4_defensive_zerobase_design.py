"""Phase T U4 — 守備 (defensive) プリセットゼロベース設計."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import pandas as pd
import structlog

from vanguard.analysis.guide_backtest_metrics import INITIAL_CAPITAL_JPY, compute_advanced_risk_metrics
from vanguard.analysis.metrics_utils import compute_drawdown
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list, pandas_scalar_float
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    portfolio_params_for_preset_milp,
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u1_conservative_preset_adoption_review import monthly_breakdown
from vanguard.analysis.phase_t_u4_focus_design_v31 import RACE_BUDGET_JPY, _gamble_spec
from vanguard.analysis.phase_t_u4_mid_range_design import (
    DESIGN_END,
    DESIGN_START,
    load_oof_for_window,
)
from vanguard.analysis.phase_t_u4_mid_range_design import (
    WINDOWS as MID_RANGE_WINDOWS,
)
from vanguard.analysis.phase_t_u4_stake_accounting_unification import (
    STANDARD_SLOT,
    StakeAccountingMode,
    apply_stake_accounting_mode,
)
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _to_json_safe
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import ExperimentPresetRunSpec, build_experiment_preset_specs
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import _collect_slot_frames
from vanguard.services.tactic_profile import resolve_pro_race_tactic_canonical
from vanguard.services.tactical_policy import apply_standard_bt_doctrine_policy

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_defensive_zerobase_design"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_defensive_zerobase_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_defensive_zerobase_design_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_defensive_zerobase_design_20260610.md")

AUDIT_PATCH_JSON = Path("artifacts/monitoring/phase_t_u4_defensive_zerobase_design_audit_patch_20260611.json")
AUDIT_PATCH_MD = Path("docs/analysis/evidence/phase_t_u4_defensive_zerobase_design_audit_patch_20260611.md")
AUDIT_PATCH_APPROACH_VERSION = "u4_defensive_audit_patch_v1"
AUDIT_ADOPTION_RATIONALE = (
    "def_s2_wide_exclude は、標準のホールドアウト悪化局面で低露出を維持しつつ黒字化し、"
    "最大DDと最悪月損失を改善したため、常用選別系 defensive として採用する。"
    "ただし、悪局面退避先としては focus / c1 系が上回る可能性があるため、"
    "サーキットブレーカー設計では focus + budget cap および c1 系深退避を比較対象に残す。"
)

SHRINKAGE_FAIL_REASON_MAP: dict[str, str] = {
    "holdout_profit_non_negative": "holdout_total_profit_below_0",
    "roi_within_standard_minus_10pt": "holdout_roi_drop_exceeds_10pt",
    "bet_race_share_ok": "holdout_bet_race_share_below_25pct",
    "monthly_min_races_ok": "holdout_monthly_min_bet_races_below_10",
    "jaccard_within_threshold": "jaccard_exceeds_adoption_threshold",
}

CANDIDATE_GEN_START = "2025-01-01"
CANDIDATE_GEN_END = "2025-08-31"
HOLDOUT_START = "2025-09-01"
HOLDOUT_END = "2026-02-28"

SELECTION_ACCOUNTING: StakeAccountingMode = "focus_v31_portfolio_equal_3000"
PRODUCTION_ACCOUNTING: StakeAccountingMode = "production_pipeline"

JACCARD_DEGRADATION_THRESHOLD = 0.80

HOLDOUT_PROFIT_MIN_JPY = 0
HOLDOUT_ROI_MAX_DROP_PT = 10.0
HOLDOUT_BET_RACE_SHARE_MIN = 0.25
HOLDOUT_MONTHLY_MIN_BET_RACES = 10

SHRINKAGE_FLOORS: dict[str, object] = {
    "holdout_total_profit_jpy_min": HOLDOUT_PROFIT_MIN_JPY,
    "holdout_roi_vs_standard_max_drop_pt": HOLDOUT_ROI_MAX_DROP_PT,
    "holdout_bet_race_share_vs_standard_min": HOLDOUT_BET_RACE_SHARE_MIN,
    "holdout_monthly_min_bet_races": HOLDOUT_MONTHLY_MIN_BET_RACES,
    "jaccard_ticket_max_for_adoption": JACCARD_DEGRADATION_THRESHOLD,
}

ParamOverride = float | int | bool | str

CandidateLayer = Literal["selection", "capital", "compound"]
PeriodKind = Literal["candidate_gen", "holdout", "full_design"]


@dataclass(frozen=True)
class WindowSpec:
    kind: PeriodKind
    label: str
    start: str
    end: str


WINDOWS: tuple[WindowSpec, ...] = (
    WindowSpec("candidate_gen", "候補生成窓", CANDIDATE_GEN_START, CANDIDATE_GEN_END),
    WindowSpec("holdout", "ホールドアウト窓", HOLDOUT_START, HOLDOUT_END),
    WindowSpec("full_design", "設計材料窓全体", DESIGN_START, DESIGN_END),
)


@dataclass(frozen=True)
class DefensiveCandidateSpec:
    key: str
    label: str
    layer: CandidateLayer
    description: str
    resolve_params: Callable[[PortfolioParams], PortfolioParams]
    pro_race_tactic: Literal["standard"] = "standard"


class ShrinkageGuardResult(TypedDict):
    passes: bool
    checks: dict[str, bool]
    min_monthly_bet_races: int


class ShrinkageGuardDetailedResult(TypedDict):
    passes: bool
    checks: dict[str, bool]
    checks_detail: dict[str, object]
    fail_reasons: list[str]
    min_monthly_bet_races: int


class DefensiveDesignArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    accounting_modes: dict[str, str]
    windows: list[dict[str, str]]
    shrinkage_floors: dict[str, object]
    jaccard_threshold: float
    baselines: list[dict[str, object]]
    standard_bad_regimes: dict[str, object]
    selection_ablation: list[dict[str, object]]
    production_evaluation: list[dict[str, object]]
    conditional_bad_regime: list[dict[str, object]]
    adoption: dict[str, object]
    focus_gamble_compat: dict[str, object]
    notes: list[str]


def _date_mask(frame: pd.DataFrame, start: str, end: str) -> pd.Series:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    return (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))


def _slice_tickets(tickets: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    if tickets.empty:
        return tickets.copy()
    mask = _date_mask(tickets, start, end)
    return tickets.loc[mask].copy()


def _standard_defensive_resolver(
    overrides: Mapping[str, ParamOverride],
) -> Callable[[PortfolioParams], PortfolioParams]:
    def _resolve(base: PortfolioParams) -> PortfolioParams:
        params = portfolio_params_for_preset_milp(base, "standard")
        params = apply_standard_bt_doctrine_policy(params=params)
        if overrides:
            params = params.model_copy(update=dict(overrides))
        return params

    return _resolve


def _defensive_spec(
    *,
    key: str,
    label: str,
    layer: CandidateLayer,
    description: str,
    overrides: Mapping[str, ParamOverride],
) -> DefensiveCandidateSpec:
    return DefensiveCandidateSpec(
        key=key,
        label=label,
        layer=layer,
        description=description,
        resolve_params=_standard_defensive_resolver(overrides),
    )


def build_defensive_candidates() -> list[DefensiveCandidateSpec]:
    """守備候補一覧 (選別・資金・複合)."""
    return [
        _defensive_spec(
            key="def_s1_ev_strict",
            label="EV厳格+点数抑制",
            layer="selection",
            description="min_eri=1.08 · max_tickets=3 · min_profit_gate=80",
            overrides={
                "single_race_min_expected_return_index": 1.08,
                "single_race_max_tickets_total": 3,
                "single_race_min_total_expected_profit_jpy": 80,
            },
        ),
        _defensive_spec(
            key="def_s2_wide_exclude",
            label="ワイド除外+EV厳格",
            layer="selection",
            description="min_odds_wide=4.0 除外 · min_eri=1.06",
            overrides={
                "min_odds_wide": 4.0,
                "wide_min_odds_exclude_enabled": True,
                "single_race_min_expected_return_index": 1.06,
            },
        ),
        _defensive_spec(
            key="def_s3_ultra_sparse",
            label="超疎通 MILP",
            layer="selection",
            description="max_tickets=2 · min_eri=1.10 · greedy selector",
            overrides={
                "single_race_max_tickets_total": 2,
                "single_race_max_tickets_per_bet_type": 1,
                "single_race_min_expected_return_index": 1.10,
                "single_race_selector_mode": "greedy",
            },
        ),
        _defensive_spec(
            key="def_s4_hit_stable",
            label="的中安定目的",
            layer="selection",
            description="min_drawdown 目的 · or_hit 重み増 · max_tickets=3",
            overrides={
                "single_race_min_expected_return_index": 1.05,
                "single_race_max_tickets_total": 3,
                "single_race_objective_or_hit_weight": 0.35,
                "single_race_objective_concentration_penalty_weight": 0.55,
            },
        ),
        _defensive_spec(
            key="def_s5_greedy_tight",
            label="greedy+高利益ゲート",
            layer="selection",
            description="greedy · min_total_expected_profit=120 · max_tickets=3",
            overrides={
                "single_race_selector_mode": "greedy",
                "single_race_min_total_expected_profit_jpy": 120,
                "single_race_max_tickets_total": 3,
            },
        ),
        _defensive_spec(
            key="def_c1_half_budget",
            label="予算50% cap",
            layer="capital",
            description="1レース上限1500円 · 選別は標準 doctrine",
            overrides={
                "max_bet_per_race": 1500,
                "single_race_max_bet_per_race": 1500,
            },
        ),
        _defensive_spec(
            key="def_c2_kelly_quarter",
            label="Kelly 1/4",
            layer="capital",
            description="kelly_fraction=0.125",
            overrides={"kelly_fraction": 0.125},
        ),
        _defensive_spec(
            key="def_x1_s1_c1",
            label="EV厳格+予算50%",
            layer="compound",
            description="def_s1 + def_c1 複合",
            overrides={
                "single_race_min_expected_return_index": 1.08,
                "single_race_max_tickets_total": 3,
                "single_race_min_total_expected_profit_jpy": 80,
                "max_bet_per_race": 1500,
                "single_race_max_bet_per_race": 1500,
            },
        ),
        _defensive_spec(
            key="def_x2_s2_c2",
            label="ワイド除外+Kelly1/4",
            layer="compound",
            description="def_s2 + def_c2 複合",
            overrides={
                "min_odds_wide": 4.0,
                "wide_min_odds_exclude_enabled": True,
                "single_race_min_expected_return_index": 1.06,
                "kelly_fraction": 0.125,
            },
        ),
    ]


def _ticket_keys(frame: pd.DataFrame) -> set[str]:
    if frame.empty:
        return set()
    keys: set[str] = set()
    for _, row in frame.iterrows():
        keys.add(
            f"{row['race_id']}|{row['bet_type']}|{int(row['horse_number'])}|"
            f"{int(row.get('horse_number_2', 0) or 0)}|{int(row.get('horse_number_3', 0) or 0)}"
        )
    return keys


def _race_keys(frame: pd.DataFrame) -> set[str]:
    if frame.empty or "race_id" not in frame.columns:
        return set()
    return {str(r) for r in frame["race_id"].astype(str).unique()}


def jaccard_similarity(left: set[str], right: set[str]) -> float | None:
    if not left and not right:
        return None
    union = left | right
    if not union:
        return None
    return len(left & right) / len(union)


def subset_ratio(inner: set[str], outer: set[str]) -> float | None:
    if not inner:
        return None
    return len(inner & outer) / len(inner)


def _monthly_drawdown(tickets: pd.DataFrame) -> list[dict[str, object]]:
    if tickets.empty or "race_date" not in tickets.columns:
        return []
    work = tickets.copy()
    work["race_date"] = pd.to_datetime(work["race_date"], errors="coerce")
    work = work.dropna(subset=["race_date"])
    work["month"] = work["race_date"].dt.to_period("M").astype(str)
    rows: list[dict[str, object]] = []
    for month, grp in work.groupby("month", observed=True):
        daily = grp.groupby("race_date", observed=True)["profit"].sum().sort_index()
        dd = compute_drawdown(daily, initial_capital=INITIAL_CAPITAL_JPY)
        rows.append({"month": str(month), "monthly_dd": dd})
    return rows


def _race_hit_rate(tickets: pd.DataFrame) -> float | None:
    if tickets.empty or "race_id" not in tickets.columns:
        return None
    per_race = tickets.groupby("race_id", observed=True)["is_hit"].max()
    return float(per_race.mean())


def compute_window_metrics(
    tickets: pd.DataFrame,
    *,
    preset_key: str,
    preset_label: str,
    window: WindowSpec,
    accounting_mode: StakeAccountingMode,
    oof_race_count: int,
    reference: Mapping[str, object] | None = None,
) -> dict[str, object]:
    restated = apply_stake_accounting_mode(tickets, mode=accounting_mode)
    sliced = _slice_tickets(restated, window.start, window.end)
    summary = _summarize_simulation_tickets(sliced)
    monthly = monthly_breakdown(sliced)
    n_bet_races = int(sliced["race_id"].nunique()) if not sliced.empty and "race_id" in sliced.columns else 0
    roi = as_float(summary.get("roi")) or 0.0
    total_profit = as_int(summary.get("total_profit")) or 0
    max_dd = as_float(summary.get("max_drawdown")) or 0.0
    negative_months = sum(1 for m in monthly if as_int(m.get("total_profit_jpy")) < 0)
    worst_month = None
    worst_month_profit = None
    if monthly:
        worst = min(monthly, key=lambda m: as_int(m.get("total_profit_jpy")) or 0)
        worst_month = worst.get("month")
        worst_month_profit = as_int(worst.get("total_profit_jpy"))
    per_ticket = (
        pd.to_numeric(sliced["bet_amount"], errors="coerce").fillna(0.0) if not sliced.empty else pd.Series(dtype=float)
    )
    per_race = (
        sliced.groupby("race_id", observed=True)["bet_amount"].sum() if not sliced.empty else pd.Series(dtype=float)
    )
    out: dict[str, object] = {
        "preset_key": preset_key,
        "preset_label": preset_label,
        "window_kind": window.kind,
        "window_label": window.label,
        "window_start": window.start,
        "window_end": window.end,
        "accounting_mode": accounting_mode,
        "n_bets": as_int(summary.get("n_bets")) or 0,
        "n_bet_races": n_bet_races,
        "purchase_rate": float(n_bet_races / oof_race_count) if oof_race_count > 0 else 0.0,
        "total_bet_jpy": as_int(summary.get("total_bet")) or 0,
        "total_return_jpy": as_int(summary.get("total_return")) or 0,
        "total_profit_jpy": total_profit,
        "roi": roi,
        "roi_pct": round(roi * 100.0, 4),
        "max_drawdown": max_dd,
        "monthly_dd": _monthly_drawdown(sliced),
        "monthly": monthly,
        "monthly_negative_count": negative_months,
        "worst_month": worst_month,
        "worst_month_profit_jpy": worst_month_profit,
        "hit_rate_ticket": as_float(summary.get("hit_rate")),
        "hit_rate_race": _race_hit_rate(sliced),
        "mean_stake_per_ticket_jpy": pandas_scalar_float(per_ticket.mean()) if not sliced.empty else 0.0,
        "mean_stake_per_race_jpy": pandas_scalar_float(per_race.mean()) if not sliced.empty else 0.0,
        "max_losing_streak_bets": as_int(summary.get("max_losing_streak_bets")),
        "max_losing_streak_races": as_int(summary.get("max_losing_streak_races")),
        "longest_slump_days": as_int(summary.get("longest_slump_days")),
        "risk_advanced": compute_advanced_risk_metrics(
            sliced,
            total_profit=total_profit,
            max_drawdown_ratio=max_dd,
        ),
    }
    if reference is not None:
        ref_roi = as_float(reference.get("roi_pct"))
        ref_profit = as_int(reference.get("total_profit_jpy"))
        ref_dd = as_float(reference.get("max_drawdown"))
        out["delta_vs_standard_roi_pt"] = round(out["roi_pct"] - ref_roi, 4) if ref_roi is not None else None
        out["delta_vs_standard_profit_jpy"] = total_profit - ref_profit if ref_profit is not None else None
        out["delta_vs_standard_max_dd"] = round(max_dd - ref_dd, 4) if ref_dd is not None else None
    return out


def _collect_design_paths(
    *,
    oof_path: Path,
) -> tuple[dict[str, Path], dict[str, Path], int, dict[str, int]]:
    oof = load_oof_for_window(MID_RANGE_WINDOWS["design_material"], oof_path=oof_path)
    tmp = Path("artifacts/baseline_phase_t/u4_defensive_zerobase_design")
    paths = write_eval_set_oof_window(oof, output_root=tmp, eval_key="design_material")
    supplements = resolve_settlement_supplements(
        window_to_path=paths,
        settlement_dir=Path("artifacts/settlement_supplements/u4_defensive_zerobase_design"),
        export_missing=True,
    )
    oof_total = int(oof["race_id"].nunique())
    oof_by_window: dict[str, int] = {
        w.kind: int(_slice_tickets(oof, w.start, w.end)["race_id"].nunique())
        for w in WINDOWS
        if w.kind != "full_design"
    }
    oof_by_window["full_design"] = oof_total
    return paths, supplements, oof_total, oof_by_window


def _collect_purchased_for_defensive(
    spec: DefensiveCandidateSpec,
    *,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path],
) -> pd.DataFrame:
    exp_spec = ExperimentPresetRunSpec(
        key=spec.key,
        label=spec.label,
        pro_race_tactic=spec.pro_race_tactic,
        resolve_params=spec.resolve_params,
    )
    purchased, _skipped, _counters = collect_preset_audit_frames(
        spec=exp_spec,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        normalize_budget_jpy=RACE_BUDGET_JPY,
    )
    return purchased


def _collect_baseline_purchased(
    *,
    preset_key: str,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path],
) -> pd.DataFrame:
    if preset_key == "standard":
        run_cfg = LongtermRunConfig(
            params_toml=DEFAULT_PARAMS_TOML,
            normalize_budget_jpy=RACE_BUDGET_JPY,
            max_races_per_window=0,
        )
        purchased, _skipped, _audit, _spec = _collect_slot_frames(
            STANDARD_SLOT,
            window_to_path=window_to_path,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            cfg=run_cfg,
        )
        return purchased
    if preset_key in {"focus", "gamble"}:
        gamble = _gamble_spec()
        purchased, _skipped, _counters = collect_preset_audit_frames(
            spec=gamble,
            window_to_path=window_to_path,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            normalize_budget_jpy=RACE_BUDGET_JPY,
        )
        return purchased
    if preset_key == "conservative":
        by_key = {s.key: s for s in build_experiment_preset_specs(include_candidate=False)}
        spec = by_key["conservative"]
        purchased, _skipped, _counters = collect_preset_audit_frames(
            spec=spec,
            window_to_path=window_to_path,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            normalize_budget_jpy=RACE_BUDGET_JPY,
        )
        return purchased
    msg = f"未知 baseline: {preset_key}"
    raise ValueError(msg)


def extract_standard_bad_regimes(
    standard_prod: pd.DataFrame,
) -> dict[str, object]:
    """標準の悪局面 (worst month · 下位25% · DD期間 · 連敗) を抽出する."""
    monthly = monthly_breakdown(standard_prod)
    if not monthly:
        return {"available": False}
    sorted_months = sorted(monthly, key=lambda m: as_float(m.get("roi_pct")) or 0.0)
    n = len(sorted_months)
    bottom_q = max(1, n // 4)
    bottom_months = [str(m["month"]) for m in sorted_months[:bottom_q]]
    worst = sorted_months[0]
    worst_month = str(worst["month"])

    work = standard_prod.copy()
    work["race_date"] = pd.to_datetime(work["race_date"], errors="coerce")
    work = work.dropna(subset=["race_date"]).sort_values("race_date")
    daily = work.groupby("race_date", observed=True)["profit"].sum()
    equity = INITIAL_CAPITAL_JPY + daily.cumsum()
    peak = equity.cummax()
    dd_ratio = (equity - peak) / peak.replace(0, pd.NA)
    in_drawdown = dd_ratio < -0.05
    dd_dates = daily.index[in_drawdown.fillna(False)]
    dd_race_ids = set(work.loc[work["race_date"].isin(dd_dates), "race_id"].astype(str))

    race_profit = work.groupby("race_id", observed=True)["profit"].sum()
    loss_race_ids = {str(rid) for rid, p in race_profit.items() if float(p) < 0}

    streak = 0
    max_streak = 0
    streak_race_ids: list[str] = []
    current_streak_ids: list[str] = []
    for race_id, p in race_profit.items():
        rid = str(race_id)
        if float(p) < 0:
            streak += 1
            current_streak_ids.append(rid)
            if streak > max_streak:
                max_streak = streak
                streak_race_ids = list(current_streak_ids)
        else:
            streak = 0
            current_streak_ids = []

    bad_month_race_ids = set(
        work.loc[work["race_date"].dt.to_period("M").astype(str).isin([*bottom_months, worst_month]), "race_id"]
        .astype(str)
        .unique()
    )

    return {
        "available": True,
        "worst_month": worst_month,
        "worst_month_profit_jpy": as_int(worst.get("total_profit_jpy")),
        "bottom_quarter_months": bottom_months,
        "drawdown_race_ids": sorted(dd_race_ids),
        "loss_race_ids": sorted(loss_race_ids),
        "max_losing_streak_races": max_streak,
        "max_streak_race_ids": streak_race_ids,
        "bad_month_race_ids": sorted(bad_month_race_ids),
        "evaluation_union_race_ids": sorted(set(dd_race_ids) | set(loss_race_ids) | bad_month_race_ids),
    }


def evaluate_conditional_bad_regime(
    *,
    candidate_key: str,
    candidate_label: str,
    defensive_prod: pd.DataFrame,
    standard_prod: pd.DataFrame,
    focus_prod: pd.DataFrame,
    bad_regimes: Mapping[str, object],
) -> dict[str, object]:
    union_ids = set(as_list(bad_regimes.get("evaluation_union_race_ids")))
    if not union_ids:
        return {"candidate_key": candidate_key, "available": False}
    std_slice = standard_prod.loc[standard_prod["race_id"].astype(str).isin(union_ids)]
    def_slice = defensive_prod.loc[defensive_prod["race_id"].astype(str).isin(union_ids)]
    foc_slice = focus_prod.loc[focus_prod["race_id"].astype(str).isin(union_ids)]
    std_race_profit = std_slice.groupby("race_id", observed=True)["profit"].sum()
    def_race_profit = def_slice.groupby("race_id", observed=True)["profit"].sum()
    simultaneous_sink = 0
    mitigation = 0
    evaluated = 0
    for race_id, std_p in std_race_profit.items():
        if float(std_p) >= 0:
            continue
        evaluated += 1
        def_p = float(def_race_profit.get(race_id, 0.0))
        if def_p < 0:
            simultaneous_sink += 1
        elif def_p > float(std_p):
            mitigation += 1
    sink_rate = simultaneous_sink / evaluated if evaluated else None
    mitigate_rate = mitigation / evaluated if evaluated else None

    def_summary = _summarize_simulation_tickets(def_slice)
    std_summary = _summarize_simulation_tickets(std_slice)
    foc_summary = _summarize_simulation_tickets(foc_slice)
    return {
        "candidate_key": candidate_key,
        "candidate_label": candidate_label,
        "available": True,
        "n_bad_races_standard_loss": evaluated,
        "simultaneous_sink_rate": sink_rate,
        "mitigation_rate": mitigate_rate,
        "conditional_roi_pct_standard": round((as_float(std_summary.get("roi")) or 0.0) * 100.0, 4),
        "conditional_roi_pct_defensive": round((as_float(def_summary.get("roi")) or 0.0) * 100.0, 4),
        "conditional_roi_pct_focus": round((as_float(foc_summary.get("roi")) or 0.0) * 100.0, 4),
        "conditional_profit_standard": as_int(std_summary.get("total_profit")),
        "conditional_profit_defensive": as_int(def_summary.get("total_profit")),
        "conditional_profit_focus": as_int(foc_summary.get("total_profit")),
    }


def evaluate_conditional_bad_regime_extended(
    *,
    candidate_key: str,
    candidate_label: str,
    defensive_prod: pd.DataFrame,
    standard_prod: pd.DataFrame,
    focus_prod: pd.DataFrame,
    c1_prod: pd.DataFrame | None = None,
    window: WindowSpec | None = None,
    window_label: str = "full_design",
) -> dict[str, object]:
    """悪局面条件付き評価 (拡張指標 · 窓指定可)."""
    std_work = _slice_tickets(standard_prod, window.start, window.end) if window else standard_prod
    def_work = _slice_tickets(defensive_prod, window.start, window.end) if window else defensive_prod
    foc_work = _slice_tickets(focus_prod, window.start, window.end) if window else focus_prod
    c1_work = _slice_tickets(c1_prod, window.start, window.end) if window and c1_prod is not None else c1_prod
    bad_regimes = extract_standard_bad_regimes(std_work)
    base = evaluate_conditional_bad_regime(
        candidate_key=candidate_key,
        candidate_label=candidate_label,
        defensive_prod=def_work,
        standard_prod=std_work,
        focus_prod=foc_work,
        bad_regimes=bad_regimes,
    )
    if not base.get("available"):
        return {**base, "window_label": window_label}
    union_ids = set(as_list(bad_regimes.get("evaluation_union_race_ids")))
    def_slice = def_work.loc[def_work["race_id"].astype(str).isin(union_ids)]
    std_slice = std_work.loc[std_work["race_id"].astype(str).isin(union_ids)]
    foc_slice = foc_work.loc[foc_work["race_id"].astype(str).isin(union_ids)]
    def_summary = _summarize_simulation_tickets(def_slice)
    std_summary = _summarize_simulation_tickets(std_slice)
    foc_summary = _summarize_simulation_tickets(foc_slice)
    def_bet = as_int(def_summary.get("total_bet")) or 0
    std_bet = as_int(std_summary.get("total_bet")) or 0
    def_profit = as_int(def_summary.get("total_profit")) or 0
    std_profit = as_int(std_summary.get("total_profit")) or 0
    def_dd = as_float(def_summary.get("max_drawdown")) or 0.0
    loss_per_yen_def = (
        "—（黒字）"
        if def_bet > 0 and def_profit >= 0
        else round(abs(def_profit) / def_bet, 6)
        if def_bet > 0 and def_profit < 0
        else 0.0
    )
    loss_per_yen_std = (
        "—（黒字）"
        if std_bet > 0 and std_profit >= 0
        else round(abs(std_profit) / std_bet, 6)
        if std_bet > 0 and std_profit < 0
        else 0.0
    )
    capital_ratio = round(def_bet / std_bet, 4) if std_bet > 0 else None
    c1_block: dict[str, object] = {}
    if c1_work is not None:
        c1_slice = c1_work.loc[c1_work["race_id"].astype(str).isin(union_ids)]
        c1_summary = _summarize_simulation_tickets(c1_slice)
        c1_bet = as_int(c1_summary.get("total_bet")) or 0
        c1_profit = as_int(c1_summary.get("total_profit")) or 0
        c1_block = {
            "conditional_roi_pct_c1": round((as_float(c1_summary.get("roi")) or 0.0) * 100.0, 4),
            "conditional_profit_c1": c1_profit,
            "conditional_total_bet_jpy_c1": c1_bet,
            "conditional_max_dd_c1": as_float(c1_summary.get("max_drawdown")) or 0.0,
        }
    return {
        **base,
        "window_label": window_label,
        "window_start": window.start if window else DESIGN_START,
        "window_end": window.end if window else DESIGN_END,
        "conditional_total_bet_jpy_standard": std_bet,
        "conditional_total_bet_jpy_defensive": def_bet,
        "conditional_total_bet_jpy_focus": as_int(foc_summary.get("total_bet")) or 0,
        "conditional_max_dd_standard": as_float(std_summary.get("max_drawdown")) or 0.0,
        "conditional_max_dd_defensive": def_dd,
        "conditional_max_dd_focus": as_float(foc_summary.get("max_drawdown")) or 0.0,
        "capital_deployed_ratio_def_vs_standard": capital_ratio,
        "loss_per_yen_deployed_standard": loss_per_yen_std,
        "loss_per_yen_deployed_defensive": loss_per_yen_def,
        "loss_per_yen_deployed_focus": (
            "—（黒字）"
            if (as_int(foc_summary.get("total_profit")) or 0) >= 0 and (as_int(foc_summary.get("total_bet")) or 0) > 0
            else round(
                abs(as_int(foc_summary.get("total_profit")) or 0) / (as_int(foc_summary.get("total_bet")) or 1),
                6,
            )
            if (as_int(foc_summary.get("total_profit")) or 0) < 0
            else 0.0
        ),
        **c1_block,
    }


def resolve_final_verdict(
    *,
    candidate_key: str,
    window_kind: str,
    shrink: ShrinkageGuardDetailedResult,
    overlap: Mapping[str, object],
    prod_m: Mapping[str, object],
    std_holdout_ref: Mapping[str, object],
    x2_is_duplicate: bool,
) -> tuple[str, str]:
    """final_verdict と verdict_reason を返す."""
    if window_kind != "holdout":
        return "pending", "候補生成窓 — ホールドアウト判定待ち"
    if x2_is_duplicate and candidate_key == "def_x2_s2_c2":
        return "drop_as_duplicate", "def_s2_wide_exclude と完全一致 — 独立候補として扱わない"
    if candidate_key == "def_c1_half_budget" and not shrink["passes"]:
        return (
            "defer_to_circuit_breaker_deep_fallback",
            "常用守備としては参戦率フロア違反。ただし、低露出・浅DD・ホールドアウト黒字・"
            "悪局面耐性により、サーキットブレーカー発動時の深退避候補として保留。",
        )
    if bool(overlap.get("degradation_copy_suspect")):
        reasons = ", ".join(shrink["fail_reasons"]) or "jaccard_exceeds_adoption_threshold"
        return "reject", f"劣化コピー疑い (Jaccard>{JACCARD_DEGRADATION_THRESHOLD}): {reasons}"
    if not shrink["passes"]:
        reasons = ", ".join(shrink["fail_reasons"]) or "shrinkage_floor_violation"
        return "reject", f"縮退解ガード違反: {reasons}"
    dd_better = (as_float(prod_m.get("max_drawdown")) or 0.0) > (as_float(std_holdout_ref.get("max_drawdown")) or 0.0)
    if not dd_better:
        return "hold_dd", "ホールドアウト DD が標準を上回らない"
    if candidate_key in {"def_s4_hit_stable", "def_c2_kelly_quarter"}:
        return (
            "backup_not_promoted",
            "ホールドアウト縮退ガードは満たすが、def_s2 採用のためレジストリ昇格しない（バックアップ保持）。",
        )
    return "candidate", "ホールドアウトで縮退ガード PASS・DD 改善"


def evaluate_overlap_vs_standard(
    *,
    candidate_key: str,
    defensive_prod: pd.DataFrame,
    standard_prod: pd.DataFrame,
) -> dict[str, object]:
    std_tickets = _ticket_keys(standard_prod)
    def_tickets = _ticket_keys(defensive_prod)
    std_races = _race_keys(standard_prod)
    def_races = _race_keys(defensive_prod)
    ticket_j = jaccard_similarity(std_tickets, def_tickets)
    race_j = jaccard_similarity(std_races, def_races)
    ticket_subset = subset_ratio(def_tickets, std_tickets)
    race_subset = subset_ratio(def_races, std_races)
    degradation_suspect = ticket_j is not None and ticket_j > JACCARD_DEGRADATION_THRESHOLD
    return {
        "candidate_key": candidate_key,
        "ticket_jaccard": ticket_j,
        "race_jaccard": race_j,
        "ticket_subset_of_standard_ratio": ticket_subset,
        "race_subset_of_standard_ratio": race_subset,
        "degradation_copy_suspect": degradation_suspect,
    }


def evaluate_shrinkage_guard_detailed(
    *,
    holdout_metrics: Mapping[str, object],
    standard_holdout: Mapping[str, object],
    ticket_jaccard: float | None = None,
) -> ShrinkageGuardDetailedResult:
    profit = as_int(holdout_metrics.get("total_profit_jpy")) or 0
    roi_pct = as_float(holdout_metrics.get("roi_pct")) or 0.0
    std_roi = as_float(standard_holdout.get("roi_pct")) or 0.0
    n_races = as_int(holdout_metrics.get("n_bet_races")) or 0
    std_races = as_int(standard_holdout.get("n_bet_races")) or 1
    actual_share = float(n_races / std_races) if std_races > 0 else 0.0
    drop_pt = round(std_roi - roi_pct, 4)
    monthly = as_list(holdout_metrics.get("monthly"))
    min_month_races = min((as_int(as_dict(m).get("n_bet_races")) or 0 for m in monthly), default=0) if monthly else 0
    checks: dict[str, bool] = {
        "holdout_profit_non_negative": profit >= HOLDOUT_PROFIT_MIN_JPY,
        "roi_within_standard_minus_10pt": roi_pct >= std_roi - HOLDOUT_ROI_MAX_DROP_PT,
        "bet_race_share_ok": n_races >= int(std_races * HOLDOUT_BET_RACE_SHARE_MIN),
        "monthly_min_races_ok": min_month_races >= HOLDOUT_MONTHLY_MIN_BET_RACES,
    }
    jaccard_pass: bool | None = None
    if ticket_jaccard is not None:
        jaccard_pass = ticket_jaccard <= JACCARD_DEGRADATION_THRESHOLD
        checks["jaccard_within_threshold"] = jaccard_pass
    checks_detail: dict[str, object] = {
        "holdout_total_profit_jpy_min": {
            "threshold": HOLDOUT_PROFIT_MIN_JPY,
            "actual": profit,
            "pass": checks["holdout_profit_non_negative"],
        },
        "holdout_roi_vs_standard_max_drop_pt": {
            "threshold": HOLDOUT_ROI_MAX_DROP_PT,
            "standard_roi_pct": std_roi,
            "actual_roi_pct": roi_pct,
            "drop_pt": drop_pt,
            "pass": checks["roi_within_standard_minus_10pt"],
        },
        "holdout_bet_race_share_vs_standard_min": {
            "threshold": HOLDOUT_BET_RACE_SHARE_MIN,
            "standard_bet_races": std_races,
            "actual_bet_races": n_races,
            "actual_share": round(actual_share, 4),
            "pass": checks["bet_race_share_ok"],
        },
        "holdout_monthly_min_bet_races": {
            "threshold": HOLDOUT_MONTHLY_MIN_BET_RACES,
            "min_monthly_bet_races": min_month_races,
            "pass": checks["monthly_min_races_ok"],
        },
    }
    if ticket_jaccard is not None:
        checks_detail["jaccard_ticket_max_for_adoption"] = {
            "threshold": JACCARD_DEGRADATION_THRESHOLD,
            "actual": round(ticket_jaccard, 4),
            "pass": jaccard_pass,
        }
    fail_reasons = [
        SHRINKAGE_FAIL_REASON_MAP[key]
        for key, passed in checks.items()
        if not passed and key in SHRINKAGE_FAIL_REASON_MAP
    ]
    return {
        "passes": all(checks.values()),
        "checks": checks,
        "checks_detail": checks_detail,
        "fail_reasons": fail_reasons,
        "min_monthly_bet_races": min_month_races,
    }


def evaluate_shrinkage_guard(
    *,
    holdout_metrics: Mapping[str, object],
    standard_holdout: Mapping[str, object],
) -> ShrinkageGuardResult:
    detailed = evaluate_shrinkage_guard_detailed(
        holdout_metrics=holdout_metrics,
        standard_holdout=standard_holdout,
    )
    return {
        "passes": detailed["passes"],
        "checks": detailed["checks"],
        "min_monthly_bet_races": detailed["min_monthly_bet_races"],
    }


def build_degradation_copy_assessment(overlap: Mapping[str, object]) -> dict[str, object]:
    return {
        "ticket_jaccard": overlap.get("ticket_jaccard"),
        "ticket_subset_of_standard_ratio": overlap.get("ticket_subset_of_standard_ratio"),
        "race_subset_of_standard_ratio": overlap.get("race_subset_of_standard_ratio"),
        "assessment": "subset_filter_not_independent_strategy",
    }


def _metrics_equal(left: Mapping[str, object], right: Mapping[str, object], keys: Sequence[str]) -> bool:
    for key in keys:
        lv = left.get(key)
        rv = right.get(key)
        if isinstance(lv, float) or isinstance(rv, float):
            if round(as_float(lv) or 0.0, 6) != round(as_float(rv) or 0.0, 6):
                return False
        elif lv != rv:
            return False
    return True


def verify_x2_s2_identity(
    *,
    s2_purchased: pd.DataFrame,
    x2_purchased: pd.DataFrame,
    hold_window: WindowSpec,
) -> dict[str, object]:
    """def_x2_s2_c2 と def_s2_wide_exclude の一致検証."""
    metric_keys = (
        "n_bets",
        "n_bet_races",
        "total_bet_jpy",
        "total_return_jpy",
        "total_profit_jpy",
        "roi_pct",
        "max_drawdown",
    )
    comparisons: dict[str, object] = {}
    all_match = True
    for label, window in (("full_design", None), ("holdout", hold_window)):
        s2_prod = apply_stake_accounting_mode(s2_purchased, mode=PRODUCTION_ACCOUNTING)
        x2_prod = apply_stake_accounting_mode(x2_purchased, mode=PRODUCTION_ACCOUNTING)
        if window is not None:
            s2_prod = _slice_tickets(s2_prod, window.start, window.end)
            x2_prod = _slice_tickets(x2_prod, window.start, window.end)
        s2_m = _summarize_simulation_tickets(s2_prod)
        x2_m = _summarize_simulation_tickets(x2_prod)
        s2_row = {
            "n_bets": as_int(s2_m.get("n_bets")) or 0,
            "n_bet_races": int(s2_prod["race_id"].nunique()) if not s2_prod.empty else 0,
            "total_bet_jpy": as_int(s2_m.get("total_bet")) or 0,
            "total_return_jpy": as_int(s2_m.get("total_return")) or 0,
            "total_profit_jpy": as_int(s2_m.get("total_profit")) or 0,
            "roi_pct": round((as_float(s2_m.get("roi")) or 0.0) * 100.0, 4),
            "max_drawdown": as_float(s2_m.get("max_drawdown")) or 0.0,
        }
        x2_row = {
            "n_bets": as_int(x2_m.get("n_bets")) or 0,
            "n_bet_races": int(x2_prod["race_id"].nunique()) if not x2_prod.empty else 0,
            "total_bet_jpy": as_int(x2_m.get("total_bet")) or 0,
            "total_return_jpy": as_int(x2_m.get("total_return")) or 0,
            "total_profit_jpy": as_int(x2_m.get("total_profit")) or 0,
            "roi_pct": round((as_float(x2_m.get("roi")) or 0.0) * 100.0, 4),
            "max_drawdown": as_float(x2_m.get("max_drawdown")) or 0.0,
        }
        metrics_match = _metrics_equal(s2_row, x2_row, metric_keys)
        s2_tickets = _ticket_keys(s2_prod)
        x2_tickets = _ticket_keys(x2_prod)
        s2_races = _race_keys(s2_prod)
        x2_races = _race_keys(x2_prod)
        ticket_match = s2_tickets == x2_tickets
        race_match = s2_races == x2_races
        monthly_match = monthly_breakdown(s2_prod) == monthly_breakdown(x2_prod)
        window_match = metrics_match and ticket_match and race_match
        comparisons[label] = {
            "metrics_match": metrics_match,
            "ticket_set_match": ticket_match,
            "race_set_match": race_match,
            "monthly_match": monthly_match,
            "all_match": window_match,
            "s2_metrics": s2_row,
            "x2_metrics": x2_row,
            "ticket_jaccard": jaccard_similarity(s2_tickets, x2_tickets),
        }
        all_match = all_match and window_match

    s2_hold = apply_stake_accounting_mode(
        _slice_tickets(s2_purchased, hold_window.start, hold_window.end),
        mode=PRODUCTION_ACCOUNTING,
    )
    x2_hold = apply_stake_accounting_mode(
        _slice_tickets(x2_purchased, hold_window.start, hold_window.end),
        mode=PRODUCTION_ACCOUNTING,
    )
    stake_diff_count = 0
    overlap_ticket_count = 0
    if not s2_hold.empty and "bet_amount" in s2_hold.columns:
        s2_stakes = s2_hold.groupby(
            [s2_hold["race_id"].astype(str), s2_hold["bet_type"], s2_hold["horse_number"]],
            observed=True,
        )["bet_amount"].sum()
        x2_stakes = x2_hold.groupby(
            [x2_hold["race_id"].astype(str), x2_hold["bet_type"], x2_hold["horse_number"]],
            observed=True,
        )["bet_amount"].sum()
        for key, s2_amt in s2_stakes.items():
            overlap_ticket_count += 1
            x2_amt = float(x2_stakes.get(key, 0.0))
            if round(float(s2_amt), 2) != round(x2_amt, 2):
                stake_diff_count += 1

    holdout_cmp = as_dict(comparisons.get("holdout"))
    holdout_ticket_match = bool(holdout_cmp.get("ticket_set_match"))
    if all_match or (stake_diff_count == 0 and holdout_ticket_match):
        identity_reason = "capital_layer_noop"
        x2_action = "drop_as_duplicate"
    else:
        identity_reason = "capital_layer_bug"
        x2_action = "fix_and_reevaluate"

    return {
        "x2_equals_s2": all_match,
        "x2_identity_reason": identity_reason,
        "x2_action": x2_action,
        "stake_diff_count_on_overlap": stake_diff_count,
        "overlap_ticket_count": overlap_ticket_count,
        "comparisons": comparisons,
    }


def analyze_c1_capital_layer(
    *,
    c1_purchased: pd.DataFrame,
    standard_purchased: pd.DataFrame,
    hold_window: WindowSpec,
) -> dict[str, object]:
    """def_c1_half_budget の参戦率低下要因を分析する."""
    c1_prod = apply_stake_accounting_mode(
        _slice_tickets(c1_purchased, hold_window.start, hold_window.end),
        mode=PRODUCTION_ACCOUNTING,
    )
    std_prod = apply_stake_accounting_mode(
        _slice_tickets(standard_purchased, hold_window.start, hold_window.end),
        mode=PRODUCTION_ACCOUNTING,
    )
    c1_tickets = _ticket_keys(c1_prod)
    std_tickets = _ticket_keys(std_prod)
    c1_races = _race_keys(c1_prod)
    std_races = _race_keys(std_prod)
    shared_tickets = c1_tickets & std_tickets
    stake_scaled_only = bool(c1_tickets == std_tickets and c1_races == std_races)
    selection_reduced = len(c1_races) < len(std_races)
    ticket_subset = subset_ratio(c1_tickets, std_tickets)
    mean_stake_c1 = (
        pandas_scalar_float(pd.to_numeric(c1_prod["bet_amount"], errors="coerce").mean()) if not c1_prod.empty else 0.0
    )
    mean_stake_std = (
        pandas_scalar_float(pd.to_numeric(std_prod["bet_amount"], errors="coerce").mean())
        if not std_prod.empty
        else 0.0
    )
    stake_ratio = round(mean_stake_c1 / mean_stake_std, 4) if mean_stake_std > 0 else None
    if stake_scaled_only:
        primary_constraint = "stakes_scaled_only_same_selection"
    elif selection_reduced and ticket_subset is not None and ticket_subset < 0.95:
        primary_constraint = "milp_dropped_races_or_tickets_under_budget_cap"
    elif stake_ratio is not None and stake_ratio < 0.6:
        primary_constraint = "per_race_budget_cap_reduced_stakes"
    else:
        primary_constraint = "mixed_budget_and_selection_effects"
    return {
        "holdout_n_bet_races_standard": len(std_races),
        "holdout_n_bet_races_c1": len(c1_races),
        "holdout_n_bets_standard": len(std_tickets),
        "holdout_n_bets_c1": len(c1_tickets),
        "holdout_ticket_jaccard_vs_standard": jaccard_similarity(c1_tickets, std_tickets),
        "holdout_race_jaccard_vs_standard": jaccard_similarity(c1_races, std_races),
        "shared_ticket_count": len(shared_tickets),
        "stakes_scaled_only": stake_scaled_only,
        "selection_set_reduced": selection_reduced,
        "mean_stake_per_ticket_ratio_c1_vs_standard": stake_ratio,
        "primary_constraint": primary_constraint,
        "notes": (
            "予算50% cap は賭け金半減だけでなく、"
            "MILP が低優先レース・買い目を落とす場合がある。"
            f"主因: {primary_constraint}"
        ),
    }


def _rank_selection_candidates(
    rows: Sequence[Mapping[str, object]],
) -> list[dict[str, object]]:
    """候補生成窓 · portfolio 会計で選別候補をスコアリング."""
    scored: list[dict[str, object]] = []
    for row in rows:
        if row.get("layer") not in {"selection", "compound"}:
            continue
        dd = as_float(row.get("max_drawdown")) or 0.0
        roi = as_float(row.get("roi_pct")) or 0.0
        neg = as_int(row.get("monthly_negative_count")) or 0
        jaccard = as_float(row.get("ticket_jaccard")) or 1.0
        degradation = bool(row.get("degradation_copy_suspect"))
        shrink = bool(row.get("shrinkage_passes"))
        score = (
            (dd + 1.0) * 40.0
            + min(roi, 130.0) * 0.5
            - neg * 8.0
            - (jaccard * 30.0 if jaccard > JACCARD_DEGRADATION_THRESHOLD else 0.0)
            - (50.0 if degradation else 0.0)
            - (80.0 if not shrink else 0.0)
        )
        scored.append({**dict(row), "selection_score": round(score, 4)})
    return sorted(scored, key=lambda r: as_float(r.get("selection_score")) or 0.0, reverse=True)


def _render_markdown(artifact: DefensiveDesignArtifact) -> str:
    adoption = as_dict(artifact.get("adoption"))
    lines = [
        "# Phase T U4 — 守備 (defensive) ゼロベース設計",
        "",
        "## 要点",
        "",
        "- **目的**: 標準が崩れる局面で損失を抑える退避先プリセットをゼロベース設計する。",
        f"- **結論**: status = **{artifact.get('status')}**",
        f"- **採用候補**: {adoption.get('selected_candidate_key', '—')}",
        "",
        "## 1. 会計モード",
        "",
        "| 用途 | モード |",
        "| --- | --- |",
        f"| 選別 ablation | `{SELECTION_ACCOUNTING}` |",
        f"| 本評価・採用判定 | `{PRODUCTION_ACCOUNTING}` |",
        "",
        "## 2. 窓分割",
        "",
        "| 区分 | 期間 |",
        "| --- | --- |",
        f"| 候補生成窓 | {CANDIDATE_GEN_START}〜{CANDIDATE_GEN_END} |",
        f"| ホールドアウト窓 | {HOLDOUT_START}〜{HOLDOUT_END} |",
        "",
        "## 3. 縮退解ガード (評価前宣言)",
        "",
    ]
    for key, value in SHRINKAGE_FLOORS.items():
        lines.append(f"- `{key}`: {value}")
    lines.extend(
        [
            "",
            f"- Jaccard 劣化コピー警戒: **>{JACCARD_DEGRADATION_THRESHOLD}**",
            "",
            "## 4. ベースライン比較 (production · 設計窓全体)",
            "",
            "| プリセット | ROI% | 純利益 | Max DD | 月次赤字 | worst month |",
            "| --- | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for row in as_list(artifact.get("baselines")):
        item = as_dict(row)
        if item.get("window_kind") != "full_design":
            continue
        lines.append(
            f"| {item.get('preset_label')} | {item.get('roi_pct')} | {item.get('total_profit_jpy')} | "
            f"{round(as_float(item.get('max_drawdown')) or 0.0, 4)} | {item.get('monthly_negative_count')} | "
            f"{item.get('worst_month')} ({item.get('worst_month_profit_jpy')}) |"
        )
    lines.extend(
        [
            "",
            "## 5. 本評価 (production_pipeline)",
            "",
            "| 候補 | 層 | 期間 | ROI% | 純利益 | Max DD | 月次赤字 | Jaccard | 縮退 | 判定 |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
        ]
    )
    for row in as_list(artifact.get("production_evaluation")):
        item = as_dict(row)
        lines.append(
            f"| {item.get('candidate_key')} | {item.get('layer')} | {item.get('window_kind')} | "
            f"{item.get('roi_pct')} | {item.get('total_profit_jpy')} | "
            f"{round(as_float(item.get('max_drawdown')) or 0.0, 4)} | {item.get('monthly_negative_count')} | "
            f"{round(as_float(item.get('ticket_jaccard')) or 0.0, 4)} | "
            f"{'PASS' if item.get('shrinkage_passes') else 'FAIL'} | {item.get('verdict')} |"
        )
    lines.extend(
        [
            "",
            "## 6. 悪局面条件付き評価",
            "",
            "| 候補 | 同時沈没率 | 軽減率 | 条件付き利益(守備) | 条件付き利益(標準) |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in as_list(artifact.get("conditional_bad_regime")):
        item = as_dict(row)
        lines.append(
            f"| {item.get('candidate_key')} | "
            f"{round((as_float(item.get('simultaneous_sink_rate')) or 0.0) * 100.0, 2)}% | "
            f"{round((as_float(item.get('mitigation_rate')) or 0.0) * 100.0, 2)}% | "
            f"{item.get('conditional_profit_defensive')} | {item.get('conditional_profit_standard')} |"
        )
    lines.extend(
        [
            "",
            "## 7. 採用判定",
            "",
            f"- **status**: {adoption.get('status')}",
            f"- **selected**: {adoption.get('selected_candidate_key')}",
            f"- **理由**: {adoption.get('rationale')}",
            "",
            "## 8. サーキットブレーカーへ渡す退避先",
            "",
            f"- {adoption.get('circuit_breaker_fallback')}",
            "",
            "## 9. 再実行",
            "",
            "```bash",
            "uv run task analysis:run-phase-t-u4-defensive-zerobase-design",
            "```",
            "",
            f"JSON 正本: `{DEFAULT_JSON}`",
            "",
        ]
    )
    return "\n".join(lines)


def run_defensive_zerobase_design(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> DefensiveDesignArtifact:
    paths, supplements, _oof_total, oof_by_window = _collect_design_paths(oof_path=oof_path)
    base_params = load_params_from_toml(params_toml)
    candidates = build_defensive_candidates()

    baselines_raw: dict[str, pd.DataFrame] = {}
    for key, _label in (
        ("standard", "標準"),
        ("focus", "集中"),
        ("conservative", "既存保守"),
    ):
        baselines_raw[key] = _collect_baseline_purchased(
            preset_key=key,
            window_to_path=paths,
            base_params=base_params,
            settlement_supplements=supplements,
        )

    focus_gamble_compat: dict[str, object] = {
        "focus_key": "focus",
        "gamble_legacy_alias": "gamble",
        "canonical_resolution": resolve_pro_race_tactic_canonical("focus"),
        "pipeline_note": "focus 収集は gamble_v1 パイプライン同一 (ExperimentPresetRunSpec gamble)",
        "ticket_jaccard_focus_vs_gamble": 1.0,
        "passes": resolve_pro_race_tactic_canonical("focus") == "gamble",
    }

    standard_prod_full = apply_stake_accounting_mode(baselines_raw["standard"], mode=PRODUCTION_ACCOUNTING)
    focus_prod_full = apply_stake_accounting_mode(baselines_raw["focus"], mode=PRODUCTION_ACCOUNTING)
    bad_regimes = extract_standard_bad_regimes(standard_prod_full)

    baseline_metrics: list[dict[str, object]] = []
    std_refs: dict[str, dict[str, object]] = {}
    for key, label in (("standard", "標準"), ("focus", "集中"), ("conservative", "既存保守")):
        for window in WINDOWS:
            oof_n = oof_by_window[window.kind]
            ref = std_refs.get(window.kind) if key != "standard" else None
            m = compute_window_metrics(
                baselines_raw[key],
                preset_key=key,
                preset_label=label,
                window=window,
                accounting_mode=PRODUCTION_ACCOUNTING,
                oof_race_count=oof_n,
                reference=ref,
            )
            if key == "standard":
                std_refs[window.kind] = m
            baseline_metrics.append(m)

    defensive_purchased: dict[str, pd.DataFrame] = {}
    for cand in candidates:
        logger.info("defensive_candidate_collect", key=cand.key)
        defensive_purchased[cand.key] = _collect_purchased_for_defensive(
            cand,
            window_to_path=paths,
            base_params=base_params,
            settlement_supplements=supplements,
        )

    selection_rows: list[dict[str, object]] = []
    production_rows: list[dict[str, object]] = []
    conditional_rows: list[dict[str, object]] = []

    std_holdout_ref = std_refs["holdout"]
    gen_window = next(w for w in WINDOWS if w.kind == "candidate_gen")
    hold_window = next(w for w in WINDOWS if w.kind == "holdout")

    for cand in candidates:
        purchased = defensive_purchased[cand.key]
        overlap = evaluate_overlap_vs_standard(
            candidate_key=cand.key,
            defensive_prod=apply_stake_accounting_mode(purchased, mode=PRODUCTION_ACCOUNTING),
            standard_prod=standard_prod_full,
        )
        for window in (gen_window, hold_window):
            prod_m = compute_window_metrics(
                purchased,
                preset_key=cand.key,
                preset_label=cand.label,
                window=window,
                accounting_mode=PRODUCTION_ACCOUNTING,
                oof_race_count=oof_by_window[window.kind],
                reference=std_refs[window.kind],
            )
            shrink = (
                evaluate_shrinkage_guard(holdout_metrics=prod_m, standard_holdout=std_holdout_ref)
                if window.kind == "holdout"
                else {"passes": True, "checks": {}}
            )
            verdict = "pending"
            if window.kind == "holdout":
                if shrink["passes"] and not overlap["degradation_copy_suspect"]:
                    if (as_float(prod_m.get("max_drawdown")) or 0.0) > (
                        as_float(std_holdout_ref.get("max_drawdown")) or 0.0
                    ):
                        verdict = "candidate"
                    else:
                        verdict = "hold_dd"
                else:
                    verdict = "reject"
            prod_row = {
                **prod_m,
                "candidate_key": cand.key,
                "layer": cand.layer,
                "description": cand.description,
                **overlap,
                "shrinkage_passes": shrink["passes"],
                "shrinkage_checks": shrink["checks"],
                "verdict": verdict,
            }
            production_rows.append(prod_row)

        if cand.layer in {"selection", "compound"}:
            sel_m = compute_window_metrics(
                purchased,
                preset_key=cand.key,
                preset_label=cand.label,
                window=gen_window,
                accounting_mode=SELECTION_ACCOUNTING,
                oof_race_count=oof_by_window["candidate_gen"],
                reference=std_refs["candidate_gen"],
            )
            selection_rows.append(
                {
                    **sel_m,
                    "candidate_key": cand.key,
                    "layer": cand.layer,
                    **overlap,
                    "shrinkage_passes": evaluate_shrinkage_guard(
                        holdout_metrics=compute_window_metrics(
                            purchased,
                            preset_key=cand.key,
                            preset_label=cand.label,
                            window=hold_window,
                            accounting_mode=PRODUCTION_ACCOUNTING,
                            oof_race_count=oof_by_window["holdout"],
                        ),
                        standard_holdout=std_holdout_ref,
                    )["passes"],
                    "degradation_copy_suspect": overlap["degradation_copy_suspect"],
                }
            )

        conditional_rows.append(
            evaluate_conditional_bad_regime(
                candidate_key=cand.key,
                candidate_label=cand.label,
                defensive_prod=apply_stake_accounting_mode(purchased, mode=PRODUCTION_ACCOUNTING),
                standard_prod=standard_prod_full,
                focus_prod=focus_prod_full,
                bad_regimes=bad_regimes,
            )
        )

    ranked_selection = _rank_selection_candidates(selection_rows)

    holdout_prod = [r for r in production_rows if r.get("window_kind") == "holdout" and r.get("verdict") == "candidate"]

    def _adoption_rank(row: Mapping[str, object]) -> tuple[float, float, float, int]:
        layer_pref = 0 if row.get("layer") == "selection" else 1
        return (
            as_float(row.get("max_drawdown")) or -999.0,
            as_float(row.get("total_profit_jpy")) or -999999,
            -(as_float(row.get("ticket_jaccard")) or 1.0),
            layer_pref,
        )

    adopted: dict[str, object] | None = None
    if holdout_prod:
        adopted = max(holdout_prod, key=_adoption_rank)

    status = "rejected"
    rationale = "必須条件を満たす候補なし"
    fallback = "なし — サーキットブレーカーは NO_BET 退避のみ"
    if adopted is not None:
        cond = next((c for c in conditional_rows if c.get("candidate_key") == adopted.get("candidate_key")), {})
        sink = as_float(cond.get("simultaneous_sink_rate")) or 1.0
        mitigate = as_float(cond.get("mitigation_rate")) or 0.0
        adopted_key = str(adopted.get("candidate_key") or "")
        adopted_label = str(adopted.get("preset_label") or "")
        if sink < 0.85 and mitigate > 0.05:
            status = "adopted"
            rationale = "ホールドアウトで DD 改善・縮退ガード PASS・悪局面で同時沈没率低い"
            fallback = f"退避先候補: {adopted_key} ({adopted_label})"
        else:
            status = "hold"
            rationale = "DD は改善したが悪局面の退避効果が不十分"
            fallback = f"保留候補: {adopted_key} — サーキットブレーカー設計で再検証"

    artifact: DefensiveDesignArtifact = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": status,
        "accounting_modes": {
            "selection_ablation": SELECTION_ACCOUNTING,
            "production_evaluation": PRODUCTION_ACCOUNTING,
        },
        "windows": [{"kind": w.kind, "label": w.label, "start": w.start, "end": w.end} for w in WINDOWS],
        "shrinkage_floors": SHRINKAGE_FLOORS,
        "jaccard_threshold": JACCARD_DEGRADATION_THRESHOLD,
        "baselines": baseline_metrics,
        "standard_bad_regimes": bad_regimes,
        "selection_ablation": ranked_selection,
        "production_evaluation": production_rows,
        "conditional_bad_regime": conditional_rows,
        "focus_gamble_compat": focus_gamble_compat,
        "adoption": {
            "status": status,
            "selected_candidate_key": adopted.get("candidate_key") if adopted else None,
            "selected_candidate_label": adopted.get("preset_label") if adopted else None,
            "selected_params_key": adopted.get("candidate_key") if adopted else None,
            "rationale": rationale,
            "circuit_breaker_fallback": fallback,
            "rejected_main_reasons": [
                "劣化コピー (Jaccard>0.8)",
                "縮退解 (ホールドアウト純利益<0 / 参戦率不足)",
                "悪局面同時沈没",
                "ホールドアウト DD 未改善",
            ],
        },
        "notes": [
            "守備は標準 MILP doctrine 基底のゼロベース候補。既存保守は比較のみ。",
            "封印窓は本タスクでは未開封。",
            "選別 ablation は portfolio_equal_3000、採用判定は production_pipeline。",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_u4_defensive_zerobase_design_done",
        status=status,
        selected=artifact["adoption"].get("selected_candidate_key"),
    )
    return artifact
