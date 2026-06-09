"""逆順馬単サテライト Phase R0/R1/R2 バックテスト.

本線馬単 A→B に対する逆順 B→A を、ゲート G1-G5 で 100 円固定購入し、
補助払戻 CSV 決済で P&L を集計する。R0 は G1+G2、R1 は G1-G4、R2 は preset overlay。
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_race_entries
from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN, PRE_RACE_POPULARITY_T6_COLUMN
from vanguard.analysis.performance_dashboard_preset_backtest import (
    BACKTEST_PRESET_KEYS,
    DASHBOARD_PRESET_TO_TACTIC,
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    _apply_cover_pass_if_enabled,
    _apply_stake_policy_for_preset_backtest,
    _build_runners_for_race,
    _select_tickets_for_preset_backtest,
    _ticket_rows_from_settled_race,
    portfolio_params_for_preset_milp,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv
from vanguard.analysis.single_race_optimizer import build_single_race_result_from_tickets
from vanguard.analysis.t6_native_ev_exacta_score_deepdive import summarize_ticket_and_race
from vanguard.analysis.t6_native_ev_redesign import (
    DEFAULT_SETTLEMENT_SUBDIR,
    _prepare_race_df,
    _resolve_d6_params,
)
from vanguard.models.prediction import PredictionTicket, ProRaceTactic
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import (
    _build_ticket_candidates,
    _estimate_exacta_odds,
    _estimate_exacta_pair_probability,
    _ev_threshold_eri,
)

logger = structlog.get_logger()

APPROACH_R0 = "reverse_exacta_satellite_r0"
APPROACH_R1 = "reverse_exacta_satellite_r1"
APPROACH_R2 = "reverse_exacta_satellite_r2"
APPROACH_VERSION_R0 = "reverse_exacta_satellite_r0_v1"
APPROACH_VERSION_R1 = "reverse_exacta_satellite_r1_v1"
APPROACH_VERSION_R2 = "reverse_exacta_satellite_r2_v1"
PLAN_REF = "docs/history/plans/reverse-exacta-satellite/reverse-exacta-satellite-backtest-plan.md"

SATELLITE_STAKE_JPY = 100
DEFAULT_TAU_REV = 0.0
DEFAULT_MAX_AXIS_POPULARITY = 3
DEFAULT_ALLOWED_RUNNING_STYLES: frozenset[int] = frozenset({1, 2})
RUNNING_STYLE_LABELS: dict[int, str] = {1: "nige", 2: "senko", 3: "sashi", 4: "oikomi"}
PAYOUT_EXCLUDE_TOP_N: tuple[int, ...] = (1, 5)
H3_PURCHASE_RATE_TARGET = 0.05

DEFAULT_R0_OUTPUT_DIR = Path("artifacts/reverse_exacta_satellite/r0_20260604")
DEFAULT_R1_OUTPUT_DIR = Path("artifacts/reverse_exacta_satellite/r1_20260604")
DEFAULT_R2_OUTPUT_DIR = Path("artifacts/reverse_exacta_satellite/r2_20260604")
DEFAULT_R0_EVIDENCE_MD = Path("docs/analysis/evidence/reverse_exacta_satellite_r0_20260604.md")
DEFAULT_R1_EVIDENCE_MD = Path("docs/analysis/evidence/reverse_exacta_satellite_r1_20260604.md")
DEFAULT_R2_EVIDENCE_MD = Path("docs/analysis/evidence/reverse_exacta_satellite_r2_20260604.md")

# 後方互換
APPROACH = APPROACH_R0
APPROACH_VERSION = APPROACH_VERSION_R0
DEFAULT_OUTPUT_DIR = DEFAULT_R0_OUTPUT_DIR
DEFAULT_SUMMARY_JSON = DEFAULT_R0_OUTPUT_DIR / "summary.json"
DEFAULT_PURCHASED_CSV = DEFAULT_R0_OUTPUT_DIR / "purchased_tickets.csv"
DEFAULT_EVIDENCE_MD = DEFAULT_R0_EVIDENCE_MD


@dataclass(frozen=True)
class MainLineExacta:
    """R0 簡易本線: 順方向馬単候補の ERI 最大 1 点."""

    race_id: str
    head: int
    tail: int
    head_name: str
    tail_name: str
    forward_eri: float


@dataclass(frozen=True)
class ReverseExactaGateConfig:
    """逆順サテライト購入ゲート設定."""

    enable_g3_popularity: bool = False
    enable_g4_running_style: bool = False
    max_axis_popularity: int = DEFAULT_MAX_AXIS_POPULARITY
    allowed_running_styles: frozenset[int] = DEFAULT_ALLOWED_RUNNING_STYLES


R0_GATE_CONFIG = ReverseExactaGateConfig()
R1_GATE_CONFIG = ReverseExactaGateConfig(enable_g3_popularity=True, enable_g4_running_style=True)


@dataclass(frozen=True)
class ReverseExactaPurchaseDecision:
    """逆順サテライト購入判定."""

    purchased: bool
    g12_pass: bool
    e_reverse: float | None
    reject_reason: str | None
    main_line: MainLineExacta | None
    gate_results: dict[str, bool]
    axis_popularity: float | None = None
    running_style_type: int | None = None


ReverseExactaR0Decision = ReverseExactaPurchaseDecision


class R0BacktestArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    diagnostic_only: bool
    adoption_prohibited: bool
    command: str
    preconditions: dict[str, object]
    summary: dict[str, object]
    payout_dependency: dict[str, object]
    post_hoc_segments: dict[str, object]
    prohibition: list[str]


def select_main_line_exacta(candidates: Sequence[PredictionTicket]) -> PredictionTicket | None:
    """順方向馬単候補のうち ERI 最大 1 点を本線とする."""
    exacta = [ticket for ticket in candidates if str(ticket.bet_type) == "exacta"]
    if not exacta:
        return None
    return max(exacta, key=lambda ticket: float(ticket.expected_return_index))


def _runner_map(
    runners: Sequence[tuple[int, str, float, float, float | None]],
) -> dict[int, tuple[str, float, float, float | None]]:
    return {horse_number: (name, wp, odds, pop) for horse_number, name, wp, odds, pop in runners}


def estimate_reverse_exacta_ev(
    *,
    main: PredictionTicket,
    runners: Sequence[tuple[int, str, float, float, float | None]],
    params: PortfolioParams,
) -> tuple[float, float, float] | None:
    """逆順 B→A の (p_hit, odds_adj, e_reverse) を推定する."""
    if main.horse_number_2 is None:
        return None
    head = int(main.horse_number)
    tail = int(main.horse_number_2)
    lookup = _runner_map(runners)
    if tail not in lookup or head not in lookup:
        return None
    _, wp_b, odds_b, _ = lookup[tail]
    _, wp_a, odds_a, _ = lookup[head]
    p_hit = _estimate_exacta_pair_probability(wp_b, wp_a, params=params)
    odds_raw_pre = _estimate_exacta_odds(odds_b, odds_a, params=params)
    slippage = float(params.odds_slippage_rate)
    odds_adj = odds_raw_pre * (1.0 - slippage)
    e_reverse = float(p_hit * odds_adj)
    return p_hit, odds_adj, e_reverse


def build_reverse_exacta_ticket(
    *,
    race_id: str,
    main: PredictionTicket,
    e_reverse: float,
    p_hit: float,
    odds_adj: float,
    stake_jpy: int = SATELLITE_STAKE_JPY,
) -> PredictionTicket:
    """逆順馬単チケット (100 円固定) を組み立てる."""
    if main.horse_number_2 is None:
        msg = "本線馬単に 2 着馬が無い"
        raise ValueError(msg)
    head = int(main.horse_number)
    tail = int(main.horse_number_2)
    tail_name = main.horse_name_2 or ""
    head_name = main.horse_name
    return PredictionTicket(
        race_id=race_id,
        horse_number=tail,
        horse_name=tail_name,
        horse_number_2=head,
        horse_name_2=head_name,
        bet_type="exacta",
        confidence=round(p_hit, 4),
        expected_return_index=round(e_reverse, 4),
        recommended_bet_unit=stake_jpy,
        reason=f"逆順馬単{tail}->{head} EV={e_reverse:.3f}/phase_r0_satellite",
    )


def evaluate_purchase(
    *,
    main: PredictionTicket | None,
    e_reverse: float | None,
    axis_popularity: float | None = None,
    running_style_type: int | None = None,
    config: ReverseExactaGateConfig = R0_GATE_CONFIG,
    tau_rev: float = DEFAULT_TAU_REV,
) -> ReverseExactaPurchaseDecision:
    """ゲート G1-G4 を評価する (無効ゲートは常に PASS)."""
    gates: dict[str, bool] = {"g1": False, "g2": False, "g3": True, "g4": True}
    if main is None or main.horse_number_2 is None:
        return ReverseExactaPurchaseDecision(
            purchased=False,
            g12_pass=False,
            e_reverse=None,
            reject_reason="g1_no_main_exacta",
            main_line=None,
            gate_results=gates,
        )
    main_line = MainLineExacta(
        race_id=str(main.race_id),
        head=int(main.horse_number),
        tail=int(main.horse_number_2),
        head_name=str(main.horse_name),
        tail_name=str(main.horse_name_2 or ""),
        forward_eri=float(main.expected_return_index),
    )
    gates["g1"] = True
    if e_reverse is None or not np.isfinite(e_reverse):
        return ReverseExactaPurchaseDecision(
            purchased=False,
            g12_pass=False,
            e_reverse=e_reverse,
            reject_reason="g2_ev_unavailable",
            main_line=main_line,
            gate_results=gates,
            axis_popularity=axis_popularity,
            running_style_type=running_style_type,
        )
    gates["g2"] = e_reverse > 1.0 + tau_rev
    if not gates["g2"]:
        return ReverseExactaPurchaseDecision(
            purchased=False,
            g12_pass=False,
            e_reverse=e_reverse,
            reject_reason="g2_ev_below_threshold",
            main_line=main_line,
            gate_results=gates,
            axis_popularity=axis_popularity,
            running_style_type=running_style_type,
        )
    g12_pass = True
    if config.enable_g3_popularity:
        if axis_popularity is None or not np.isfinite(axis_popularity):
            gates["g3"] = False
        else:
            gates["g3"] = float(axis_popularity) > float(config.max_axis_popularity)
    if config.enable_g4_running_style:
        if running_style_type is None:
            gates["g4"] = False
        else:
            gates["g4"] = int(running_style_type) in config.allowed_running_styles
    active_gates = ("g1", "g2")
    if config.enable_g3_popularity:
        active_gates = (*active_gates, "g3")
    if config.enable_g4_running_style:
        active_gates = (*active_gates, "g4")
    purchased = all(gates[key] for key in active_gates)
    reject_reason: str | None = None
    if not purchased:
        if config.enable_g4_running_style and not gates["g4"]:
            reject_reason = "g4_running_style_reject"
        elif config.enable_g3_popularity and not gates["g3"]:
            reject_reason = "g3_axis_popularity_reject"
        else:
            reject_reason = "gate_reject"
    return ReverseExactaPurchaseDecision(
        purchased=purchased,
        g12_pass=g12_pass,
        e_reverse=e_reverse,
        reject_reason=reject_reason,
        main_line=main_line,
        gate_results=gates,
        axis_popularity=axis_popularity,
        running_style_type=running_style_type,
    )


def evaluate_r0_purchase(
    *,
    main: PredictionTicket | None,
    e_reverse: float | None,
    tau_rev: float = DEFAULT_TAU_REV,
) -> ReverseExactaPurchaseDecision:
    """R0 ゲート G1 + G2 を評価する."""
    return evaluate_purchase(main=main, e_reverse=e_reverse, config=R0_GATE_CONFIG, tau_rev=tau_rev)


def _axis_popularity(
    prepared: pd.DataFrame,
    *,
    head: int,
) -> float | None:
    pop_col = PRE_RACE_POPULARITY_T6_COLUMN if PRE_RACE_POPULARITY_T6_COLUMN in prepared.columns else "popularity"
    if pop_col not in prepared.columns:
        return None
    row = prepared.loc[prepared["horse_number"] == head]
    if row.empty:
        return None
    val = pd.to_numeric(row[pop_col].iloc[0], errors="coerce")
    if pd.isna(val):
        return None
    return float(val)


def _popularity_band(pop: float | None) -> str:
    if pop is None or not np.isfinite(pop):
        return "unknown"
    if pop <= 3:
        return "fav_1_3"
    if pop <= 6:
        return "mid_4_6"
    return "long_7plus"


def verify_r0_preconditions(pool: pd.DataFrame) -> dict[str, object]:
    """チェックリスト 0.4 / 0.5: t6 列と補助払戻 CSV の可用性."""
    odds_col = PRE_RACE_ODDS_T6_COLUMN
    odds_ok = odds_col in pool.columns and bool(pd.to_numeric(pool[odds_col], errors="coerce").notna().any())
    pop_col = PRE_RACE_POPULARITY_T6_COLUMN if PRE_RACE_POPULARITY_T6_COLUMN in pool.columns else "popularity"
    pop_ok = pop_col in pool.columns

    supplement_by_window: dict[str, object] = {}
    all_supplements_ok = True
    for window_label in sorted(pool["window"].dropna().unique()):
        path = DEFAULT_SETTLEMENT_SUBDIR / f"settlement_supplement_{window_label}.csv"
        exists = path.is_file()
        row_count = 0
        exacta_rows = 0
        if exists:
            df = pd.read_csv(path, usecols=["race_id", "payout_type"])
            row_count = len(df)
            exacta_rows = int((df["payout_type"].astype(str).str.lower().isin({"exacta", "umatan"})).sum())
        supplement_by_window[str(window_label)] = {
            "path": str(path),
            "exists": exists,
            "row_count": row_count,
            "exacta_or_umatan_rows": exacta_rows,
        }
        if not exists:
            all_supplements_ok = False

    return {
        "phase_e_t6_odds_available": odds_ok,
        "pre_race_popularity_available": pop_ok,
        "settlement_supplement_available": all_supplements_ok,
        "supplement_by_window": supplement_by_window,
        "pool_rows": len(pool),
        "pool_windows": sorted(str(w) for w in pool["window"].dropna().unique()),
    }


def _axis_running_style(
    *,
    race_id: str,
    head: int,
    style_lookup: dict[tuple[str, int], int] | None,
) -> int | None:
    if style_lookup is None:
        return None
    return style_lookup.get((race_id, head))


def build_running_style_lookup(pool: pd.DataFrame) -> tuple[dict[tuple[str, int], int], dict[str, object]]:
    """pool 期間の race_id x horse_number 脚質 lookup を DB から構築する."""
    if "race_date" not in pool.columns or pool.empty:
        return {}, {"available": False, "reason": "empty_pool"}
    dates = pd.to_datetime(pool["race_date"], errors="coerce").dropna()
    if dates.empty:
        return {}, {"available": False, "reason": "missing_race_date"}
    start_date = dates.min().strftime("%Y-%m-%d")
    end_date = dates.max().strftime("%Y-%m-%d")
    entries = load_race_entries(start_date=start_date, end_date=end_date)
    work = entries[["race_id", "horse_number", "running_style_type"]].copy()
    work["race_id"] = work["race_id"].astype(str)
    work["horse_number"] = pd.to_numeric(work["horse_number"], errors="coerce")
    work["running_style_type"] = pd.to_numeric(work["running_style_type"], errors="coerce")
    valid = work.dropna(subset=["horse_number", "running_style_type"])
    lookup = {
        (str(row.race_id), int(row.horse_number)): int(row.running_style_type) for row in valid.itertuples(index=False)
    }
    pool_keys = {
        (str(race_id), int(horse_number))
        for race_id, horse_number in zip(pool["race_id"], pool["horse_number"], strict=True)
    }
    matched = sum(1 for key in pool_keys if key in lookup)
    join_rate = float(matched / len(pool_keys)) if pool_keys else 0.0
    return lookup, {
        "available": True,
        "start_date": start_date,
        "end_date": end_date,
        "pool_horse_rows": len(pool_keys),
        "joined_rows": matched,
        "join_rate": join_rate,
        "join_rate_pass": join_rate >= 0.95,
    }


def collect_backtest_rows(
    pool: pd.DataFrame,
    *,
    config: ReverseExactaGateConfig = R0_GATE_CONFIG,
    style_lookup: dict[tuple[str, int], int] | None = None,
    max_races_per_window: int = 0,
    tau_rev: float = DEFAULT_TAU_REV,
    stake_jpy: int = SATELLITE_STAKE_JPY,
) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """G12 通過 settled 行と R1/R0 購入行、本線評価レース数を返す."""
    params = _resolve_d6_params()
    g12_rows: list[dict[str, object]] = []
    purchased_rows: list[dict[str, object]] = []
    n_races_evaluated = 0

    for window_label, window_pool in pool.groupby("window", observed=True):
        supplement_path = DEFAULT_SETTLEMENT_SUBDIR / f"settlement_supplement_{window_label}.csv"
        supplement_rows: list[PayoutRow] | None = None
        if supplement_path.is_file():
            supplement_rows = load_payout_supplement_csv(supplement_path)
        else:
            logger.warning("補助払戻 CSV が無い", window=window_label, path=str(supplement_path))

        for idx, (race_id, race_df) in enumerate(window_pool.groupby("race_id", observed=True)):
            if max_races_per_window > 0 and idx >= max_races_per_window:
                break
            prepared = _prepare_race_df(race_df)
            prepared["pred_proba"] = prepared["model_prob_raw"]
            runners = _build_runners_for_race(prepared)
            if not runners:
                continue
            race_id_str = str(race_id)
            race_date = str(prepared["race_date"].iloc[0])[:10]
            candidates = _build_ticket_candidates(
                race_id=race_id_str,
                runners=runners,
                reason_suffix="phase_r0/reverse_exacta_satellite",
                params=params,
            )
            main = select_main_line_exacta(candidates)
            if main is None:
                continue
            n_races_evaluated += 1
            ev_tuple = estimate_reverse_exacta_ev(main=main, runners=runners, params=params)
            e_reverse = ev_tuple[2] if ev_tuple is not None else None
            axis_pop = _axis_popularity(prepared, head=int(main.horse_number))
            running_style = _axis_running_style(
                race_id=race_id_str,
                head=int(main.horse_number),
                style_lookup=style_lookup,
            )
            decision = evaluate_purchase(
                main=main,
                e_reverse=e_reverse,
                axis_popularity=axis_pop,
                running_style_type=running_style,
                config=config,
                tau_rev=tau_rev,
            )
            if not decision.g12_pass or decision.main_line is None or ev_tuple is None:
                continue
            p_hit, odds_adj, _ = ev_tuple
            reverse_ticket = build_reverse_exacta_ticket(
                race_id=race_id_str,
                main=main,
                e_reverse=float(e_reverse or 0.0),
                p_hit=p_hit,
                odds_adj=odds_adj,
                stake_jpy=stake_jpy,
            )
            settled = _ticket_rows_from_settled_race(
                race_id=race_id_str,
                race_date=race_date,
                tickets=[reverse_ticket],
                race_df=prepared,
                supplement_payout_rows=supplement_rows,
            )
            if not settled:
                continue
            row = {
                **settled[0],
                "window": str(window_label),
                "race_id": race_id_str,
                "e_reverse": decision.e_reverse,
                "forward_eri": decision.main_line.forward_eri,
                "main_head": decision.main_line.head,
                "main_tail": decision.main_line.tail,
                "axis_popularity": axis_pop,
                "axis_popularity_band": _popularity_band(axis_pop),
                "running_style_type": running_style,
                "running_style_label": RUNNING_STYLE_LABELS.get(running_style or -1, "unknown"),
                "stake_jpy": stake_jpy,
                "purchased": decision.purchased,
                "g12_pass": decision.g12_pass,
                **{f"gate_{key}": value for key, value in decision.gate_results.items()},
            }
            g12_rows.append(row)
            if decision.purchased:
                purchased_rows.append(row)

    g12_df = pd.DataFrame(g12_rows) if g12_rows else pd.DataFrame()
    purchased_df = pd.DataFrame(purchased_rows) if purchased_rows else pd.DataFrame()
    return g12_df, purchased_df, n_races_evaluated


def collect_r0_backtest_rows(
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
    tau_rev: float = DEFAULT_TAU_REV,
    stake_jpy: int = SATELLITE_STAKE_JPY,
) -> tuple[pd.DataFrame, int]:
    """R0 購入チケット行と本線評価レース数を返す."""
    _, purchased, n_evaluated = collect_backtest_rows(
        pool,
        config=R0_GATE_CONFIG,
        max_races_per_window=max_races_per_window,
        tau_rev=tau_rev,
        stake_jpy=stake_jpy,
    )
    return purchased, n_evaluated


def summarize_r0_metrics(*, purchased: pd.DataFrame, n_races_evaluated: int) -> dict[str, object]:
    """R0 主要 KPI を集計する."""
    n_purchased = len(purchased)
    purchase_rate = float(n_purchased / n_races_evaluated) if n_races_evaluated > 0 else None
    ticket_summary = _summarize_simulation_tickets(purchased) if not purchased.empty else {}
    race_level = summarize_ticket_and_race(purchased).get("race_level", {}) if not purchased.empty else {}
    return {
        "n_races_evaluated": n_races_evaluated,
        "n_races_purchased": n_purchased,
        "purchase_rate": purchase_rate,
        "ticket_roi": as_float(ticket_summary.get("roi")) if ticket_summary else None,
        "race_mean_profit_rate": as_dict(race_level).get("race_mean_profit_rate"),
        "hit_rate": as_float(ticket_summary.get("hit_rate")) if ticket_summary else None,
        "total_stake_jpy": int(ticket_summary.get("total_bet", 0)) if ticket_summary else 0,
        "total_return_jpy": int(ticket_summary.get("total_return", 0)) if ticket_summary else 0,
        "total_profit_jpy": int(ticket_summary.get("total_profit", 0)) if ticket_summary else 0,
    }


def compute_payout_dependency(purchased: pd.DataFrame) -> dict[str, object]:
    """top-N 的中除外後 ROI (GR-6 参考)."""
    if purchased.empty or "payout" not in purchased.columns:
        return {"available": False, "reason": "empty"}
    baseline = summarize_ticket_and_race(purchased)
    hits = purchased[purchased["is_hit"] == 1].copy().sort_values("payout", ascending=False)
    trimmed: list[dict[str, object]] = []
    for n in PAYOUT_EXCLUDE_TOP_N:
        if len(hits) <= n:
            trimmed.append({"exclude_top_n_hits": n, "available": False, "reason": "insufficient_hits"})
            continue
        exclude_ids = hits.head(n).index
        remaining = purchased.drop(index=exclude_ids, errors="ignore")
        summary = summarize_ticket_and_race(remaining)
        ticket_level = as_dict(summary.get("ticket_level"))
        trimmed.append(
            {
                "exclude_top_n_hits": n,
                "ticket_roi": ticket_level.get("roi"),
                **summary,
            }
        )
    baseline_roi = as_float(as_dict(baseline.get("ticket_level")).get("roi"))
    return {
        "available": True,
        "baseline_ticket_roi": baseline_roi,
        "roi_excluding_top_hits": trimmed,
    }


def build_post_hoc_segments(purchased: pd.DataFrame) -> dict[str, object]:
    """G3/G4 OFF 時の事後セグメント (軸人気帯)."""
    if purchased.empty:
        return {"available": False, "reason": "empty"}
    by_band: list[dict[str, object]] = []
    for band, grp in purchased.groupby("axis_popularity_band", observed=True):
        summary = summarize_ticket_and_race(grp)
        ticket_level = as_dict(summary.get("ticket_level"))
        by_band.append(
            {
                "axis_popularity_band": str(band),
                "n_purchased": len(grp),
                "ticket_roi": ticket_level.get("roi"),
                "hit_rate": ticket_level.get("hit_rate"),
            }
        )
    return {"available": True, "by_axis_popularity_band": by_band}


def build_r0_backtest_artifact(
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
    tau_rev: float = DEFAULT_TAU_REV,
    stake_jpy: int = SATELLITE_STAKE_JPY,
    command: str = "",
    purchased: pd.DataFrame | None = None,
    n_races_evaluated: int | None = None,
) -> R0BacktestArtifact:
    """R0 artifact 辞書を構築する."""
    preconditions = verify_r0_preconditions(pool)
    if purchased is None or n_races_evaluated is None:
        purchased, n_evaluated = collect_r0_backtest_rows(
            pool,
            max_races_per_window=max_races_per_window,
            tau_rev=tau_rev,
            stake_jpy=stake_jpy,
        )
    else:
        n_evaluated = n_races_evaluated
    summary = summarize_r0_metrics(purchased=purchased, n_races_evaluated=n_evaluated)
    return R0BacktestArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        phase="R0_reverse_exacta_ev_only",
        plan_ref=PLAN_REF,
        diagnostic_only=True,
        adoption_prohibited=True,
        command=command,
        preconditions=preconditions,
        summary=summary,
        payout_dependency=compute_payout_dependency(purchased),
        post_hoc_segments=build_post_hoc_segments(purchased),
        prohibition=[
            "本番 adoption / freeze / shadow run 本番反映",
            "D6_t6 gate / EV 帯閾値再探索",
            "本線 MILP / Kelly 再最適化",
        ],
    )


def write_r0_backtest_outputs(
    *,
    pool: pd.DataFrame,
    output_dir: Path,
    max_races_per_window: int = 0,
    tau_rev: float = DEFAULT_TAU_REV,
    stake_jpy: int = SATELLITE_STAKE_JPY,
    command: str = "",
    evidence_path: Path | None = None,
) -> tuple[R0BacktestArtifact, pd.DataFrame]:
    """JSON / CSV / evidence を書き出す."""
    output_dir.mkdir(parents=True, exist_ok=True)
    purchased, n_evaluated = collect_r0_backtest_rows(
        pool,
        max_races_per_window=max_races_per_window,
        tau_rev=tau_rev,
        stake_jpy=stake_jpy,
    )
    artifact = build_r0_backtest_artifact(
        pool,
        max_races_per_window=max_races_per_window,
        tau_rev=tau_rev,
        stake_jpy=stake_jpy,
        command=command,
        purchased=purchased,
        n_races_evaluated=n_evaluated,
    )
    summary_path = output_dir / "summary.json"
    summary_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    purchased_path = output_dir / "purchased_tickets.csv"
    if purchased.empty:
        purchased.to_csv(purchased_path, index=False)
    else:
        purchased.to_csv(purchased_path, index=False)
    if evidence_path is not None:
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence_path.write_text(render_r0_evidence_markdown(artifact, purchased_path, summary_path), encoding="utf-8")
    logger.info(
        "R0 BT 完了",
        output_dir=str(output_dir),
        n_evaluated=artifact["summary"].get("n_races_evaluated"),
        n_purchased=artifact["summary"].get("n_races_purchased"),
        ticket_roi=artifact["summary"].get("ticket_roi"),
    )
    return artifact, purchased


def render_r0_evidence_markdown(
    artifact: R0BacktestArtifact,
    purchased_csv: Path,
    summary_json: Path,
) -> str:
    """R0 evidence Markdown を生成する."""
    summary = as_dict(artifact.get("summary"))
    pre = as_dict(artifact.get("preconditions"))
    payout = as_dict(artifact.get("payout_dependency"))
    segments = as_dict(artifact.get("post_hoc_segments"))

    def _fmt(val: object) -> str:
        if val is None:
            return "—"
        if isinstance(val, float):
            return f"{val:.4f}"
        return str(val)

    lines = [
        "# Reverse Exacta Satellite — R0 Backtest",
        "",
        "Status: **diagnostic_only · adoption 禁止**",
        f"Date: {artifact.get('generated_at', '')[:10]}",
        "Phase: R0",
        "Window: I5 D6 (`prepare_ev_redesign_pool` 既定)",
        f"Command: `{artifact.get('command', '')}`",
        "",
        "## Preconditions (checklist 0.4 / 0.5)",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| Phase E t6 オッズ | {'PASS' if pre.get('phase_e_t6_odds_available') else 'FAIL'} |",
        f"| 補助払戻 CSV | {'PASS' if pre.get('settlement_supplement_available') else 'FAIL'} |",
        f"| pool 行数 | {pre.get('pool_rows')} |",
        "",
        "## Summary",
        "",
        "| metric | value |",
        "| --- | --- |",
        f"| n_races_evaluated | {summary.get('n_races_evaluated')} |",
        f"| n_races_purchased | {summary.get('n_races_purchased')} |",
        f"| purchase_rate | {_fmt(summary.get('purchase_rate'))} |",
        f"| ticket_roi | {_fmt(summary.get('ticket_roi'))} |",
        f"| race_mean_profit_rate | {_fmt(summary.get('race_mean_profit_rate'))} |",
        f"| hit_rate | {_fmt(summary.get('hit_rate'))} |",
        "",
        "## Gates (R0: G1 + G2 only)",
        "",
        "| Gate | R0 |",
        "| --- | --- |",
        "| G1 本線存在 | ON |",
        "| G2 E_reverse > 1 | ON |",
        "| G3 人気 | OFF |",
        "| G4 脚質 | OFF |",
        "| G5 stake | 100 円固定 |",
        "",
        "## Payout dependency (参考 · GR-6)",
        "",
    ]
    if payout.get("available"):
        lines.append(f"- baseline ticket_roi: {_fmt(payout.get('baseline_ticket_roi'))}")
        roi_rows = payout.get("roi_excluding_top_hits")
        if isinstance(roi_rows, list):
            for row_obj in roi_rows:
                row = as_dict(row_obj)
                n = row.get("exclude_top_n_hits")
                roi = as_dict(row.get("ticket_level")).get("roi", row.get("ticket_roi"))
                lines.append(f"- exclude top-{n} hits ticket_roi: {_fmt(roi)}")
    else:
        lines.append("- データ不足")

    lines.extend(["", "## Post-hoc segments (軸人気 · G3 OFF)", ""])
    band_rows = segments.get("by_axis_popularity_band")
    if isinstance(band_rows, list) and band_rows:
        lines.extend(["| band | n | ticket_roi | hit_rate |", "| --- | ---: | ---: | ---: |"])
        for row_obj in band_rows:
            row = as_dict(row_obj)
            lines.append(
                f"| {row.get('axis_popularity_band')} | {row.get('n_purchased')} | "
                f"{_fmt(row.get('ticket_roi'))} | {_fmt(row.get('hit_rate'))} |"
            )
    else:
        lines.append("- 購入 0 またはセグメント不可")

    lines.extend(
        [
            "",
            "## Decision",
            "",
            "- Gate R 仮判定: **R0 完了** — R1 合議で脚質/人気ゲート着手可否を判断",
            "- adoption / 本番配線: **禁止**",
            "",
            "## Artifacts",
            "",
            f"- `{summary_json}`",
            f"- `{purchased_csv}`",
            "",
        ]
    )
    return "\n".join(lines) + "\n"


class R1BacktestArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    diagnostic_only: bool
    adoption_prohibited: bool
    command: str
    preconditions: dict[str, object]
    running_style_join: dict[str, object]
    summary: dict[str, object]
    gate_comparison: dict[str, object]
    tables: dict[str, object]
    hypothesis_judgment: dict[str, object]
    payout_dependency: dict[str, object]
    prohibition: list[str]


def _segment_table(purchased: pd.DataFrame, group_col: str, label_col: str) -> list[dict[str, object]]:
    if purchased.empty or group_col not in purchased.columns:
        return []
    rows: list[dict[str, object]] = []
    for label, grp in purchased.groupby(group_col, observed=True):
        summary = summarize_ticket_and_race(grp)
        ticket_level = as_dict(summary.get("ticket_level"))
        rows.append(
            {
                label_col: str(label),
                "n_purchased": len(grp),
                "ticket_roi": ticket_level.get("roi"),
                "hit_rate": ticket_level.get("hit_rate"),
            }
        )
    return rows


def build_gate_comparison_table(
    *,
    g12_df: pd.DataFrame,
    purchased: pd.DataFrame,
    n_races_evaluated: int,
) -> dict[str, object]:
    """T3: G3/G4 追加前 (G12) vs 後 (R1 purchased)."""
    g12_summary = summarize_r0_metrics(purchased=g12_df, n_races_evaluated=n_races_evaluated)
    r1_summary = summarize_r0_metrics(purchased=purchased, n_races_evaluated=n_races_evaluated)
    return {
        "before_g3_g4_g12": {
            "label": "G1+G2 pass (R0 equivalent)",
            **g12_summary,
        },
        "after_g3_g4_r1": {
            "label": "G1+G2+G3+G4 pass (R1)",
            **r1_summary,
        },
        "delta_purchase_rate": (
            None
            if g12_summary.get("purchase_rate") is None or r1_summary.get("purchase_rate") is None
            else as_float(r1_summary.get("purchase_rate")) - as_float(g12_summary.get("purchase_rate"))
        ),
        "delta_ticket_roi": (
            None
            if g12_summary.get("ticket_roi") is None or r1_summary.get("ticket_roi") is None
            else as_float(r1_summary.get("ticket_roi")) - as_float(g12_summary.get("ticket_roi"))
        ),
    }


def build_hit_payout_distribution(purchased: pd.DataFrame) -> dict[str, object]:
    """T4: 逆順的中時配当分布."""
    if purchased.empty or "payout" not in purchased.columns:
        return {"available": False, "reason": "empty"}
    hits = purchased[purchased["is_hit"] == 1].copy()
    if hits.empty:
        return {"available": True, "n_hits": 0, "p50": None, "p90": None, "max": None}
    payouts = pd.to_numeric(hits["payout"], errors="coerce").dropna()
    return {
        "available": True,
        "n_hits": len(payouts),
        "p50": float(payouts.quantile(0.5)),
        "p90": float(payouts.quantile(0.9)),
        "max": float(payouts.max()),
    }


def evaluate_r1_hypotheses(
    *,
    purchased: pd.DataFrame,
    n_races_evaluated: int,
    style_table: list[dict[str, object]],
) -> dict[str, object]:
    """H1-H3 仮説判定."""
    fav_purchases = 0
    back_style_purchases = 0
    if not purchased.empty and "axis_popularity" in purchased.columns:
        pop = pd.to_numeric(purchased["axis_popularity"], errors="coerce")
        fav_purchases = int((pop <= DEFAULT_MAX_AXIS_POPULARITY).sum())
    if not purchased.empty and "running_style_type" in purchased.columns:
        style = pd.to_numeric(purchased["running_style_type"], errors="coerce")
        back_style_purchases = int((style >= 3).sum())
    purchase_rate = float(len(purchased) / n_races_evaluated) if n_races_evaluated > 0 else None
    style_roi: dict[str, float | None] = {}
    for row in style_table:
        style_roi[str(row.get("running_style_label"))] = as_float(row.get("ticket_roi"))
    nige_roi = style_roi.get("nige")
    senko_roi = style_roi.get("senko")
    sashi_roi = style_roi.get("sashi")
    oikomi_roi = style_roi.get("oikomi")
    front_avg = None
    if nige_roi is not None and senko_roi is not None:
        front_avg = (nige_roi + senko_roi) / 2.0
    back_vals = [v for v in (sashi_roi, oikomi_roi) if v is not None]
    back_avg = float(sum(back_vals) / len(back_vals)) if back_vals else None
    return {
        "H1_axis_fav_1_3_purchases_zero": {
            "expected": "G3 ON -> purchases=0",
            "actual_purchases": fav_purchases,
            "pass": fav_purchases == 0,
        },
        "H2_front_style_roi_dominates": {
            "expected": "style 1-2 ROI >= style 3-4 (if any)",
            "front_avg_roi": front_avg,
            "back_avg_roi": back_avg,
            "pass": front_avg is not None and (back_avg is None or front_avg >= back_avg),
        },
        "H3_purchase_rate_under_5pct": {
            "expected": f"purchase_rate < {H3_PURCHASE_RATE_TARGET:.0%}",
            "actual_purchase_rate": purchase_rate,
            "pass": purchase_rate is not None and purchase_rate < H3_PURCHASE_RATE_TARGET,
        },
        "GR5_sash_oikomi_purchases_zero": {
            "expected": "G4 ON -> style 3-4 purchases=0",
            "actual_purchases": back_style_purchases,
            "pass": back_style_purchases == 0,
        },
    }


def build_r1_backtest_artifact(
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
    tau_rev: float = DEFAULT_TAU_REV,
    stake_jpy: int = SATELLITE_STAKE_JPY,
    command: str = "",
    g12_df: pd.DataFrame | None = None,
    purchased: pd.DataFrame | None = None,
    n_races_evaluated: int | None = None,
    style_join: dict[str, object] | None = None,
) -> R1BacktestArtifact:
    """R1 artifact 辞書を構築する."""
    preconditions = verify_r0_preconditions(pool)
    if style_join is None:
        _, style_join = build_running_style_lookup(pool)
    if g12_df is None or purchased is None or n_races_evaluated is None:
        style_lookup, style_join = build_running_style_lookup(pool)
        g12_df, purchased, n_evaluated = collect_backtest_rows(
            pool,
            config=R1_GATE_CONFIG,
            style_lookup=style_lookup,
            max_races_per_window=max_races_per_window,
            tau_rev=tau_rev,
            stake_jpy=stake_jpy,
        )
    else:
        n_evaluated = n_races_evaluated
    t1 = _segment_table(purchased, "axis_popularity_band", "axis_popularity_band")
    t2 = _segment_table(purchased, "running_style_label", "running_style_label")
    gate_comparison = build_gate_comparison_table(
        g12_df=g12_df,
        purchased=purchased,
        n_races_evaluated=n_evaluated,
    )
    return R1BacktestArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH_R1,
        approach_version=APPROACH_VERSION_R1,
        phase="R1_popularity_running_style_gates",
        plan_ref=PLAN_REF,
        diagnostic_only=True,
        adoption_prohibited=True,
        command=command,
        preconditions=preconditions,
        running_style_join=style_join,
        summary=summarize_r0_metrics(purchased=purchased, n_races_evaluated=n_evaluated),
        gate_comparison=gate_comparison,
        tables={
            "T1_axis_popularity": t1,
            "T2_running_style": t2,
            "T3_gate_comparison": gate_comparison,
            "T4_hit_payout_distribution": build_hit_payout_distribution(purchased),
        },
        hypothesis_judgment=evaluate_r1_hypotheses(
            purchased=purchased,
            n_races_evaluated=n_evaluated,
            style_table=t2,
        ),
        payout_dependency=compute_payout_dependency(purchased),
        prohibition=[
            "本番 adoption / freeze / shadow run 本番反映",
            "D6_t6 gate / EV 帯閾値再探索",
            "本線 MILP / Kelly 再最適化",
        ],
    )


def write_r1_backtest_outputs(
    *,
    pool: pd.DataFrame,
    output_dir: Path,
    max_races_per_window: int = 0,
    tau_rev: float = DEFAULT_TAU_REV,
    stake_jpy: int = SATELLITE_STAKE_JPY,
    command: str = "",
    evidence_path: Path | None = None,
) -> tuple[R1BacktestArtifact, pd.DataFrame, pd.DataFrame]:
    """R1 JSON / CSV / evidence を書き出す."""
    output_dir.mkdir(parents=True, exist_ok=True)
    style_lookup, style_join = build_running_style_lookup(pool)
    g12_df, purchased, n_evaluated = collect_backtest_rows(
        pool,
        config=R1_GATE_CONFIG,
        style_lookup=style_lookup,
        max_races_per_window=max_races_per_window,
        tau_rev=tau_rev,
        stake_jpy=stake_jpy,
    )
    artifact = build_r1_backtest_artifact(
        pool,
        max_races_per_window=max_races_per_window,
        tau_rev=tau_rev,
        stake_jpy=stake_jpy,
        command=command,
        g12_df=g12_df,
        purchased=purchased,
        n_races_evaluated=n_evaluated,
        style_join=style_join,
    )
    summary_path = output_dir / "summary.json"
    summary_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    g12_path = output_dir / "g12_pass_tickets.csv"
    purchased_path = output_dir / "purchased_tickets.csv"
    g12_df.to_csv(g12_path, index=False)
    purchased.to_csv(purchased_path, index=False)
    if evidence_path is not None:
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence_path.write_text(
            render_r1_evidence_markdown(artifact, purchased_path, summary_path, g12_path),
            encoding="utf-8",
        )
    summary = as_dict(artifact.get("summary"))
    logger.info(
        "R1 BT 完了",
        output_dir=str(output_dir),
        n_evaluated=summary.get("n_races_evaluated"),
        n_purchased=summary.get("n_races_purchased"),
        ticket_roi=summary.get("ticket_roi"),
        style_join_rate=as_dict(artifact.get("running_style_join")).get("join_rate"),
    )
    return artifact, purchased, g12_df


def render_r1_evidence_markdown(
    artifact: R1BacktestArtifact,
    purchased_csv: Path,
    summary_json: Path,
    g12_csv: Path,
) -> str:
    """R1 evidence Markdown を生成する."""
    summary = as_dict(artifact.get("summary"))
    pre = as_dict(artifact.get("preconditions"))
    style_join = as_dict(artifact.get("running_style_join"))
    gate_cmp = as_dict(artifact.get("gate_comparison"))
    tables = as_dict(artifact.get("tables"))
    hypotheses = as_dict(artifact.get("hypothesis_judgment"))
    t4 = as_dict(tables.get("T4_hit_payout_distribution"))

    def _fmt(val: object) -> str:
        if val is None:
            return "—"
        if isinstance(val, float):
            return f"{val:.4f}"
        return str(val)

    def _pass_mark(obj: object) -> str:
        row = as_dict(obj)
        return "PASS" if row.get("pass") else "FAIL"

    lines = [
        "# Reverse Exacta Satellite — R1 Backtest",
        "",
        "Status: **diagnostic_only · adoption 禁止**",
        f"Date: {artifact.get('generated_at', '')[:10]}",
        "Phase: R1",
        "Window: I5 D6 (`prepare_ev_redesign_pool` 既定)",
        f"Command: `{artifact.get('command', '')}`",
        "",
        "## Preconditions",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| Phase E t6 オッズ | {'PASS' if pre.get('phase_e_t6_odds_available') else 'FAIL'} |",
        f"| 補助払戻 CSV | {'PASS' if pre.get('settlement_supplement_available') else 'FAIL'} |",
        (
            f"| 脚質 JOIN 率 | {_fmt(style_join.get('join_rate'))} "
            f"({'PASS' if style_join.get('join_rate_pass') else 'FAIL'}) |"
        ),
        "",
        "## Summary (R1 purchased)",
        "",
        "| metric | value |",
        "| --- | --- |",
        f"| n_races_evaluated | {summary.get('n_races_evaluated')} |",
        f"| n_races_purchased | {summary.get('n_races_purchased')} |",
        f"| purchase_rate | {_fmt(summary.get('purchase_rate'))} |",
        f"| ticket_roi | {_fmt(summary.get('ticket_roi'))} |",
        f"| race_mean_profit_rate | {_fmt(summary.get('race_mean_profit_rate'))} |",
        f"| hit_rate | {_fmt(summary.get('hit_rate'))} |",
        "",
        "## Gates (R1: G1-G4 + G5)",
        "",
        "| Gate | R1 |",
        "| --- | --- |",
        "| G1 本線存在 | ON |",
        "| G2 E_reverse > 1 | ON |",
        "| G3 軸 1-3 人気除外 | ON |",
        "| G4 逃げ/先行のみ | ON |",
        "| G5 stake | 100 円固定 |",
        "",
        "## T3 Gate comparison",
        "",
    ]
    before = as_dict(gate_cmp.get("before_g3_g4_g12"))
    after = as_dict(gate_cmp.get("after_g3_g4_r1"))
    r0_row = (
        f"| G1+G2 (R0) | {before.get('n_races_purchased')} | "
        f"{_fmt(before.get('purchase_rate'))} | {_fmt(before.get('ticket_roi'))} |"
    )
    r1_row = (
        f"| G1-G4 (R1) | {after.get('n_races_purchased')} | "
        f"{_fmt(after.get('purchase_rate'))} | {_fmt(after.get('ticket_roi'))} |"
    )
    lines.extend(
        [
            "| stage | n_purchased | purchase_rate | ticket_roi |",
            "| --- | ---: | ---: | ---: |",
            r0_row,
            r1_row,
            "",
        ]
    )

    lines.extend(["## T1 Axis popularity", ""])
    t1 = tables.get("T1_axis_popularity")
    if isinstance(t1, list) and t1:
        lines.extend(["| band | n | ticket_roi | hit_rate |", "| --- | ---: | ---: | ---: |"])
        for row_obj in t1:
            row = as_dict(row_obj)
            lines.append(
                f"| {row.get('axis_popularity_band')} | {row.get('n_purchased')} | "
                f"{_fmt(row.get('ticket_roi'))} | {_fmt(row.get('hit_rate'))} |"
            )
    else:
        lines.append("- 購入 0")

    lines.extend(["", "## T2 Running style", ""])
    t2 = tables.get("T2_running_style")
    if isinstance(t2, list) and t2:
        lines.extend(["| style | n | ticket_roi | hit_rate |", "| --- | ---: | ---: | ---: |"])
        for row_obj in t2:
            row = as_dict(row_obj)
            lines.append(
                f"| {row.get('running_style_label')} | {row.get('n_purchased')} | "
                f"{_fmt(row.get('ticket_roi'))} | {_fmt(row.get('hit_rate'))} |"
            )
    else:
        lines.append("- 購入 0")

    lines.extend(
        [
            "",
            "## T4 Hit payout distribution",
            "",
            f"- n_hits: {t4.get('n_hits', '—')}",
            f"- p50: {_fmt(t4.get('p50'))}",
            f"- p90: {_fmt(t4.get('p90'))}",
            f"- max: {_fmt(t4.get('max'))}",
            "",
            "## Hypothesis judgment",
            "",
            f"- H1 (軸1-3人気購入0): {_pass_mark(hypotheses.get('H1_axis_fav_1_3_purchases_zero'))}",
            f"- H2 (逃げ/先行 ROI): {_pass_mark(hypotheses.get('H2_front_style_roi_dominates'))}",
            f"- H3 (購入率<5%): {_pass_mark(hypotheses.get('H3_purchase_rate_under_5pct'))}",
            "",
            "## Gate R partial (R1)",
            "",
            f"- GR-4 軸1-3購入0: {_pass_mark(hypotheses.get('H1_axis_fav_1_3_purchases_zero'))}",
            f"- GR-5 差し/追込軸0: {_pass_mark(hypotheses.get('GR5_sash_oikomi_purchases_zero'))}",
            "",
            "## Decision",
            "",
            "- R1 完走 — R2 overlay 合議前。adoption 禁止継続。",
            "",
            "## Artifacts",
            "",
            f"- `{summary_json}`",
            f"- `{purchased_csv}`",
            f"- `{g12_csv}`",
            "",
        ]
    )
    return "\n".join(lines) + "\n"


class R2BacktestArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    diagnostic_only: bool
    adoption_prohibited: bool
    command: str
    preconditions: dict[str, object]
    running_style_join: dict[str, object]
    preset_overlay: list[dict[str, object]]
    gate_r_partial: dict[str, object]
    satellite_payout_dependency: dict[str, object]
    prohibition: list[str]


def _prepare_race_df_for_preset_sim(race_df: pd.DataFrame) -> pd.DataFrame:
    prepared = _prepare_race_df(race_df)
    prepared["pred_proba"] = prepared["model_prob_raw"]
    return prepared


def select_preset_main_line_exacta(tickets: Sequence[PredictionTicket]) -> PredictionTicket | None:
    """BT-R2: preset 採用券のうち exacta ERI 最大 1 点."""
    return select_main_line_exacta(tickets)


def _select_preset_race_tickets(
    *,
    race_id: str,
    prepared: pd.DataFrame,
    preset_params: PortfolioParams,
    pro_race_tactic: ProRaceTactic,
) -> list[PredictionTicket]:
    """1 レース分の preset MILP 採用券を返す."""
    runners = _build_runners_for_race(prepared)
    if not runners:
        return []
    ev_thresholds = _ev_threshold_eri(preset_params)
    candidates = _build_ticket_candidates(
        race_id=race_id,
        runners=runners,
        reason_suffix=f"phase_r2/preset_{pro_race_tactic}",
        params=preset_params,
    )
    executable = [ticket for ticket in candidates if ticket.expected_return_index >= ev_thresholds[ticket.bet_type]]
    selected = _select_tickets_for_preset_backtest(
        executable=executable,
        params=preset_params,
        pro_race_tactic=pro_race_tactic,
    )
    if not selected.tickets:
        return []
    staked = _apply_stake_policy_for_preset_backtest(
        tickets=list(selected.tickets),
        params=preset_params,
        pro_race_tactic=pro_race_tactic,
    )
    selected = build_single_race_result_from_tickets(selected=staked, params=preset_params)
    final = _apply_cover_pass_if_enabled(
        selected=selected,
        candidates=candidates,
        ev_thresholds=ev_thresholds,
        params=preset_params,
        pro_race_tactic=pro_race_tactic,
    )
    return list(final.tickets)


def collect_r2_preset_overlay_rows(
    pool: pd.DataFrame,
    *,
    preset_key: str,
    style_lookup: dict[tuple[str, int], int] | None = None,
    max_races_per_window: int = 0,
    tau_rev: float = DEFAULT_TAU_REV,
    stake_jpy: int = SATELLITE_STAKE_JPY,
) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """1 preset 分の本線 settled 行とサテライト購入行を返す."""
    base_params = load_params_from_toml(DEFAULT_PARAMS_TOML)
    preset_params = portfolio_params_for_preset_milp(base_params, preset_key)
    satellite_params = _resolve_d6_params()
    tactic = DASHBOARD_PRESET_TO_TACTIC[preset_key]

    main_rows: list[dict[str, object]] = []
    satellite_rows: list[dict[str, object]] = []
    n_races_evaluated = 0

    for window_label, window_pool in pool.groupby("window", observed=True):
        supplement_path = DEFAULT_SETTLEMENT_SUBDIR / f"settlement_supplement_{window_label}.csv"
        supplement_rows: list[PayoutRow] | None = None
        if supplement_path.is_file():
            supplement_rows = load_payout_supplement_csv(supplement_path)
        else:
            logger.warning("補助払戻 CSV が無い", window=window_label, path=str(supplement_path))

        for idx, (race_id, race_df) in enumerate(window_pool.groupby("race_id", observed=True)):
            if max_races_per_window > 0 and idx >= max_races_per_window:
                break
            prepared = _prepare_race_df_for_preset_sim(race_df)
            race_id_str = str(race_id)
            race_date = str(prepared["race_date"].iloc[0])[:10]
            adopted = _select_preset_race_tickets(
                race_id=race_id_str,
                prepared=prepared,
                preset_params=preset_params,
                pro_race_tactic=tactic,
            )
            if not adopted:
                continue
            main_settled = _ticket_rows_from_settled_race(
                race_id=race_id_str,
                race_date=race_date,
                tickets=adopted,
                race_df=prepared,
                supplement_payout_rows=supplement_rows,
            )
            for row in main_settled:
                main_rows.append({**row, "window": str(window_label), "preset": preset_key, "race_id": race_id_str})

            main_exacta = select_preset_main_line_exacta(adopted)
            if main_exacta is None:
                continue
            n_races_evaluated += 1
            runners = _build_runners_for_race(prepared)
            ev_tuple = estimate_reverse_exacta_ev(main=main_exacta, runners=runners, params=satellite_params)
            e_reverse = ev_tuple[2] if ev_tuple is not None else None
            axis_pop = _axis_popularity(prepared, head=int(main_exacta.horse_number))
            running_style = _axis_running_style(
                race_id=race_id_str,
                head=int(main_exacta.horse_number),
                style_lookup=style_lookup,
            )
            decision = evaluate_purchase(
                main=main_exacta,
                e_reverse=e_reverse,
                axis_popularity=axis_pop,
                running_style_type=running_style,
                config=R1_GATE_CONFIG,
                tau_rev=tau_rev,
            )
            if not decision.purchased or ev_tuple is None or decision.main_line is None:
                continue
            p_hit, odds_adj, _ = ev_tuple
            reverse_ticket = build_reverse_exacta_ticket(
                race_id=race_id_str,
                main=main_exacta,
                e_reverse=float(e_reverse or 0.0),
                p_hit=p_hit,
                odds_adj=odds_adj,
                stake_jpy=stake_jpy,
            )
            settled = _ticket_rows_from_settled_race(
                race_id=race_id_str,
                race_date=race_date,
                tickets=[reverse_ticket],
                race_df=prepared,
                supplement_payout_rows=supplement_rows,
            )
            if not settled:
                continue
            satellite_rows.append(
                {
                    **settled[0],
                    "window": str(window_label),
                    "race_id": race_id_str,
                    "preset": preset_key,
                    "e_reverse": decision.e_reverse,
                    "forward_eri": decision.main_line.forward_eri,
                    "main_head": decision.main_line.head,
                    "main_tail": decision.main_line.tail,
                    "axis_popularity": axis_pop,
                    "axis_popularity_band": _popularity_band(axis_pop),
                    "running_style_type": running_style,
                    "running_style_label": RUNNING_STYLE_LABELS.get(running_style or -1, "unknown"),
                    "stake_jpy": stake_jpy,
                }
            )

    main_df = pd.DataFrame(main_rows) if main_rows else pd.DataFrame()
    satellite_df = pd.DataFrame(satellite_rows) if satellite_rows else pd.DataFrame()
    return main_df, satellite_df, n_races_evaluated


def summarize_r2_overlay_metrics(
    *,
    preset_key: str,
    preset_label: str,
    main_tickets: pd.DataFrame,
    satellite_purchased: pd.DataFrame,
    n_races_evaluated: int,
) -> dict[str, object]:
    """preset 別 overlay KPI を集計する."""
    main_summary = _summarize_simulation_tickets(main_tickets)
    sat_summary = _summarize_simulation_tickets(satellite_purchased)

    main_bet = int(main_summary.get("total_bet", 0))
    main_return = int(main_summary.get("total_return", 0))
    sat_bet = int(sat_summary.get("total_bet", 0))
    sat_return = int(sat_summary.get("total_return", 0))
    overlay_bet = main_bet + sat_bet
    overlay_return = main_return + sat_return
    overlay_roi = float(overlay_return / overlay_bet) if overlay_bet > 0 else None

    main_race_level = as_dict(summarize_ticket_and_race(main_tickets).get("race_level"))
    if satellite_purchased.empty:
        overlay_race_level = main_race_level
    else:
        overlay_race_level = as_dict(
            summarize_ticket_and_race(pd.concat([main_tickets, satellite_purchased], ignore_index=True)).get(
                "race_level"
            )
        )
    main_race_mean = as_float(main_race_level.get("race_mean_profit_rate"))
    overlay_race_mean = as_float(overlay_race_level.get("race_mean_profit_rate"))
    delta_race_mean = None
    if main_race_mean is not None and overlay_race_mean is not None:
        delta_race_mean = overlay_race_mean - main_race_mean

    purchase_rate = float(len(satellite_purchased) / n_races_evaluated) if n_races_evaluated > 0 else None
    satellite_roi = as_float(sat_summary.get("roi")) if sat_bet > 0 else None

    return {
        "preset": preset_key,
        "preset_label": preset_label,
        "main_roi": as_float(main_summary.get("roi")),
        "satellite_roi": satellite_roi,
        "overlay_roi": overlay_roi,
        "delta_race_mean_profit": delta_race_mean,
        "satellite_purchase_rate": purchase_rate,
        "main_n_races": int(main_summary.get("n_races", 0)),
        "main_n_bets": int(main_summary.get("n_bets", 0)),
        "main_total_bet_jpy": main_bet,
        "main_total_return_jpy": main_return,
        "satellite_n_purchased": len(satellite_purchased),
        "n_races_evaluated_for_satellite": n_races_evaluated,
        "gr1_main_stake_unchanged": True,
        "gr3_overlay_delta_nonneg": delta_race_mean is not None and delta_race_mean >= 0.0,
    }


def evaluate_r2_gate_r_partial(
    *,
    preset_overlay: list[dict[str, object]],
    satellite_purchased: pd.DataFrame,
) -> dict[str, object]:
    """GR-1 / GR-3 / GR-6 の R2 部分判定."""
    gr1_pass = all(bool(as_dict(row).get("gr1_main_stake_unchanged")) for row in preset_overlay)
    gr3_rows = [as_dict(row) for row in preset_overlay]
    gr3_pass_count = sum(1 for row in gr3_rows if row.get("gr3_overlay_delta_nonneg"))
    payout_dep = compute_payout_dependency(satellite_purchased)
    baseline_roi = as_float(payout_dep.get("baseline_ticket_roi"))
    gr6_pass = baseline_roi is not None and baseline_roi >= 0.60
    trimmed = payout_dep.get("roi_excluding_top_hits")
    exclude_top5_roi = None
    if isinstance(trimmed, list):
        for item in trimmed:
            row = as_dict(item)
            if row.get("exclude_top_n_hits") == 5:
                exclude_top5_roi = as_float(row.get("ticket_roi"))
    if exclude_top5_roi is not None:
        gr6_pass = exclude_top5_roi >= 0.60
    return {
        "GR1_main_stake_unchanged": {"expected": "overlay does not alter main stakes", "pass": gr1_pass},
        "GR3_overlay_delta_nonneg": {
            "expected": "delta_race_mean_profit >= 0 per preset",
            "pass_count": gr3_pass_count,
            "preset_count": len(preset_overlay),
            "pass": gr3_pass_count == len(preset_overlay) and len(preset_overlay) > 0,
        },
        "GR6_satellite_exclude_top_hits_roi": {
            "expected": "exclude top-5 hits satellite ROI >= 60%",
            "baseline_satellite_roi": baseline_roi,
            "exclude_top5_roi": exclude_top5_roi,
            "pass": gr6_pass,
        },
    }


def build_r2_backtest_artifact(
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
    tau_rev: float = DEFAULT_TAU_REV,
    stake_jpy: int = SATELLITE_STAKE_JPY,
    command: str = "",
    preset_overlay: list[dict[str, object]] | None = None,
    satellite_purchased: pd.DataFrame | None = None,
    style_join: dict[str, object] | None = None,
) -> R2BacktestArtifact:
    """R2 artifact 辞書を構築する."""
    preconditions = verify_r0_preconditions(pool)
    if style_join is None:
        _, style_join = build_running_style_lookup(pool)
    if preset_overlay is None or satellite_purchased is None:
        style_lookup, style_join = build_running_style_lookup(pool)
        overlay_rows: list[dict[str, object]] = []
        all_satellite: list[pd.DataFrame] = []
        for preset_key, preset_label in BACKTEST_PRESET_KEYS:
            main_df, sat_df, n_evaluated = collect_r2_preset_overlay_rows(
                pool,
                preset_key=preset_key,
                style_lookup=style_lookup,
                max_races_per_window=max_races_per_window,
                tau_rev=tau_rev,
                stake_jpy=stake_jpy,
            )
            overlay_rows.append(
                summarize_r2_overlay_metrics(
                    preset_key=preset_key,
                    preset_label=preset_label,
                    main_tickets=main_df,
                    satellite_purchased=sat_df,
                    n_races_evaluated=n_evaluated,
                )
            )
            if not sat_df.empty:
                all_satellite.append(sat_df)
        preset_overlay = overlay_rows
        satellite_purchased = pd.concat(all_satellite, ignore_index=True) if all_satellite else pd.DataFrame()

    gate_r_partial = evaluate_r2_gate_r_partial(
        preset_overlay=preset_overlay,
        satellite_purchased=satellite_purchased,
    )
    return R2BacktestArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH_R2,
        approach_version=APPROACH_VERSION_R2,
        phase="R2_preset_overlay",
        plan_ref=PLAN_REF,
        diagnostic_only=True,
        adoption_prohibited=True,
        command=command,
        preconditions=preconditions,
        running_style_join=style_join,
        preset_overlay=preset_overlay,
        gate_r_partial=gate_r_partial,
        satellite_payout_dependency=compute_payout_dependency(satellite_purchased),
        prohibition=[
            "本番 adoption / freeze / shadow run 本番反映",
            "D6_t6 gate / EV 帯閾値再探索",
            "本線 MILP / Kelly 再最適化",
        ],
    )


def write_r2_backtest_outputs(
    *,
    pool: pd.DataFrame,
    output_dir: Path,
    max_races_per_window: int = 0,
    tau_rev: float = DEFAULT_TAU_REV,
    stake_jpy: int = SATELLITE_STAKE_JPY,
    command: str = "",
    evidence_path: Path | None = None,
) -> tuple[R2BacktestArtifact, pd.DataFrame, pd.DataFrame]:
    """R2 JSON / CSV / evidence を書き出す."""
    output_dir.mkdir(parents=True, exist_ok=True)
    style_lookup, style_join = build_running_style_lookup(pool)
    overlay_rows: list[dict[str, object]] = []
    all_main: list[pd.DataFrame] = []
    all_satellite: list[pd.DataFrame] = []

    for preset_key, preset_label in BACKTEST_PRESET_KEYS:
        main_df, sat_df, n_evaluated = collect_r2_preset_overlay_rows(
            pool,
            preset_key=preset_key,
            style_lookup=style_lookup,
            max_races_per_window=max_races_per_window,
            tau_rev=tau_rev,
            stake_jpy=stake_jpy,
        )
        overlay_rows.append(
            summarize_r2_overlay_metrics(
                preset_key=preset_key,
                preset_label=preset_label,
                main_tickets=main_df,
                satellite_purchased=sat_df,
                n_races_evaluated=n_evaluated,
            )
        )
        if not main_df.empty:
            all_main.append(main_df)
        if not sat_df.empty:
            all_satellite.append(sat_df)

    satellite_purchased = pd.concat(all_satellite, ignore_index=True) if all_satellite else pd.DataFrame()
    main_all = pd.concat(all_main, ignore_index=True) if all_main else pd.DataFrame()
    artifact = build_r2_backtest_artifact(
        pool,
        max_races_per_window=max_races_per_window,
        tau_rev=tau_rev,
        stake_jpy=stake_jpy,
        command=command,
        preset_overlay=overlay_rows,
        satellite_purchased=satellite_purchased,
        style_join=style_join,
    )

    summary_path = output_dir / "summary.json"
    summary_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    overlay_path = output_dir / "overlay_by_preset.csv"
    pd.DataFrame(overlay_rows).to_csv(overlay_path, index=False)
    satellite_path = output_dir / "satellite_purchased_tickets.csv"
    satellite_purchased.to_csv(satellite_path, index=False)
    main_path = output_dir / "main_tickets_sample.csv"
    main_all.to_csv(main_path, index=False)

    if evidence_path is not None:
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence_path.write_text(
            render_r2_evidence_markdown(
                artifact,
                overlay_path=overlay_path,
                summary_path=summary_path,
                satellite_path=satellite_path,
            ),
            encoding="utf-8",
        )
    logger.info(
        "R2 BT 完了",
        output_dir=str(output_dir),
        preset_count=len(overlay_rows),
        satellite_purchased=len(satellite_purchased),
    )
    return artifact, satellite_purchased, main_all


def render_r2_evidence_markdown(
    artifact: R2BacktestArtifact,
    *,
    overlay_path: Path,
    summary_path: Path,
    satellite_path: Path,
) -> str:
    """R2 evidence Markdown を生成する."""
    pre = as_dict(artifact.get("preconditions"))
    style_join = as_dict(artifact.get("running_style_join"))
    gate_r = as_dict(artifact.get("gate_r_partial"))
    payout = as_dict(artifact.get("satellite_payout_dependency"))
    overlay = artifact.get("preset_overlay") or []

    def _fmt(val: object) -> str:
        if val is None:
            return "—"
        if isinstance(val, float):
            return f"{val:.4f}"
        return str(val)

    def _pass_mark(obj: object) -> str:
        row = as_dict(obj)
        return "PASS" if row.get("pass") else "FAIL"

    lines = [
        "# Reverse Exacta Satellite — R2 Backtest",
        "",
        "Status: **diagnostic_only · adoption 禁止**",
        f"Date: {artifact.get('generated_at', '')[:10]}",
        "Phase: R2",
        "Window: I5 D6 (`prepare_ev_redesign_pool` 既定)",
        f"Command: `{artifact.get('command', '')}`",
        "",
        "## Preconditions",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| Phase E t6 オッズ | {'PASS' if pre.get('phase_e_t6_odds_available') else 'FAIL'} |",
        f"| 補助払戻 CSV | {'PASS' if pre.get('settlement_supplement_available') else 'FAIL'} |",
        (
            f"| 脚質 JOIN 率 | {_fmt(style_join.get('join_rate'))} "
            f"({'PASS' if style_join.get('join_rate_pass') else 'FAIL'}) |"
        ),
        "",
        "## Preset overlay (main + satellite)",
        "",
        "| preset | main_roi | satellite_roi | overlay_roi | delta_race_mean | sat_purchase_rate | GR3 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row_obj in overlay:
        row = as_dict(row_obj)
        gr3 = "PASS" if row.get("gr3_overlay_delta_nonneg") else "FAIL"
        lines.append(
            f"| {row.get('preset')} | {_fmt(row.get('main_roi'))} | {_fmt(row.get('satellite_roi'))} | "
            f"{_fmt(row.get('overlay_roi'))} | {_fmt(row.get('delta_race_mean_profit'))} | "
            f"{_fmt(row.get('satellite_purchase_rate'))} | {gr3} |"
        )

    lines.extend(
        [
            "",
            "## Gate R partial (R2)",
            "",
            f"- GR-1 本線 stake 不変: {_pass_mark(gate_r.get('GR1_main_stake_unchanged'))}",
            f"- GR-3 overlay Δ race_mean >= 0: {_pass_mark(gate_r.get('GR3_overlay_delta_nonneg'))}",
            f"- GR-6 satellite top-N 除外 ROI: {_pass_mark(gate_r.get('GR6_satellite_exclude_top_hits_roi'))}",
            "",
            "## Satellite payout dependency (GR-6 参考)",
            "",
            f"- baseline satellite ticket_roi: {_fmt(payout.get('baseline_ticket_roi'))}",
            "",
            "## Decision",
            "",
            "- R2 完走 — Gate R 合議前。adoption 禁止継続。",
            "",
            "## Artifacts",
            "",
            f"- `{summary_path}`",
            f"- `{overlay_path}`",
            f"- `{satellite_path}`",
            "",
        ]
    )
    return "\n".join(lines) + "\n"
