"""`t2_8_l2a_bet_kpi` のユニットテスト."""

from __future__ import annotations

import math

import pandas as pd

from vanguard.analysis.portfolio_simulator import ALL_BET_TYPES
from vanguard.analysis.t2_8_l2a_bet_kpi import (
    P42_S512_BET_TYPE_ORDER,
    aggregate_bet_type_by_window_p42_s512,
    aggregate_slippage_proxy_by_window_p42_s512,
    roi_on_stake_from_bets,
    roi_slippage_3pct_on_stake_from_bets,
    weighted_mean_adj_over_raw,
)


def test_p42_order_covers_all_bet_types() -> None:
    assert {*P42_S512_BET_TYPE_ORDER} == {*ALL_BET_TYPES}
    assert len(P42_S512_BET_TYPE_ORDER) == 8
    assert len({*P42_S512_BET_TYPE_ORDER}) == 8


def test_roi_on_stake_empty() -> None:
    df = pd.DataFrame()
    out = roi_on_stake_from_bets(df)
    assert math.isnan(out)


def test_roi_on_stake_one_bet() -> None:
    df = pd.DataFrame(
        {
            "bet_amount": [100.0],
            "profit": [10.0],
        },
    )
    assert abs(roi_on_stake_from_bets(df) - 1.1) < 1e-9


def test_aggregate_synthetic() -> None:
    df = pd.DataFrame(
        {
            "bet_type": [
                "exacta",
                "exacta",
                "win",
            ],
            "window": [
                "p44_early",
                "p44_late",
                "p44_early",
            ],
            "bet_amount": [100, 200, 300],
            "profit": [0.0, 0.0, 0.0],
        },
    )
    a = aggregate_bet_type_by_window_p42_s512(df)
    assert list(a["bet_type"]) == list(P42_S512_BET_TYPE_ORDER)
    e = a.loc[a["bet_type"] == "exacta", "n_p44_early"].iloc[0]
    w = a.loc[a["bet_type"] == "win", "n_p44_early"].iloc[0]
    assert int(e) == 1
    assert int(w) == 1
    t = a.loc[a["bet_type"] == "trifecta", "n_p44_early"].iloc[0]
    assert int(t) == 0
    assert math.isnan(float(a.loc[a["bet_type"] == "exacta", "roi_slippage_3pct_p44_early"].iloc[0]))


def test_aggregate_with_slip_columns() -> None:
    df = pd.DataFrame(
        {
            "bet_type": ["win", "win"],
            "window": ["p44_early", "p44_early"],
            "bet_amount": [100.0, 100.0],
            "profit": [50.0, 50.0],
            "profit_slip_3pct": [20.0, 20.0],
        },
    )
    a = aggregate_bet_type_by_window_p42_s512(df)
    v = float(a.loc[a["bet_type"] == "win", "roi_slippage_3pct_p44_early"].iloc[0])
    assert abs(v - roi_slippage_3pct_on_stake_from_bets(df)) < 1e-9
    assert abs(v - 1.2) < 1e-9


def test_empty_input_all_rows() -> None:
    a = aggregate_bet_type_by_window_p42_s512(pd.DataFrame())
    assert len(a) == 8
    assert a.loc[a["bet_type"] == "exacta", "n_p44_early"].iloc[0] == 0


def test_weighted_mean_adj_over_raw() -> None:
    df = pd.DataFrame(
        {
            "bet_amount": [100.0, 100.0],
            "odds_raw": [10.0, 20.0],
            "odds_adj": [9.0, 18.0],
        },
    )
    # (9/10 * 100 + 18/20 * 100) / 200 = 0.45 + 0.45 = 0.9
    assert abs(weighted_mean_adj_over_raw(df) - 0.9) < 1e-9


def test_aggregate_slippage_proxy_synthetic() -> None:
    df = pd.DataFrame(
        {
            "bet_type": ["win", "win"],
            "window": ["p44_early", "p44_early"],
            "bet_amount": [50.0, 50.0],
            "odds_raw": [4.0, 4.0],
            "odds_adj": [3.8, 3.8],
            "profit": [0.0, 0.0],
        },
    )
    a = aggregate_slippage_proxy_by_window_p42_s512(df)
    assert len(a) == 8
    v = float(a.loc[a["bet_type"] == "win", "wm_adj_div_raw_p44_early"].iloc[0])
    assert abs(v - 0.95) < 1e-9
