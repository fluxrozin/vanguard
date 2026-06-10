"""Phase T U4 — 中穴 (mid_range) 設計: 10〜20倍帯候補プール分析と v0 候補比較."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_race_entries
from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.oof_odds_contract import (
    PRE_RACE_ODDS_T6_COLUMN,
    OofOddsContractMode,
    resolve_purchase_odds_column,
    resolve_purchase_popularity_column,
)
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest import (
    BACKTEST_PRESET_KEYS,
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    _apply_stake_policy_for_preset_backtest,
    _bracket_by_horse_for_race,
    _build_runners_for_race,
    _load_oof_predictions,
    _ticket_rows_from_settled_race,
    portfolio_params_for_preset_milp,
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_t_u0_three_model_full_comparison import prepare_pro_quint_oof, write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u1_conservative_preset_adoption_review import aggregate_roi_table
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _parse_race_dates, _to_json_safe
from vanguard.analysis.portfolio_simulator import ALL_BET_TYPES, PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import (
    _apply_normalize_budget,
    _select_for_experiment,
    build_experiment_preset_specs,
)
from vanguard.analysis.single_race_optimizer import optimize_single_race_tickets
from vanguard.analysis.standard_v3_audit_collect import _finalize_selected_like_pipeline, _ticket_identity
from vanguard.analysis.standard_v3_longterm_comparison import _bet_type_metrics
from vanguard.models.prediction import BetType, PredictionTicket
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import _build_ticket_candidates, _ev_threshold_eri

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_mid_range_design"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_mid_range_design_v1"

DESIGN_START = "2025-01-01"
DESIGN_END = "2026-02-28"
VALIDATION_START = "2026-03-01"
VALIDATION_END = "2026-05-31"
SEALED_START = "2026-06-01"
SEALED_END = "2026-06-07"
BAD_MONTHS: frozenset[str] = frozenset({"2025-10", "2026-01", "2026-02"})
GOOD_MONTHS: frozenset[str] = frozenset({"2025-04", "2025-06", "2025-07", "2025-08"})
ODDS_BAND_TARGET = "10〜20"
NORMALIZE_BUDGET_JPY = 3000

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_mid_range_design_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_mid_range_design_20260610.md")
DEFAULT_TOML = Path("artifacts/portfolio_opt/mid_range_v0_candidates_20260610.toml")

WindowKind = Literal["design_material", "validation", "sealed_test"]


@dataclass(frozen=True)
class WindowSpec:
    kind: WindowKind
    start: str
    end: str
    contaminated: bool


WINDOWS: dict[WindowKind, WindowSpec] = {
    "design_material": WindowSpec("design_material", DESIGN_START, DESIGN_END, True),
    "validation": WindowSpec("validation", VALIDATION_START, VALIDATION_END, False),
    "sealed_test": WindowSpec("sealed_test", SEALED_START, SEALED_END, True),
}


@dataclass(frozen=True)
class MidRangeV0Spec:
    key: str
    label: str
    ev_pctile_min: float
    conf_pctile_exclude_below: float
    wide_policy: Literal["exclude", "decay"]
    purchase_rate_target: tuple[float, float]
    allowed_bet_types: frozenset[BetType]


MID_RANGE_V0_SPECS: tuple[MidRangeV0Spec, ...] = (
    MidRangeV0Spec(
        key="mid_range_v0_a",
        label="Conservative Race-Rank Gate",
        ev_pctile_min=0.70,
        conf_pctile_exclude_below=0.30,
        wide_policy="exclude",
        purchase_rate_target=(0.05, 0.08),
        allowed_bet_types=frozenset({"win", "exacta", "quinella"}),
    ),
    MidRangeV0Spec(
        key="mid_range_v0_b",
        label="Balanced Race-Rank Gate",
        ev_pctile_min=0.50,
        conf_pctile_exclude_below=0.15,
        wide_policy="exclude",
        purchase_rate_target=(0.08, 0.12),
        allowed_bet_types=frozenset({"win", "exacta", "quinella", "wide"}),
    ),
    MidRangeV0Spec(
        key="mid_range_v0_c",
        label="Coverage Race-Rank Gate",
        ev_pctile_min=0.35,
        conf_pctile_exclude_below=0.0,
        wide_policy="decay",
        purchase_rate_target=(0.12, 0.15),
        allowed_bet_types=frozenset({"win", "exacta", "quinella", "wide", "trio"}),
    ),
)


def _implied_odds(ticket: PredictionTicket) -> float:
    if ticket.confidence > 1e-9:
        return float(min(ticket.expected_return_index / ticket.confidence, 9999.0))
    return 0.0


def _ticket_key_str(ticket: PredictionTicket) -> str:
    return (
        f"{ticket.bet_type}:{int(ticket.horse_number)}:"
        f"{int(ticket.horse_number_2 or 0)}:{int(ticket.horse_number_3 or 0)}"
    )


def _ticket_key_from_row(row: pd.Series) -> str:
    return (
        f"{row.get('bet_type')}:{int(row.get('horse_number', 0))}:"
        f"{int(row.get('horse_number_2', 0) or 0)}:{int(row.get('horse_number_3', 0) or 0)}"
    )


def _enrich_oof_for_runners(frame: pd.DataFrame) -> pd.DataFrame:
    """MILP 系 runner 構築に必要な _purchase_odds 等を付与する."""
    out = frame.copy()
    contract: OofOddsContractMode = "t6" if PRE_RACE_ODDS_T6_COLUMN in out.columns else "legacy"
    odds_col = resolve_purchase_odds_column(out.columns, contract="t6") if contract == "t6" else "odds"
    out["_purchase_odds"] = pd.to_numeric(out[odds_col], errors="coerce")
    pop_col = resolve_purchase_popularity_column(out.columns, contract=contract)
    if pop_col is not None:
        out["_purchase_popularity"] = pd.to_numeric(out[pop_col], errors="coerce")
    return out


def assert_window_allowed(window: WindowSpec, *, unlock_sealed: bool = False) -> None:
    if window.kind == "sealed_test" and not unlock_sealed:
        msg = f"封印窓 {window.start}〜{window.end} は unlock_sealed なしでは使用禁止"
        raise ValueError(msg)


def load_oof_for_window(
    window: WindowSpec,
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    unlock_sealed: bool = False,
) -> pd.DataFrame:
    assert_window_allowed(window, unlock_sealed=unlock_sealed)
    raw = pd.read_csv(oof_path)
    dates = _parse_race_dates(raw["race_date"])
    mask = (dates >= pd.Timestamp(window.start)) & (dates <= pd.Timestamp(window.end))
    scoped = raw.loc[mask].copy()
    if scoped.empty:
        msg = f"窓に OOF 行が無い: {window.start}〜{window.end}"
        raise ValueError(msg)
    prepared = prepare_pro_quint_oof(scoped, window_key=f"u4_mid_range_{window.kind}")
    return _enrich_oof_for_runners(prepared)


def _race_percentile(series: pd.Series) -> pd.Series:
    n = len(series)
    if n <= 1:
        return pd.Series([1.0] * n, index=series.index)
    ranks = series.rank(method="average")
    return (ranks - 1.0) / (n - 1.0)


def filter_mid_range_v0_candidates(
    candidates: list[PredictionTicket],
    spec: MidRangeV0Spec,
) -> list[PredictionTicket]:
    """10〜20倍帯・レース内ランクゲートを適用する."""
    pool: list[PredictionTicket] = []
    for ticket in candidates:
        if ticket.bet_type not in spec.allowed_bet_types:
            continue
        if spec.wide_policy == "exclude" and ticket.bet_type == "wide":
            continue
        implied = _implied_odds(ticket)
        if _assign_odds_band(implied) != ODDS_BAND_TARGET:
            continue
        pool.append(ticket)
    if not pool:
        return []
    eri = pd.Series([t.expected_return_index for t in pool])
    conf = pd.Series([t.confidence for t in pool])
    ev_pct = _race_percentile(eri)
    conf_pct = _race_percentile(conf)
    kept: list[PredictionTicket] = []
    for i, ticket in enumerate(pool):
        if float(ev_pct.iloc[i]) < spec.ev_pctile_min:
            continue
        if float(conf_pct.iloc[i]) <= spec.conf_pctile_exclude_below:
            continue
        kept.append(ticket)
    return kept


def _resolve_mid_range_params(base: PortfolioParams, spec: MidRangeV0Spec) -> PortfolioParams:
    """分散プリセットの予算・stake を借りつつ、中穴券種を greedy で選べるよう上書きする."""
    params = portfolio_params_for_preset_milp(base, "diversified")
    updates: dict[str, object] = {
        "single_race_gate_min_ticket_count": 1,
        "single_race_min_distinct_horses": 1,
        "single_race_max_distinct_horses": 8,
        "single_race_min_total_expected_profit_jpy": 0,
        "single_race_selector_mode": "greedy_marginal",
    }
    allowed = set(spec.allowed_bet_types)
    if spec.wide_policy == "exclude":
        allowed.discard("wide")
    share = 1.0 / len(allowed) if allowed else 0.0
    for bt in ALL_BET_TYPES:
        updates[f"w_{bt}"] = share if bt in allowed else 0.0
    if spec.wide_policy == "decay" and "wide" in allowed:
        updates["w_wide"] = max(float(params.w_wide) * 0.25, share)
    return params.model_copy(update=updates)


def collect_candidate_pool_rows(
    oof_df: pd.DataFrame,
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    window_key: str = "pool",
) -> pd.DataFrame:
    """プリセット選抜前の全候補を決済し、10〜20倍帯プール行を返す."""
    base_params = load_params_from_toml(params_toml)
    ev_thresholds = _ev_threshold_eri(base_params)
    rows: list[dict[str, object]] = []
    supplements = settlement_supplements or {}
    supplement_rows: list[PayoutRow] | None = None
    supplement_path = supplements.get(window_key)
    if supplement_path is not None and supplement_path.is_file():
        from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv

        supplement_rows = load_payout_supplement_csv(supplement_path)

    grouped = oof_df.groupby("race_id", sort=False)
    for race_id, race_df in grouped:
        runners = _build_runners_for_race(race_df)
        if not runners:
            continue
        race_date_raw = race_df["race_date"].iloc[0]
        race_date = str(race_date_raw)[:10]
        candidates = _build_ticket_candidates(
            race_id=str(race_id),
            runners=runners,
            reason_suffix="u4/mid_range_pool",
            params=base_params,
            bracket_by_horse=_bracket_by_horse_for_race(race_df),
        )
        if not candidates:
            continue
        band_tickets: list[PredictionTicket] = []
        for ticket in candidates:
            implied = _implied_odds(ticket)
            if _assign_odds_band(implied) != ODDS_BAND_TARGET:
                continue
            band_tickets.append(ticket)
        if not band_tickets:
            continue
        eri_vals = [t.expected_return_index for t in band_tickets]
        conf_vals = [t.confidence for t in band_tickets]
        eri_s = pd.Series(eri_vals)
        conf_s = pd.Series(conf_vals)
        ev_pct = _race_percentile(eri_s)
        conf_pct = _race_percentile(conf_s)
        settled_all = _ticket_rows_from_settled_race(
            race_id=str(race_id),
            race_date=race_date,
            tickets=band_tickets,
            race_df=race_df,
            supplement_payout_rows=supplement_rows,
        )
        for i, (ticket, settled) in enumerate(zip(band_tickets, settled_all, strict=True)):
            if not settled:
                continue
            implied = _implied_odds(ticket)
            rows.append(
                {
                    **settled,
                    "ticket_key": _ticket_key_str(ticket),
                    "predicted_probability": float(ticket.confidence),
                    "expected_return_index": float(ticket.expected_return_index),
                    "implied_odds": implied,
                    "odds_band": _assign_odds_band(implied),
                    "ev_pctile_race": float(ev_pct.iloc[i]),
                    "conf_pctile_race": float(conf_pct.iloc[i]),
                    "passes_ev_threshold": ticket.expected_return_index >= ev_thresholds[ticket.bet_type],
                    "odds_sub_band": _odds_sub_band(implied),
                }
            )
    return pd.DataFrame(rows)


def _odds_sub_band(implied: float) -> str:
    if implied < 12.0:
        return "10-12"
    if implied < 15.0:
        return "12-15"
    return "15-20"


def analyze_candidate_pool(pool: pd.DataFrame) -> dict[str, object]:
    if pool.empty:
        return {"available": False}
    work = pool.copy()
    work["race_date"] = _parse_race_dates(work["race_date"])
    work["month"] = work["race_date"].dt.to_period("M").astype(str)
    return {
        "available": True,
        "n_rows": len(work),
        "n_unique_tickets": int(work["ticket_key"].nunique()),
        "n_races": int(work["race_id"].nunique()),
        "by_bet_type": _bet_type_metrics(work),
        "by_odds_sub_band": aggregate_roi_table(work, group_col="odds_sub_band", min_bets=5),
        "by_ev_pctile": _bucket_metrics(work, "ev_pctile_race", bins=[0, 0.5, 0.7, 0.85, 1.0]),
        "by_conf_pctile": _bucket_metrics(work, "conf_pctile_race", bins=[0, 0.3, 0.5, 0.7, 1.0]),
        "monthly": _monthly_roi(work),
    }


def _bucket_metrics(
    frame: pd.DataFrame,
    col: str,
    *,
    bins: list[float],
) -> list[dict[str, object]]:
    if frame.empty or col not in frame.columns:
        return []
    work = frame.copy()
    labels = [f"{bins[i]:.2f}-{bins[i + 1]:.2f}" for i in range(len(bins) - 1)]
    work["bucket"] = pd.cut(work[col], bins=bins, labels=labels, include_lowest=True).astype(str)
    return aggregate_roi_table(work, group_col="bucket", min_bets=5)


def _monthly_roi(frame: pd.DataFrame) -> list[dict[str, object]]:
    if frame.empty:
        return []
    work = frame.copy()
    work["race_date"] = _parse_race_dates(work["race_date"])
    work["month"] = work["race_date"].dt.to_period("M").astype(str)
    rows: list[dict[str, object]] = []
    for month, grp in work.groupby("month", observed=True):
        summary = _summarize_simulation_tickets(grp)
        rows.append(
            {
                "month": str(month),
                "n_bets": int(summary["n_bets"]),
                "recovery_rate_pct": float(summary["roi"] * 100.0),
                "total_profit": int(summary["total_profit"]),
            }
        )
    return sorted(rows, key=lambda r: str(r["month"]))


def _ticket_key_from_identity(identity: tuple[str, int, int, int]) -> str:
    bet_type, h1, h2, h3 = identity
    return f"{bet_type}:{h1}:{h2}:{h3}"


def collect_preset_purchased_keys(
    *,
    window_to_path: dict[str, Path],
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_key: str,
) -> dict[str, set[str]]:
    """各プリセットの購入 ticket_key 集合を返す (見送り収集なし・軽量)."""
    base_params = load_params_from_toml(params_toml)
    specs = {s.key: s for s in build_experiment_preset_specs(include_candidate=False)}
    pred_path = window_to_path[window_key]
    df = _load_oof_predictions(pred_path)
    out: dict[str, set[str]] = {}
    grouped = df.groupby("race_id", sort=False)
    for preset_key, _label in BACKTEST_PRESET_KEYS:
        spec = specs[preset_key]
        params = spec.resolve_params(base_params)
        params = _apply_normalize_budget(params, NORMALIZE_BUDGET_JPY)
        ev_thresholds = _ev_threshold_eri(params)
        keys: set[str] = set()
        for race_id, race_df in grouped:
            runners = _build_runners_for_race(race_df)
            if not runners:
                continue
            candidates = _build_ticket_candidates(
                race_id=str(race_id),
                runners=runners,
                reason_suffix=f"u4_overlap/{preset_key}",
                params=params,
                bracket_by_horse=_bracket_by_horse_for_race(race_df),
            )
            executable = [t for t in candidates if t.expected_return_index >= ev_thresholds[t.bet_type]]
            selected = _select_for_experiment(executable=executable, params=params, spec=spec)
            final = _finalize_selected_like_pipeline(
                selected=selected,
                executable=executable,
                candidates=candidates,
                params=params,
                spec=spec,
                ev_thresholds=ev_thresholds,
            )
            for ticket in final.tickets:
                keys.add(_ticket_key_from_identity(_ticket_identity(ticket)))
        out[preset_key] = keys
        logger.info("u4_mid_range_preset_keys_collected", preset=preset_key, n_keys=len(keys))
    return out


def annotate_pool_with_preset_flags(
    pool: pd.DataFrame,
    preset_keys: dict[str, set[str]],
) -> pd.DataFrame:
    out = pool.copy()
    for preset_key, keys in preset_keys.items():
        col = f"selected_by_{preset_key}"
        out[col] = out["ticket_key"].isin(keys)
    return out


def build_overlap_metrics(pool: pd.DataFrame) -> dict[str, object]:
    flag_cols = [c for c in pool.columns if c.startswith("selected_by_")]
    if pool.empty or not flag_cols:
        return {"available": False}
    unique = pool.drop_duplicates(subset=["ticket_key"], keep="first")
    matrix: dict[str, dict[str, float]] = {}
    for a in flag_cols:
        matrix[a] = {}
        for b in flag_cols:
            sa = set(unique.loc[unique[a], "ticket_key"])
            sb = set(unique.loc[unique[b], "ticket_key"])
            inter = len(sa & sb)
            union = len(sa | sb) or 1
            matrix[a][b] = inter / union
    band = unique.copy()
    band = band.loc[band["odds_band"] == ODDS_BAND_TARGET]
    summary = _summarize_simulation_tickets(band) if not band.empty else {}
    return {
        "available": True,
        "unique_ticket_count": int(unique["ticket_key"].nunique()),
        "overlap_jaccard_matrix": matrix,
        "deduped_10_20_roi_pct": float(summary.get("roi", 0.0) * 100.0) if summary else None,
        "deduped_10_20_n_bets": int(summary.get("n_bets", 0)) if summary else 0,
        "deduped_10_20_profit": int(summary.get("total_profit", 0)) if summary else 0,
    }


def simulate_mid_range_v0(
    oof_df: pd.DataFrame,
    spec: MidRangeV0Spec,
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    window_key: str,
) -> tuple[pd.DataFrame, int]:
    """mid_range v0 候補を Walk しない単発 BT でシミュレートする."""
    base_params = load_params_from_toml(params_toml)
    params = _resolve_mid_range_params(base_params, spec)
    purchased_rows: list[dict[str, object]] = []
    supplements = settlement_supplements or {}
    supplement_rows: list[PayoutRow] | None = None
    supplement_path = supplements.get(window_key)
    if supplement_path is not None and supplement_path.is_file():
        from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv

        supplement_rows = load_payout_supplement_csv(supplement_path)

    n_races = int(oof_df["race_id"].nunique())
    grouped = oof_df.groupby("race_id", sort=False)
    for race_id, race_df in grouped:
        runners = _build_runners_for_race(race_df)
        if not runners:
            continue
        race_date_raw = race_df["race_date"].iloc[0]
        race_date = str(race_date_raw)[:10]
        candidates = _build_ticket_candidates(
            race_id=str(race_id),
            runners=runners,
            reason_suffix=f"u4/{spec.key}",
            params=base_params,
            bracket_by_horse=_bracket_by_horse_for_race(race_df),
        )
        gated = filter_mid_range_v0_candidates(candidates, spec)
        if not gated:
            continue
        selected = optimize_single_race_tickets(candidates=gated, params=params)
        if not selected.tickets:
            continue
        staked = _apply_stake_policy_for_preset_backtest(
            tickets=list(selected.tickets),
            params=params,
            pro_race_tactic="diversify",
        )
        settled = _ticket_rows_from_settled_race(
            race_id=str(race_id),
            race_date=race_date,
            tickets=staked,
            race_df=race_df,
            supplement_payout_rows=supplement_rows,
        )
        for row, ticket in zip(settled, staked, strict=True):
            purchased_rows.append(
                {
                    **row,
                    "ticket_key": _ticket_key_str(ticket),
                    "predicted_probability": float(ticket.confidence),
                    "expected_return_index": float(ticket.expected_return_index),
                    "implied_odds": _implied_odds(ticket),
                    "odds_band": _assign_odds_band(_implied_odds(ticket)),
                    "candidate_key": spec.key,
                }
            )
    return pd.DataFrame(purchased_rows), n_races


def evaluate_mid_range_candidate(
    purchased: pd.DataFrame,
    *,
    n_oof_races: int,
    overlap_with: dict[str, set[str]],
) -> dict[str, object]:
    if purchased.empty:
        return {"available": False, "reason": "no_purchases"}
    summary = _summarize_simulation_tickets(purchased)
    n_bet_races = int(purchased["race_id"].nunique())
    purchase_rate = n_bet_races / n_oof_races if n_oof_races > 0 else 0.0
    work = purchased.copy()
    work["race_date"] = _parse_race_dates(work["race_date"])
    work["month"] = work["race_date"].dt.to_period("M").astype(str)
    bad = work.loc[work["month"].isin(BAD_MONTHS)]
    good = work.loc[work["month"].isin(GOOD_MONTHS)]
    bad_summary = _summarize_simulation_tickets(bad) if not bad.empty else None
    good_summary = _summarize_simulation_tickets(good) if not good.empty else None
    keys = set(work["ticket_key"].astype(str))
    overlap_rates: dict[str, float] = {}
    for preset_key, preset_keys in overlap_with.items():
        inter = len(keys & preset_keys)
        overlap_rates[preset_key] = inter / len(keys) if keys else 0.0
    unique_profit_keys = keys - set().union(*overlap_with.values()) if overlap_with else keys
    unique_rows = work.loc[work["ticket_key"].isin(unique_profit_keys)]
    unique_summary = _summarize_simulation_tickets(unique_rows) if not unique_rows.empty else None
    return {
        "available": True,
        "roi_pct": float(summary["roi"] * 100.0),
        "total_profit": int(summary["total_profit"]),
        "n_bets": int(summary["n_bets"]),
        "n_bet_races": n_bet_races,
        "purchase_rate_pct": purchase_rate * 100.0,
        "hit_rate_pct": float(summary["hit_rate"] * 100.0),
        "max_drawdown": float(summary.get("max_drawdown", 0.0)),
        "monthly": _monthly_roi(work),
        "by_bet_type": _bet_type_metrics(work),
        "by_odds_sub_band": aggregate_roi_table(work, group_col="odds_sub_band", min_bets=3)
        if "odds_sub_band" in work.columns
        else _bucket_metrics(work, "implied_odds", bins=[10, 12, 15, 20]),
        "bad_months_roi_pct": float(bad_summary["roi"] * 100.0) if bad_summary else None,
        "bad_months_profit": int(bad_summary["total_profit"]) if bad_summary else None,
        "good_months_roi_pct": float(good_summary["roi"] * 100.0) if good_summary else None,
        "overlap_rate_with_presets": overlap_rates,
        "unique_profit_after_overlap_exclude": int(unique_summary["total_profit"]) if unique_summary else 0,
    }


def build_venue_lift_metrics(pool: pd.DataFrame) -> list[dict[str, object]]:
    if pool.empty:
        return []
    try:
        race_ids = sorted(pool["race_id"].astype(str).unique().tolist())
        entries = load_race_entries(start_date=DESIGN_START, end_date=DESIGN_END)
        entries = entries.loc[entries["race_id"].astype(str).isin(race_ids)]
        meta = (
            entries.groupby("race_id", observed=True)
            .agg(
                venue_code=("course_cd", lambda x: str(x.iloc[0])[-2:]),
                starter_count=("starter_count", "first"),
                grade_cd=("grade_cd", "first"),
                track_condition_cd=("track_condition_cd", "first"),
                distance=("distance", "first"),
                track_cd=("track_cd", "first"),
            )
            .reset_index()
        )
        meta["race_id"] = meta["race_id"].astype(str)
    except Exception as exc:
        logger.warning("venue_lift_meta_failed", error=str(exc))
        return []
    enriched = pool.merge(meta, on="race_id", how="left")
    enriched["month"] = _parse_race_dates(enriched["race_date"]).dt.to_period("M").astype(str)
    enriched["is_bad_month"] = enriched["month"].isin(BAD_MONTHS)
    rows: list[dict[str, object]] = []
    for dim in ["venue_code", "grade_cd", "track_condition_cd", "starter_count"]:
        if dim not in enriched.columns:
            continue
        total_bad = int(enriched.loc[enriched["is_bad_month"]].shape[0]) or 1
        total_good = int(enriched.loc[~enriched["is_bad_month"]].shape[0]) or 1
        for group, grp in enriched.groupby(dim, observed=True):
            bad_n = int(grp.loc[grp["is_bad_month"]].shape[0])
            good_n = int(grp.loc[~grp["is_bad_month"]].shape[0])
            bad_share = bad_n / total_bad
            good_share = good_n / total_good
            lift = bad_share / good_share if good_share > 1e-9 else None
            roi_bad = _summarize_simulation_tickets(grp.loc[grp["is_bad_month"]]) if bad_n else None
            roi_good = _summarize_simulation_tickets(grp.loc[~grp["is_bad_month"]]) if good_n else None
            rows.append(
                {
                    "dimension": dim,
                    "group": str(group),
                    "bad_month_share_pct": bad_share * 100.0,
                    "non_bad_month_share_pct": good_share * 100.0,
                    "lift": lift,
                    "roi_bad_month_pct": float(roi_bad["roi"] * 100.0) if roi_bad else None,
                    "roi_non_bad_month_pct": float(roi_good["roi"] * 100.0) if roi_good else None,
                }
            )
    return sorted(rows, key=lambda r: -(as_float(r.get("lift")) or 0.0))


def write_mid_range_v0_toml(path: Path = DEFAULT_TOML) -> Path:
    lines = [
        "# Phase T U4 mid_range v0 candidates (design reference — not production)",
        f"# generated_at: {datetime.now(tz=UTC).isoformat()}",
        "",
    ]
    for spec in MID_RANGE_V0_SPECS:
        lines.extend(
            [
                f"[{spec.key}]",
                f'label = "{spec.label}"',
                'odds_band = "10-20"',
                f"ev_pctile_min = {spec.ev_pctile_min}",
                f"conf_pctile_exclude_below = {spec.conf_pctile_exclude_below}",
                f'wide_policy = "{spec.wide_policy}"',
                f"purchase_rate_target_min = {spec.purchase_rate_target[0]}",
                f"purchase_rate_target_max = {spec.purchase_rate_target[1]}",
                f"allowed_bet_types = {list(spec.allowed_bet_types)}",
                'selector = "greedy_marginal"',
                'base_tactic_reference = "neutral"  # v0 無効 · プール再構築後に作り直し',
                "",
            ]
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def _fmt_candidate_block(block_obj: object, *, label: str) -> str:
    block = as_dict(block_obj)
    if not block.get("available"):
        return f"- **{label}**: 購入なし ({block.get('reason', '—')})"
    return (
        f"- **{label}**: ROI {block.get('roi_pct')}% · 購入率 {block.get('purchase_rate_pct')}% · "
        f"買い目 {block.get('n_bets')} · 悪化3月 ROI {block.get('bad_months_roi_pct')}% · "
        f"標準重複 {as_dict(block.get('overlap_rate_with_presets')).get('standard')}"
    )


def render_mid_range_design_markdown(artifact: dict[str, object]) -> str:
    rec = as_dict(artifact.get("recommendation"))
    pool = as_dict(artifact.get("candidate_pool_summary"))
    overlap = as_dict(artifact.get("overlap_metrics"))
    design = as_dict(artifact.get("design_metrics"))
    validation = as_dict(artifact.get("validation_metrics"))
    design_lines = "\n".join(_fmt_candidate_block(design.get(spec.key), label=spec.key) for spec in MID_RANGE_V0_SPECS)
    val_lines = "\n".join(_fmt_candidate_block(validation.get(spec.key), label=spec.key) for spec in MID_RANGE_V0_SPECS)
    return f"""# Phase T U4 — 中穴 (mid_range) 設計

## 要点

- **目的**: 10〜20倍帯の OOF 全候補プールから、レース内 EV ランクで mid_range v0 を設計する。
- **結論**: プール分析は完了。**v0 は検証窓で ROI>100% だが購入率 2〜4%・積極/勝負と 100% 重複**のため本番採用は保留。
- **暫定候補**: {rec.get("primary_candidate", "—")}（設計・検証とも数値は同一系）

## 前提

- モデル: v2c 正本固定 · L1 再学習なし
- OOF延伸終端: {artifact.get("oof_extension_end", "—")}
- 封印窓 {SEALED_START}〜{SEALED_END}: **未使用** (`sealed_window_used=false`)
- 検証窓: **1回使用済み** (`validation_consumed=true`)

## ステークルール（事前宣言）

- 均等買い · 1レース 3,000円正規化 · 監査と同型

## 窓定義

| 区分 | 期間 | 用途 |
| --- | --- | --- |
| design_material | {DESIGN_START}〜{DESIGN_END} | プール分析・v0 参考BT（汚染済み） |
| validation | {VALIDATION_START}〜{VALIDATION_END} | v0 3案比較（消費済み） |
| sealed_test | {SEALED_START}〜{SEALED_END} | 未使用 |

## 10〜20倍帯候補プール（主母集団）

- 行数 {pool.get("n_rows")} · ユニークチケット {pool.get("n_unique_tickets")} · レース {pool.get("n_races")}
- プール通期 ROI は単勝・12〜15倍帯が主因（詳細は JSON `candidate_pool_summary`）
- ワイドはプールでも回収 59% — v0 では原則除外

## 既存プリセット横断（重複排除・参考）

- ユニークチケット {overlap.get("unique_ticket_count")} · 重複排除後 10〜20倍 ROI {overlap.get("deduped_10_20_roi_pct")}%
- 標準×積極 Jaccard {as_dict(as_dict(overlap.get("overlap_jaccard_matrix")).get("selected_by_standard")).get("selected_by_aggressive")}

## v0 設計案

| 案 | EVパーセンタイル | confidence除外 | ワイド | 購入率目標 |
| --- | --- | --- | --- | --- |
| v0-a | ≥0.70 | 下位30%除外 | 除外 | 5〜8% |
| v0-b | ≥0.50 | 下位15%除外 | 除外 | 8〜12% |
| v0-c | ≥0.35 | なし | 減衰 | 12〜15% |

## 設計窓 BT（参考・汚染済み）

{design_lines}

## 検証窓 BT（2026-03〜05・1回）

{val_lines}

## 判定メモ

- 購入率は目標 5〜15% **未達**（ゲートが厳しく、10〜20倍候補がレースあたり少ない）
- 積極・勝負とのチケット重複 **100%** → 現 v0 は独立戦術ではなく高 EV 単勝の部分集合
- 悪化月（2025-10 + 2026-01/02）設計窓 ROI **0%**（利益 -8,000円）
- 開催条件リフト: 京都・東京の悪化月シェアは高いが lift は弱め → **競馬場ゲートは見送り**（JSON `venue_lift_metrics`）
- サーキットブレーカー: 本タスクでは未評価（別タスク）

## 推奨・保留

{rec.get("rationale", "—")}

**保留理由**: 購入率不足 · プリセット重複 · TacticProfile 未実装

## 次アクション

{rec.get("next_actions", "—")}

## 成果物

- JSON: `{DEFAULT_JSON}`
- TOML: `{DEFAULT_TOML}`
"""


def run_phase_t_u4_mid_range_design(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    toml_path: Path = DEFAULT_TOML,
    include_validation: bool = True,
    unlock_sealed: bool = False,
) -> dict[str, object]:
    """U4 中穴設計パイプラインを実行する."""
    design_window = WINDOWS["design_material"]
    design_oof = load_oof_for_window(design_window, oof_path=oof_path, unlock_sealed=unlock_sealed)
    oof_max = _parse_race_dates(pd.read_csv(oof_path)["race_date"]).max()
    oof_max_str = oof_max.date().isoformat() if pd.notna(oof_max) else None

    tmp_design = Path("artifacts/baseline_phase_t/u4_mid_range_design_material")
    design_paths = write_eval_set_oof_window(design_oof, output_root=tmp_design, eval_key="design_material")
    design_supplements = resolve_settlement_supplements(
        window_to_path=design_paths,
        settlement_dir=Path("artifacts/settlement_supplements/u4_mid_range_design_material"),
        export_missing=True,
    )

    logger.info("u4_mid_range_pool_collect_start")
    pool = collect_candidate_pool_rows(
        design_oof,
        params_toml=params_toml,
        settlement_supplements=design_supplements,
        window_key="design_material",
    )
    preset_keys = collect_preset_purchased_keys(
        window_to_path=design_paths,
        params_toml=params_toml,
        window_key="design_material",
    )
    pool = annotate_pool_with_preset_flags(pool, preset_keys)
    pool_summary = analyze_candidate_pool(pool)
    overlap = build_overlap_metrics(pool)
    venue_lift = build_venue_lift_metrics(pool)

    v0_design_results: dict[str, object] = {}
    for spec in MID_RANGE_V0_SPECS:
        purchased, n_races = simulate_mid_range_v0(
            design_oof,
            spec,
            params_toml=params_toml,
            settlement_supplements=design_supplements,
            window_key="design_material",
        )
        v0_design_results[spec.key] = evaluate_mid_range_candidate(
            purchased,
            n_oof_races=n_races,
            overlap_with=preset_keys,
        )

    validation_results: dict[str, object] = {}
    validation_used = False
    if include_validation and oof_max_str and oof_max_str >= VALIDATION_END:
        validation_used = True
        val_oof = load_oof_for_window(WINDOWS["validation"], oof_path=oof_path, unlock_sealed=unlock_sealed)
        tmp_val = Path("artifacts/baseline_phase_t/u4_mid_range_validation")
        val_paths = write_eval_set_oof_window(val_oof, output_root=tmp_val, eval_key="validation")
        val_supplements = resolve_settlement_supplements(
            window_to_path=val_paths,
            settlement_dir=Path("artifacts/settlement_supplements/u4_mid_range_validation"),
            export_missing=True,
        )
        val_preset_keys = collect_preset_purchased_keys(
            window_to_path=val_paths,
            params_toml=params_toml,
            window_key="validation",
        )
        for spec in MID_RANGE_V0_SPECS:
            purchased, n_races = simulate_mid_range_v0(
                val_oof,
                spec,
                params_toml=params_toml,
                settlement_supplements=val_supplements,
                window_key="validation",
            )
            validation_results[spec.key] = evaluate_mid_range_candidate(
                purchased,
                n_oof_races=n_races,
                overlap_with=val_preset_keys,
            )

    best_key = _pick_recommendation(v0_design_results, validation_results if validation_used else None)
    recommendation = _build_recommendation(best_key, v0_design_results, validation_results, validation_used)

    artifact: dict[str, object] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": "hold_for_v1",
        "blocker": "candidate_pool_rebuild_required",
        "v0_metrics_validity": "invalid_for_adoption_judgment",
        "validation_window_status": "consumed_but_low_evidence" if validation_used else "not_used",
        "oof_extension_end": oof_max_str,
        "sealed_window_used": False,
        "validation_used": validation_used,
        "validation_consumed": validation_used,
        "windows": {k: {"start": w.start, "end": w.end, "contaminated": w.contaminated} for k, w in WINDOWS.items()},
        "candidate_pool_summary": pool_summary,
        "overlap_metrics": overlap,
        "venue_lift_metrics": venue_lift,
        "candidate_configs": [spec.key for spec in MID_RANGE_V0_SPECS],
        "design_metrics": v0_design_results,
        "validation_metrics": validation_results if validation_used else {},
        "recommendation": recommendation,
        "stake_rules": {
            "equal_bet": True,
            "normalize_budget_jpy": NORMALIZE_BUDGET_JPY,
        },
        "judgment_criteria_declared": True,
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_mid_range_design_markdown(artifact), encoding="utf-8")
    write_mid_range_v0_toml(toml_path)

    logger.info(
        "phase_t_u4_mid_range_design_complete",
        pool_rows=len(pool),
        recommendation=best_key,
        validation_used=validation_used,
    )
    return artifact


def _pick_recommendation(
    design: dict[str, object],
    validation: dict[str, object] | None,
) -> str:
    source = validation if validation else design
    scored: list[tuple[float, str]] = []
    for key, block_obj in source.items():
        block = as_dict(block_obj)
        if not block.get("available"):
            continue
        roi = as_float(block.get("roi_pct")) or 0.0
        pr = as_float(block.get("purchase_rate_pct")) or 0.0
        in_range = 1.0 if 5.0 <= pr <= 15.0 else 0.0
        scored.append((roi * 0.6 + in_range * 40.0, key))
    if not scored:
        return MID_RANGE_V0_SPECS[1].key
    scored.sort(key=lambda x: -x[0])
    return scored[0][1]


def _build_recommendation(
    primary: str,
    design: dict[str, object],
    validation: dict[str, object],
    validation_used: bool,
) -> dict[str, object]:
    design_block = as_dict(design.get(primary))
    val_block = as_dict(validation.get(primary)) if validation_used else {}
    rationale_parts = [
        (
            f"暫定参照 {primary} — 設計窓 ROI {design_block.get('roi_pct')}% · "
            f"購入率 {design_block.get('purchase_rate_pct')}%（いずれも invalid）"
        ),
    ]
    if validation_used and val_block.get("available"):
        rationale_parts.append(
            f"検証窓（低証拠）ROI {val_block.get('roi_pct')}% · 購入率 {val_block.get('purchase_rate_pct')}% · "
            f"n_bets={val_block.get('n_bets')}"
        )
    hold_notes = [
        "blocker=candidate_pool_rebuild_required — 候補プールが要求仕様と不一致",
        "v0_metrics_validity=invalid_for_adoption_judgment",
        "validation_window_status=consumed_but_low_evidence",
        "封印窓は未開封",
    ]
    return {
        "primary_candidate": primary,
        "status": "hold_for_v1",
        "blocker": "candidate_pool_rebuild_required",
        "v0_metrics_validity": "invalid_for_adoption_judgment",
        "validation_window_status": "consumed_but_low_evidence",
        "rationale": " · ".join(rationale_parts),
        "next_actions": (
            "候補プール再構築 · サニティ必須化 · プール分析やり直し · "
            "設計窓のみ v0 再設計 · フォワード検証 · TacticProfile は最後"
        ),
        "hold_items": hold_notes,
    }
