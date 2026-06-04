"""資金制約付き BT: 残高不足停止 · 追加入金なし."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypedDict, cast

import pandas as pd

from vanguard.analysis.guide_backtest_metrics import INITIAL_CAPITAL_JPY
from vanguard.analysis.metrics_utils import compute_drawdown, compute_sharpe_ratio

_FALLBACK_RACE_DAY = cast(pd.Timestamp, pd.Timestamp("1970-01-01"))

InsufficientBalanceAction = Literal["skip_race"]


@dataclass(frozen=True)
class CapitalConstraintRules:
    """Phase Q5 資金制約ルール (evidence 正本)."""

    initial_bankroll_jpy: int = 100_000
    min_stake_jpy: int = 100
    min_bankroll_jpy: int = 100
    allow_top_up: bool = False
    insufficient_balance_action: InsufficientBalanceAction = "skip_race"
    daily_stop_loss_rate: float | None = None
    daily_consecutive_loss_races: int | None = None


class CapitalConstraintResult(TypedDict):
    available: bool
    rules: dict[str, object]
    initial_bankroll_jpy: int
    final_bankroll_jpy: int
    min_equity_jpy: int
    max_drawdown_ratio: float
    sharpe_ratio: float
    total_profit_jpy: int
    n_bets_executed: int
    n_bets_skipped: int
    n_races_executed: int
    n_races_skipped_insufficient: int
    n_races_skipped_daily_stop: int
    bankrupt: bool
    bankrupt_at_race_id: str | None
    equity_curve_daily: list[dict[str, object]]


def _normalize_race_date(value: object) -> pd.Timestamp:
    if isinstance(value, pd.Timestamp):
        return value.normalize()
    if isinstance(value, (str, int, float)):
        ts = pd.to_datetime(value, errors="coerce")
        if not isinstance(ts, pd.Timestamp):
            return _FALLBACK_RACE_DAY
        return ts.normalize()
    return _FALLBACK_RACE_DAY


def _day_iso(day_idx: object) -> str:
    if isinstance(day_idx, pd.Timestamp):
        return day_idx.date().isoformat()
    return str(day_idx)[:10]


def simulate_capital_constrained_tickets(
    tickets: pd.DataFrame,
    *,
    rules: CapitalConstraintRules | None = None,
) -> CapitalConstraintResult:
    """購入チケットを時系列で再実行し、資金制約下の損益を計算する."""
    cfg = rules or CapitalConstraintRules()
    empty: CapitalConstraintResult = {
        "available": False,
        "rules": _rules_to_dict(cfg),
        "initial_bankroll_jpy": cfg.initial_bankroll_jpy,
        "final_bankroll_jpy": cfg.initial_bankroll_jpy,
        "min_equity_jpy": cfg.initial_bankroll_jpy,
        "max_drawdown_ratio": 0.0,
        "sharpe_ratio": 0.0,
        "total_profit_jpy": 0,
        "n_bets_executed": 0,
        "n_bets_skipped": 0,
        "n_races_executed": 0,
        "n_races_skipped_insufficient": 0,
        "n_races_skipped_daily_stop": 0,
        "bankrupt": False,
        "bankrupt_at_race_id": None,
        "equity_curve_daily": [],
    }
    if tickets.empty or "race_id" not in tickets.columns:
        return empty

    stake_col = "bet_amount" if "bet_amount" in tickets.columns else None
    profit_col = "profit" if "profit" in tickets.columns else None
    if stake_col is None or profit_col is None:
        return empty

    frame = tickets.copy()
    if "race_date" not in frame.columns:
        frame["race_date"] = "1970-01-01"
    frame["race_day_norm"] = frame["race_date"].map(_normalize_race_date)
    frame["_stake"] = pd.to_numeric(frame[stake_col], errors="coerce").fillna(0.0).astype(int)
    frame["_profit"] = pd.to_numeric(frame[profit_col], errors="coerce").fillna(0.0).astype(int)

    race_groups = (
        frame.groupby(["race_day_norm", "race_id"], sort=True, observed=True)
        .agg(stake=("_stake", "sum"), profit=("_profit", "sum"))
        .reset_index()
        .sort_values(["race_day_norm", "race_id"])
    )

    bankroll = float(cfg.initial_bankroll_jpy)
    min_equity = bankroll
    daily_profits: dict[pd.Timestamp, float] = {}
    n_bets_executed = 0
    n_bets_skipped = 0
    n_races_executed = 0
    n_races_skipped_insufficient = 0
    n_races_skipped_daily_stop = 0
    bankrupt = False
    bankrupt_at: str | None = None

    current_day: pd.Timestamp | None = None
    day_stake = 0.0
    day_profit = 0.0
    day_loss_streak = 0
    halted_today = False

    race_bet_counts = frame.groupby("race_id", observed=True).size().to_dict()

    for row in race_groups.itertuples(index=False):
        if bankrupt:
            race_id = str(row.race_id)
            n_bets_skipped += int(race_bet_counts.get(row.race_id, 0))
            continue

        race_day = row.race_day_norm
        race_id = str(row.race_id)
        stake = int(row.stake)
        profit = int(row.profit)
        n_bets_in_race = int(race_bet_counts.get(row.race_id, 0))

        if current_day is None or race_day != current_day:
            current_day = race_day
            day_stake = 0.0
            day_profit = 0.0
            day_loss_streak = 0
            halted_today = False

        if halted_today:
            n_races_skipped_daily_stop += 1
            n_bets_skipped += n_bets_in_race
            continue

        if bankroll < float(cfg.min_bankroll_jpy) or bankroll < float(cfg.min_stake_jpy):
            bankrupt = True
            bankrupt_at = race_id
            n_bets_skipped += n_bets_in_race
            continue

        if stake <= 0:
            continue

        if stake > bankroll:
            n_races_skipped_insufficient += 1
            n_bets_skipped += n_bets_in_race
            continue

        bankroll += float(profit)
        min_equity = min(min_equity, bankroll)
        n_races_executed += 1
        n_bets_executed += n_bets_in_race
        daily_profits[race_day] = daily_profits.get(race_day, 0.0) + float(profit)

        day_stake += float(stake)
        day_profit += float(profit)
        if profit < 0:
            day_loss_streak += 1
        else:
            day_loss_streak = 0

        if bankroll < float(cfg.min_bankroll_jpy):
            bankrupt = True
            bankrupt_at = race_id

        if (
            not halted_today
            and cfg.daily_stop_loss_rate is not None
            and day_stake > 0.0
            and (day_profit / day_stake) <= float(cfg.daily_stop_loss_rate)
        ):
            halted_today = True
        if (
            not halted_today
            and cfg.daily_consecutive_loss_races is not None
            and day_loss_streak >= int(cfg.daily_consecutive_loss_races)
        ):
            halted_today = True

    daily_series = pd.Series(daily_profits).sort_index() if daily_profits else pd.Series(dtype=float)
    max_dd = compute_drawdown(daily_series, initial_capital=float(cfg.initial_bankroll_jpy))
    sharpe = compute_sharpe_ratio(daily_series, initial_capital=float(cfg.initial_bankroll_jpy))
    equity_points: list[dict[str, object]] = []
    running = float(cfg.initial_bankroll_jpy)
    for day_idx, profit in daily_series.items():
        running += float(profit)
        equity_points.append(
            {
                "date": _day_iso(day_idx),
                "equity_jpy": round(running),
                "daily_profit_jpy": int(profit),
            }
        )

    return {
        "available": True,
        "rules": _rules_to_dict(cfg),
        "initial_bankroll_jpy": cfg.initial_bankroll_jpy,
        "final_bankroll_jpy": round(bankroll),
        "min_equity_jpy": round(min_equity),
        "max_drawdown_ratio": max_dd,
        "sharpe_ratio": sharpe,
        "total_profit_jpy": round(bankroll - float(cfg.initial_bankroll_jpy)),
        "n_bets_executed": n_bets_executed,
        "n_bets_skipped": n_bets_skipped,
        "n_races_executed": n_races_executed,
        "n_races_skipped_insufficient": n_races_skipped_insufficient,
        "n_races_skipped_daily_stop": n_races_skipped_daily_stop,
        "bankrupt": bankrupt,
        "bankrupt_at_race_id": bankrupt_at,
        "equity_curve_daily": equity_points,
    }


def compute_fixed_reference_drawdown(
    tickets: pd.DataFrame,
    *,
    initial_capital: float = INITIAL_CAPITAL_JPY,
) -> float:
    """現行 BT: 10 万円起点 · 残高不足停止なしの Max DD 比率."""
    if tickets.empty or "race_date" not in tickets.columns or "profit" not in tickets.columns:
        return 0.0
    daily = tickets.groupby("race_date", observed=True)["profit"].sum().sort_index()
    daily = pd.to_numeric(daily, errors="coerce").fillna(0.0)
    return compute_drawdown(daily, initial_capital=initial_capital)


def _rules_to_dict(rules: CapitalConstraintRules) -> dict[str, object]:
    return {
        "initial_bankroll_jpy": rules.initial_bankroll_jpy,
        "min_stake_jpy": rules.min_stake_jpy,
        "min_bankroll_jpy": rules.min_bankroll_jpy,
        "allow_top_up": rules.allow_top_up,
        "insufficient_balance_action": rules.insufficient_balance_action,
        "daily_stop_loss_rate": rules.daily_stop_loss_rate,
        "daily_consecutive_loss_races": rules.daily_consecutive_loss_races,
    }
