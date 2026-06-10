"""Phase T U4 — 中穴用の真の OOF 候補プール生成とサニティ検証."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict

import pandas as pd
import structlog

from vanguard.analysis.object_coercion import pandas_scalar_float
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    _bracket_by_horse_for_race,
    _ticket_rows_from_settled_race,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.models.prediction import PredictionTicket
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import _build_ticket_candidates

logger = structlog.get_logger()

ODDS_BAND_PRIMARY = "10〜20"
ODDS_BAND_EXTENDED_LO = 9.0
ODDS_BAND_EXTENDED_HI = 22.0
ODDS_BAND_PRIMARY_LO = 10.0
ODDS_BAND_PRIMARY_HI = 20.0

POOL_SANITY_MIN_RACE_COVERAGE_PCT = 90.0
POOL_SANITY_MIN_MEDIAN_CANDIDATES_PER_RACE = 3.0
POOL_SANITY_MIN_TOTAL_ROWS = 1000


class CandidatePoolSanityResult(TypedDict):
    passed: bool
    failures: list[str]
    metrics: dict[str, object]


@dataclass(frozen=True)
class CandidatePoolSanityThresholds:
    min_race_coverage_pct: float = POOL_SANITY_MIN_RACE_COVERAGE_PCT
    min_median_candidates_per_race: float = POOL_SANITY_MIN_MEDIAN_CANDIDATES_PER_RACE
    min_total_rows: int = POOL_SANITY_MIN_TOTAL_ROWS
    max_preset_union_jaccard: float = 0.95


DEFAULT_POOL_SANITY_THRESHOLDS = CandidatePoolSanityThresholds()


def _implied_odds(ticket: PredictionTicket) -> float:
    if ticket.confidence > 1e-9:
        return float(min(ticket.expected_return_index / ticket.confidence, 9999.0))
    return 0.0


def _ticket_key_str(ticket: PredictionTicket) -> str:
    return (
        f"{ticket.bet_type}:{int(ticket.horse_number)}:"
        f"{int(ticket.horse_number_2 or 0)}:{int(ticket.horse_number_3 or 0)}"
    )


def _race_percentile(series: pd.Series) -> pd.Series:
    n = len(series)
    if n <= 1:
        return pd.Series([1.0] * n, index=series.index)
    ranks = series.rank(method="average")
    return (ranks - 1.0) / (n - 1.0)


def ticket_key_with_race(race_id: str, ticket_key: str) -> str:
    """race_id × ticket_type × 組番 の一意キー."""
    return f"{race_id}:{ticket_key}"


def build_neutral_mid_range_pool_params(base: PortfolioParams) -> PortfolioParams:
    """分散・標準等のプリセット制約を継承しない分析用パラメータ."""
    neutral = base.model_copy(
        update={
            "staking_mode": "fixed",
            "fixed_bet_amount": 100,
            "wide_pair_topk": 10,
            "quinella_pair_topk": 10,
            "frame_quinella_pair_topk": 10,
            "min_odds_win": 1.01,
            "max_odds_win": 500.0,
            "min_odds_show": 1.01,
            "max_odds_show": 500.0,
            "min_odds_wide": 1.01,
            "max_odds_wide": 500.0,
            "min_odds_quinella": 1.01,
            "max_odds_quinella": 500.0,
            "min_odds_exacta": 1.01,
            "max_odds_exacta": 500.0,
            "min_odds_trio": 1.01,
            "max_odds_trio": 500.0,
            "min_odds_trifecta": 1.01,
            "max_odds_trifecta": 500.0,
            "wide_min_odds_exclude_enabled": False,
        }
    )
    # diversify compound は適用しない - U2 ワイド厳格化を継承しない
    return neutral


def _all_runners_for_pool(race_df: pd.DataFrame) -> list[tuple[int, str, float, float, float | None]]:
    """レース内の全出走馬を runner 列として返す（top-5 制限なし）."""
    local = race_df.copy()
    local["blend_proba"] = pd.to_numeric(local["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    total = float(local["blend_proba"].sum())
    if total <= 0:
        return []
    local["win_probability"] = local["blend_proba"] / total
    local = local.sort_values(["win_probability", "horse_number"], ascending=[False, True])
    runners: list[tuple[int, str, float, float, float | None]] = []
    for row in local.to_dict(orient="records"):
        horse_number = int(row["horse_number"])
        horse_name = str(row.get("horse_name") or f"{horse_number}番")
        pop_raw = row.get("_purchase_popularity", row.get("popularity"))
        popularity = float(pop_raw) if pop_raw is not None and not pd.isna(pop_raw) else None
        purchase_odds = float(row["_purchase_odds"])
        runners.append(
            (
                horse_number,
                horse_name,
                float(row["win_probability"]),
                purchase_odds,
                popularity,
            )
        )
    return runners


def _odds_in_extended_band(implied: float) -> bool:
    return ODDS_BAND_EXTENDED_LO <= implied < ODDS_BAND_EXTENDED_HI


def _odds_in_primary_band(implied: float) -> bool:
    return ODDS_BAND_PRIMARY_LO <= implied < ODDS_BAND_PRIMARY_HI


def _runner_win_odds_map(
    runners: list[tuple[int, str, float, float, float | None]],
) -> dict[int, float]:
    return {horse_number: float(win_odds) for horse_number, _, _, win_odds, _ in runners}


def _market_odds_for_band_filter(
    ticket: PredictionTicket,
    *,
    runner_win_odds: dict[int, float],
) -> float:
    """オッズ帯判定用。単勝は市場単勝オッズ、他券種は implied を使う."""
    if ticket.bet_type == "win":
        return runner_win_odds.get(int(ticket.horse_number), 0.0)
    return _implied_odds(ticket)


def collect_true_candidate_pool_rows(
    oof_df: pd.DataFrame,
    *,
    params_toml: str | None = None,
    settlement_supplement_rows: list[PayoutRow] | None = None,
    primary_band_only: bool = False,
) -> pd.DataFrame:
    """プリセット選定前の候補を、neutral パラメータで生成しオッズ帯で抽出する."""
    from pathlib import Path

    from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML

    path = Path(params_toml or DEFAULT_PARAMS_TOML)
    base_params = load_params_from_toml(path)
    pool_params = build_neutral_mid_range_pool_params(base_params)
    rows: list[dict[str, object]] = []
    grouped = oof_df.groupby("race_id", sort=False)
    for race_id, race_df in grouped:
        runners = _all_runners_for_pool(race_df)
        if not runners:
            continue
        race_date_raw = race_df["race_date"].iloc[0]
        race_date = str(race_date_raw)[:10]
        candidates = _build_ticket_candidates(
            race_id=str(race_id),
            runners=runners,
            reason_suffix="u4/true_mid_range_pool",
            params=pool_params,
            bracket_by_horse=_bracket_by_horse_for_race(race_df),
            max_single_runners=None,
            max_pair_runners=len(runners),
        )
        if not candidates:
            continue
        runner_win_odds = _runner_win_odds_map(runners)
        band_tickets: list[tuple[PredictionTicket, float, bool]] = []
        for ticket in candidates:
            market_odds = _market_odds_for_band_filter(ticket, runner_win_odds=runner_win_odds)
            implied = _implied_odds(ticket)
            odds_for_band = market_odds if ticket.bet_type == "win" else implied
            in_primary = _odds_in_primary_band(odds_for_band)
            in_extended = _odds_in_extended_band(odds_for_band)
            if primary_band_only and not in_primary:
                continue
            if not primary_band_only and not in_extended:
                continue
            band_tickets.append((ticket, odds_for_band, in_primary))
        if not band_tickets:
            continue
        eri_vals = [t.expected_return_index for t, _, _ in band_tickets]
        conf_vals = [t.confidence for t, _, _ in band_tickets]
        ev_pct = _race_percentile(pd.Series(eri_vals))
        conf_pct = _race_percentile(pd.Series(conf_vals))
        settled_all = _ticket_rows_from_settled_race(
            race_id=str(race_id),
            race_date=race_date,
            tickets=[t for t, _, _ in band_tickets],
            race_df=race_df,
            supplement_payout_rows=settlement_supplement_rows,
        )
        if len(settled_all) != len(band_tickets):
            continue
        for i, ((ticket, odds_for_band, in_primary), settled) in enumerate(zip(band_tickets, settled_all, strict=True)):
            if not settled:
                continue
            ticket_key = _ticket_key_str(ticket)
            rows.append(
                {
                    **settled,
                    "ticket_key": ticket_key,
                    "ticket_key_with_race": ticket_key_with_race(str(race_id), ticket_key),
                    "predicted_probability": float(ticket.confidence),
                    "expected_return_index": float(ticket.expected_return_index),
                    "implied_odds": float(_implied_odds(ticket)),
                    "market_odds_for_band": float(odds_for_band),
                    "odds_band": _assign_odds_band(odds_for_band),
                    "in_primary_band": in_primary,
                    "ev_pctile_race": float(ev_pct.iloc[i]),
                    "conf_pctile_race": float(conf_pct.iloc[i]),
                }
            )
    return pd.DataFrame(rows)


def assert_no_legacy_ticket_key_collisions(pool: pd.DataFrame) -> None:
    """race_id なし ticket_key で行が潰れていないことを確認する."""
    if pool.empty:
        msg = "候補プールが空"
        raise ValueError(msg)
    legacy_dup = pool.duplicated(subset=["ticket_key"], keep=False)
    race_unique = pool.drop_duplicates(subset=["ticket_key_with_race"])
    if len(race_unique) < len(pool) and int(legacy_dup.sum()) > len(pool) * 0.1:
        msg = "ticket_key に race_id が含まれず、レース横断で同一組番が潰れている可能性がある"
        raise ValueError(msg)


def evaluate_candidate_pool_sanity(
    pool: pd.DataFrame,
    *,
    n_oof_races: int,
    preset_union_keys: set[str] | None = None,
    thresholds: CandidatePoolSanityThresholds = DEFAULT_POOL_SANITY_THRESHOLDS,
) -> CandidatePoolSanityResult:
    """候補プールが分析母集団として有効か検証する."""
    failures: list[str] = []
    if pool.empty:
        return CandidatePoolSanityResult(passed=False, failures=["pool_empty"], metrics={})

    n_rows = len(pool)
    n_races_with_candidates = int(pool["race_id"].nunique())
    race_coverage_pct = (n_races_with_candidates / n_oof_races * 100.0) if n_oof_races > 0 else 0.0
    per_race = pool.groupby("race_id", observed=True).size()
    median_per_race = pandas_scalar_float(per_race.median()) if len(per_race) else 0.0

    primary = pool.loc[
        pool["in_primary_band"] if "in_primary_band" in pool.columns else pool["odds_band"] == ODDS_BAND_PRIMARY
    ]
    ev_buckets = (
        primary["ev_pctile_race"].describe() if not primary.empty and "ev_pctile_race" in primary.columns else None
    )

    if race_coverage_pct < thresholds.min_race_coverage_pct:
        failures.append(f"race_coverage_pct={race_coverage_pct:.1f} < {thresholds.min_race_coverage_pct}")
    if median_per_race < thresholds.min_median_candidates_per_race:
        failures.append(
            f"median_candidates_per_race={median_per_race:.1f} < {thresholds.min_median_candidates_per_race}"
        )
    if n_rows < thresholds.min_total_rows:
        failures.append(f"n_rows={n_rows} < {thresholds.min_total_rows}")

    legacy_unique = int(pool["ticket_key"].nunique())
    race_unique = int(pool["ticket_key_with_race"].nunique())
    if race_unique < n_rows and legacy_unique < race_unique * 0.9:
        failures.append("ticket_key_without_race_id_collapses_rows")

    if preset_union_keys is not None:
        pool_keys = set(pool["ticket_key_with_race"].astype(str))
        inter = len(pool_keys & preset_union_keys)
        union = len(pool_keys | preset_union_keys) or 1
        jaccard = inter / union
        if jaccard >= thresholds.max_preset_union_jaccard:
            failures.append(f"preset_union_jaccard={jaccard:.3f} >= {thresholds.max_preset_union_jaccard}")

    metrics: dict[str, object] = {
        "n_rows": n_rows,
        "n_races_with_candidates": n_races_with_candidates,
        "n_oof_races": n_oof_races,
        "race_coverage_pct": race_coverage_pct,
        "median_candidates_per_race": median_per_race,
        "n_unique_ticket_key": legacy_unique,
        "n_unique_ticket_key_with_race": race_unique,
        "ev_pctile_describe": ev_buckets.to_dict() if ev_buckets is not None else None,
    }
    return CandidatePoolSanityResult(passed=not failures, failures=failures, metrics=metrics)


def assert_candidate_pool_sanity(
    pool: pd.DataFrame,
    *,
    n_oof_races: int,
    preset_union_keys: set[str] | None = None,
    thresholds: CandidatePoolSanityThresholds = DEFAULT_POOL_SANITY_THRESHOLDS,
) -> CandidatePoolSanityResult:
    """サニティ不合格時は ValueError."""
    result = evaluate_candidate_pool_sanity(
        pool,
        n_oof_races=n_oof_races,
        preset_union_keys=preset_union_keys,
        thresholds=thresholds,
    )
    if not result["passed"]:
        msg = f"候補プールサニティ不合格: {result['failures']}"
        raise ValueError(msg)
    return result
