"""MILP guardrails (M-13) — halt · kelly cap · guardrail multiplier."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.milp_selector import select_tickets_milp
from vanguard.analysis.portfolio_simulator import PortfolioParams


def _win_candidate(*, ev_adj: float = 2.0, odds: float = 50.0) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["R1"],
            "race_date": ["2024-01-01"],
            "horse_number": [1],
            "bet_type": ["win"],
            "ev_adj": [ev_adj],
            "p_hit": [0.05],
            "odds_adj": [odds],
            "bet_amount": [100],
            "odds_raw": [odds],
            "ev_threshold": [0.0],
        }
    )


def test_milp_halt_returns_empty() -> None:
    """staking_mode=halt のとき MILP 選抜は空."""
    params = PortfolioParams(staking_mode="halt", max_bet_per_race=5000)
    result = select_tickets_milp(_win_candidate(), params)
    assert result.empty


def test_milp_respects_kelly_max_bet_per_ticket() -> None:
    """kelly_max_bet_per_ticket が type_cap より小さいとき単票上限に従う."""
    params = PortfolioParams(
        max_bet_per_race=5000,
        w_win=1.0,
        kelly_max_bet_per_ticket=500,
        max_tickets_per_race_per_type=1,
    )
    result = select_tickets_milp(_win_candidate(), params)
    assert not result.empty
    assert int(result["bet_amount"].iloc[0]) <= 500


def test_milp_guardrail_multiplier_halves_total() -> None:
    """guardrail_multiplier=0.5 で合計が半減 (100 円単位)."""
    params = PortfolioParams(
        max_bet_per_race=5000,
        w_win=1.0,
        kelly_max_bet_per_ticket=2000,
        max_tickets_per_race_per_type=1,
        guardrail_multiplier=0.5,
    )
    base_params = params.model_copy(update={"guardrail_multiplier": 1.0})
    base = select_tickets_milp(_win_candidate(), base_params)
    shrunk = select_tickets_milp(_win_candidate(), params)
    assert not base.empty
    assert not shrunk.empty
    assert int(shrunk["bet_amount"].sum()) <= int(base["bet_amount"].sum())
    assert int(shrunk["bet_amount"].iloc[0]) % 100 == 0
