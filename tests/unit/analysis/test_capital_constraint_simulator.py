"""資金制約シミュレータの単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.capital_constraint_simulator import (
    CapitalConstraintRules,
    compute_fixed_reference_drawdown,
    simulate_capital_constrained_tickets,
)


def _tickets(rows: list[dict[str, object]]) -> pd.DataFrame:
    return pd.DataFrame(rows)


def test_simulate_skips_race_when_insufficient_balance() -> None:
    tickets = _tickets(
        [
            {"race_id": "r1", "race_date": "2024-01-01", "bet_amount": 10_000, "profit": -96_000},
            {"race_id": "r2", "race_date": "2024-01-02", "bet_amount": 10_000, "profit": 5_000},
        ]
    )
    result = simulate_capital_constrained_tickets(
        tickets,
        rules=CapitalConstraintRules(initial_bankroll_jpy=100_000),
    )
    assert result["available"] is True
    assert result["n_races_executed"] == 1
    assert result["n_races_skipped_insufficient"] == 1
    assert result["final_bankroll_jpy"] == 4_000


def test_simulate_bankrupt_when_balance_below_min() -> None:
    tickets = _tickets(
        [
            {"race_id": "r1", "race_date": "2024-01-01", "bet_amount": 1_000, "profit": -99_901},
            {"race_id": "r2", "race_date": "2024-01-02", "bet_amount": 100, "profit": 100},
        ]
    )
    result = simulate_capital_constrained_tickets(
        tickets,
        rules=CapitalConstraintRules(initial_bankroll_jpy=100_000, min_bankroll_jpy=100),
    )
    assert result["bankrupt"] is True
    assert result["n_races_executed"] == 1
    assert result["n_bets_skipped"] >= 1


def test_constrained_ignores_post_bankruptcy_losses_in_drawdown() -> None:
    tickets = _tickets(
        [
            {"race_id": "r1", "race_date": "2024-01-01", "bet_amount": 10_000, "profit": -99_950},
            {"race_id": "r2", "race_date": "2024-01-02", "bet_amount": 10_000, "profit": -50_000},
        ]
    )
    fixed_dd = compute_fixed_reference_drawdown(tickets)
    constrained = simulate_capital_constrained_tickets(tickets)
    assert constrained["bankrupt"] is True
    assert constrained["n_bets_skipped"] >= 1
    assert fixed_dd < constrained["max_drawdown_ratio"]
