"""`_settle_tickets` の L2 ストレス払戻列."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from vanguard.analysis.portfolio_simulator import (
    L2_SETTLEMENT_EXTRA_SLIPPAGE_STRESS_RATE,
    _settle_tickets,
)


def test_settle_slip_hit_reduces_payout() -> None:
    slip = L2_SETTLEMENT_EXTRA_SLIPPAGE_STRESS_RATE
    df = pd.DataFrame([{"is_hit": 1, "odds_adj": 10.0, "bet_amount": 100}])
    out = _settle_tickets(df)
    assert float(out["payout"].iloc[0]) == 1000.0
    assert float(out["profit"].iloc[0]) == 900.0
    assert float(out["payout_slip_3pct"].iloc[0]) == pytest.approx(1000.0 * (1.0 - slip))
    assert float(out["profit_slip_3pct"].iloc[0]) == pytest.approx(1000.0 * (1.0 - slip) - 100.0)


def test_settle_slip_miss_only_loses_stake() -> None:
    df = pd.DataFrame([{"is_hit": 0, "odds_adj": 10.0, "bet_amount": 100}])
    out = _settle_tickets(df)
    assert float(out["payout_slip_3pct"].iloc[0]) == 0.0
    assert float(out["profit_slip_3pct"].iloc[0]) == -100.0


def test_roi_slippage_on_stake_from_bets() -> None:
    from vanguard.analysis.t2_8_l2a_bet_kpi import roi_slippage_3pct_on_stake_from_bets

    df = pd.DataFrame(
        {
            "bet_amount": [100.0, 100.0],
            "profit_slip_3pct": [10.0, -50.0],
        },
    )
    # 1 + (10 - 50) / 200 = 0.8
    assert abs(roi_slippage_3pct_on_stake_from_bets(df) - 0.8) < 1e-9


def test_roi_slippage_on_stake_missing_column() -> None:
    from vanguard.analysis.t2_8_l2a_bet_kpi import roi_slippage_3pct_on_stake_from_bets

    df = pd.DataFrame({"bet_amount": [100.0], "profit": [0.0]})
    assert math.isnan(roi_slippage_3pct_on_stake_from_bets(df))
