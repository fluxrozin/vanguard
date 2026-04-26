"""T2-8: L2a `portfolio_bets` 券種 x 窓別 KPI 集計 (p42 証跡 §5.1.2 再現用).

`roi_on_stake` の定義は p42 証跡 T2-8b と同じ: `1 + sum(profit) / sum(bet_amount)` 。

厳密な券別 `roi_slippage_3pct_*` は `portfolio_simulator._settle_tickets` が付与する
`profit_slip_3pct` から `1 + sum(profit_slip_3pct) / sum(bet_amount)` を計算する
(的中時 `payout_slip_3pct = odds_adj * (1 - L2_SETTLEMENT_EXTRA_SLIPPAGE_STRESS_RATE) * bet_amount`) 。
列が無い CSV は後方互換で `nan` とする。
"""

from __future__ import annotations

from typing import Final

import pandas as pd

from vanguard.analysis.portfolio_simulator import ALL_BET_TYPES, BetType

# p42 証跡 §5.1.2 表の掲示順 (8 券種。欠損行は 0 行で出す)
P42_S512_BET_TYPE_ORDER: Final[tuple[BetType, ...]] = (
    "exacta",
    "show",
    "trio",
    "wide",
    "frame_quinella",
    "win",
    "quinella",
    "trifecta",
)


def _assert_order_matches_all_bet_types() -> None:
    a = {*P42_S512_BET_TYPE_ORDER}
    b = {*ALL_BET_TYPES}
    if a != b:
        msg = "P42 表掲示順の集合と ALL_BET_TYPES が一致しない"
        raise AssertionError(msg)


def roi_on_stake_from_bets(s: pd.DataFrame) -> float:
    """候補行のみ与え、手数料後`roi_on_stake` 相当を返す。空または賭け額0なら`nan`。"""
    if s.empty or "bet_amount" not in s.columns or "profit" not in s.columns:
        return float("nan")
    b = float(s["bet_amount"].sum())
    if b <= 0.0:
        return float("nan")
    p = float(s["profit"].sum())
    return 1.0 + p / b


def roi_slippage_3pct_on_stake_from_bets(s: pd.DataFrame) -> float:
    """L2 ストレス: 約定 `odds_adj` からさらに悪化した払戻を想定した `roi_on_stake` 相当。

    `profit_slip_3pct` が無い、空、賭け額0なら `nan` 。
    """
    if s.empty or "bet_amount" not in s.columns or "profit_slip_3pct" not in s.columns:
        return float("nan")
    b = float(s["bet_amount"].sum())
    if b <= 0.0:
        return float("nan")
    p = float(pd.to_numeric(s["profit_slip_3pct"], errors="coerce").fillna(0.0).sum())
    return 1.0 + p / b


def weighted_mean_adj_over_raw(s: pd.DataFrame) -> float:
    """賭け額加重平均 `odds_adj / odds_raw`。`odds_raw` が正でない行は除く。空なら`nan`。

    券別厳密な `roi_slippage_3pct` の代替ではない (約定オッズと払戻の再計算が要る) 。
    モデル内スリッページ率がオッズ列にどれだけ反映されているかの**代理**とする。
    """
    if s.empty or not {"bet_amount", "odds_adj", "odds_raw"}.issubset(s.columns):
        return float("nan")
    amt = pd.to_numeric(s["bet_amount"], errors="coerce").fillna(0.0)
    raw = pd.to_numeric(s["odds_raw"], errors="coerce")
    adj = pd.to_numeric(s["odds_adj"], errors="coerce")
    ok = (raw > 0.0) & amt.gt(0.0) & adj.notna() & raw.notna()
    if not bool(ok.any()):
        return float("nan")
    r = raw.loc[ok]
    a = adj.loc[ok]
    w = amt.loc[ok].astype(float)
    ratio = (a / r).astype(float)
    tw = float(w.sum())
    if tw <= 0.0:
        return float("nan")
    return float((ratio * w).sum() / tw)


def aggregate_bet_type_by_window_p42_s512(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """8 券種すべて 1 行の `DataFrame` を返す。列: bet_type, n_*, roi_*, roi_slippage_3pct_* 。"""
    _assert_order_matches_all_bet_types()
    required = {"bet_type", "window", "bet_amount", "profit"}
    if df.empty:
        if len(df.columns) == 0 or required.issubset(df.columns):
            return _empty_aggregate()
        miss = required - set(df.columns)
        msg = f"必須列が足りぬ: {miss}"
        raise ValueError(msg)
    if not required.issubset(df.columns):
        miss = required - set(df.columns)
        msg = f"必須列が足りぬ: {miss}"
        raise ValueError(msg)

    has_slip = "profit_slip_3pct" in df.columns
    out_rows: list[dict[str, int | str | float]] = []
    for bt in P42_S512_BET_TYPE_ORDER:
        s_bt = df[df["bet_type"] == bt]
        row: dict[str, int | str | float] = {"bet_type": bt}
        for w in ("p44_early", "p44_late"):
            sw = s_bt[s_bt["window"] == w]
            n = len(sw)
            row[f"n_{w}"] = n
            row[f"roi_{w}"] = roi_on_stake_from_bets(sw) if n else float("nan")
            if has_slip and n:
                row[f"roi_slippage_3pct_{w}"] = roi_slippage_3pct_on_stake_from_bets(sw)
            else:
                row[f"roi_slippage_3pct_{w}"] = float("nan")
        out_rows.append(row)
    return pd.DataFrame(out_rows)


def aggregate_slippage_proxy_by_window_p42_s512(df: pd.DataFrame) -> pd.DataFrame:
    """8 券種 x 窓別に `weighted_mean_adj_over_raw` を返す (列名は p44_early / p44_late)。"""
    _assert_order_matches_all_bet_types()
    required = {"bet_type", "window", "bet_amount", "odds_adj", "odds_raw"}
    if df.empty:
        if len(df.columns) == 0 or required.issubset(df.columns):
            return _empty_slippage_proxy_aggregate()
        miss = required - set(df.columns)
        msg = f"必須列が足りぬ: {miss}"
        raise ValueError(msg)
    if not required.issubset(df.columns):
        miss = required - set(df.columns)
        msg = f"必須列が足りぬ: {miss}"
        raise ValueError(msg)

    out_rows: list[dict[str, int | str | float]] = []
    for bt in P42_S512_BET_TYPE_ORDER:
        s_bt = df[df["bet_type"] == bt]
        row: dict[str, int | str | float] = {"bet_type": bt}
        for w in ("p44_early", "p44_late"):
            sw = s_bt[s_bt["window"] == w]
            n = len(sw)
            row[f"n_{w}"] = n
            row[f"wm_adj_div_raw_{w}"] = weighted_mean_adj_over_raw(sw) if n else float("nan")
        out_rows.append(row)
    return pd.DataFrame(out_rows)


def _empty_slippage_proxy_aggregate() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "bet_type": bt,
                "n_p44_early": 0,
                "n_p44_late": 0,
                "wm_adj_div_raw_p44_early": float("nan"),
                "wm_adj_div_raw_p44_late": float("nan"),
            }
            for bt in P42_S512_BET_TYPE_ORDER
        ],
    )


def _empty_aggregate() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "bet_type": bt,
                "n_p44_early": 0,
                "n_p44_late": 0,
                "roi_p44_early": float("nan"),
                "roi_p44_late": float("nan"),
                "roi_slippage_3pct_p44_early": float("nan"),
                "roi_slippage_3pct_p44_late": float("nan"),
            }
            for bt in P42_S512_BET_TYPE_ORDER
        ],
    )
