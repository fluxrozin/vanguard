"""MILP per-ticket type_cap 制約のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.bet_type_budget_caps import normalize_portfolio_weights
from vanguard.analysis.milp_selector import select_tickets_milp
from vanguard.analysis.portfolio_simulator import PortfolioParams


def test_milp_per_ticket_respects_type_cap_not_race_max() -> None:
    """券種 weight が小さいとき単票上限が max_bet_per_race 未満になること."""
    candidates = pd.DataFrame(
        {
            "race_id": ["R1"],
            "race_date": ["2024-01-01"],
            "horse_number": [1],
            "bet_type": ["trifecta"],
            "ev_adj": [2.0],
            "p_hit": [0.05],
            "odds_adj": [100.0],
            "bet_amount": [100],
            "odds_raw": [100.0],
            "ev_threshold": [0.0],
        }
    )
    params = PortfolioParams(
        max_bet_per_race=5000,
        w_win=0.47,
        w_show=0.30,
        w_wide=0.20,
        w_trifecta=0.03,
        max_tickets_per_race_per_type=1,
    )
    weights = normalize_portfolio_weights(params)
    type_cap = int(5000 * weights["trifecta"])
    assert type_cap == 150
    assert type_cap < params.max_bet_per_race

    result = select_tickets_milp(candidates, params)
    assert not result.empty
    assert int(result["bet_amount"].iloc[0]) <= type_cap
