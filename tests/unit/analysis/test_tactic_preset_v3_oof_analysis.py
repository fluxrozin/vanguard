"""tactic_preset_v3_oof_analysis のユニットテスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    PresetRaceStructureRow,
    compute_bet_type_hhi,
)
from vanguard.analysis.tactic_preset_v3_oof_analysis import (
    TacticStructureAggregate,
    aggregate_structure_rows,
    evaluate_v3_section_61,
)
from vanguard.models.prediction import BetType, PredictionTicket


def _ticket(*, bet_type: BetType = "show", unit: int = 1000, horse: int = 1) -> PredictionTicket:
    return PredictionTicket(
        race_id="r1",
        horse_number=horse,
        horse_name=f"h{horse}",
        bet_type=bet_type,
        confidence=0.5,
        expected_return_index=1.1,
        recommended_bet_unit=unit,
        reason="test",
    )


def test_compute_bet_type_hhi_single_type_is_one() -> None:
    tickets = [_ticket(bet_type="show", unit=500), _ticket(bet_type="show", unit=500, horse=2)]
    assert compute_bet_type_hhi(tickets) == 1.0


def test_compute_bet_type_hhi_split_types() -> None:
    tickets = [_ticket(bet_type="show", unit=500), _ticket(bet_type="wide", unit=500, horse=2)]
    assert compute_bet_type_hhi(tickets) == 0.5


def test_aggregate_structure_rows_weighted_hit_rate() -> None:
    rows = [
        PresetRaceStructureRow("r1", 2, 700, 1.0, 2, 0.5),
        PresetRaceStructureRow("r2", 1, 800, 1.0, 1, 1.0),
    ]
    agg = aggregate_structure_rows(rows)
    assert agg["n_bet_races"] == 2
    assert agg["n_bets"] == 3
    assert agg["ticket_hit_rate"] == 2 / 3
    assert agg["median_single_stake_jpy"] == 750.0


def test_evaluate_v3_section_61_passes_canonical_order() -> None:
    structure = {
        "conservative": {
            "preset_key": "conservative",
            "label": "保守",
            "n_bet_races": 100,
            "n_bets": 100,
            "mean_tickets_per_race": 1.0,
            "median_single_stake_jpy": 900.0,
            "mean_bet_type_hhi": 0.6,
            "mean_distinct_horses": 2.0,
            "ticket_hit_rate": 0.12,
        },
        "diversified": {
            "preset_key": "diversified",
            "label": "分散",
            "n_bet_races": 200,
            "n_bets": 400,
            "mean_tickets_per_race": 2.0,
            "median_single_stake_jpy": 400.0,
            "mean_bet_type_hhi": 0.4,
            "mean_distinct_horses": 3.5,
            "ticket_hit_rate": 0.15,
        },
        "aggressive": {
            "preset_key": "aggressive",
            "label": "積極",
            "n_bet_races": 500,
            "n_bets": 750,
            "mean_tickets_per_race": 1.5,
            "median_single_stake_jpy": 700.0,
            "mean_bet_type_hhi": 0.8,
            "mean_distinct_horses": 2.1,
            "ticket_hit_rate": 0.08,
        },
        "gamble": {
            "preset_key": "gamble",
            "label": "勝負",
            "n_bet_races": 300,
            "n_bets": 450,
            "mean_tickets_per_race": 1.5,
            "median_single_stake_jpy": 800.0,
            "mean_bet_type_hhi": 0.9,
            "mean_distinct_horses": 1.5,
            "ticket_hit_rate": 0.06,
        },
    }
    checks = evaluate_v3_section_61(cast(dict[str, TacticStructureAggregate], structure))
    assert all(check["passed"] for check in checks)
