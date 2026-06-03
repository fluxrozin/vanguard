"""Post-O2 §6.1 合議チェックのユニットテスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.tactic_preset_v3_oof_analysis import TacticStructureAggregate
from vanguard.analysis.tactic_preset_v3_post_o2_section61 import evaluate_v3_section_61_post_o2


def test_evaluate_v3_section_61_post_o2_canonical_order() -> None:
    """Post-O2 合議式で 6/6 PASS となる構造."""
    structure = {
        "conservative": {
            "preset_key": "conservative",
            "label": "保守",
            "n_bet_races": 100,
            "n_bets": 100,
            "mean_tickets_per_race": 1.0,
            "median_single_stake_jpy": 700.0,
            "mean_bet_type_hhi": 1.0,
            "mean_distinct_horses": 2.0,
            "ticket_hit_rate": 0.16,
        },
        "diversified": {
            "preset_key": "diversified",
            "label": "分散",
            "n_bet_races": 200,
            "n_bets": 400,
            "mean_tickets_per_race": 2.0,
            "median_single_stake_jpy": 400.0,
            "mean_bet_type_hhi": 1.0,
            "mean_distinct_horses": 3.5,
            "ticket_hit_rate": 0.14,
        },
        "aggressive": {
            "preset_key": "aggressive",
            "label": "積極",
            "n_bet_races": 500,
            "n_bets": 550,
            "mean_tickets_per_race": 1.1,
            "median_single_stake_jpy": 1200.0,
            "mean_bet_type_hhi": 0.95,
            "mean_distinct_horses": 2.2,
            "ticket_hit_rate": 0.10,
        },
        "gamble": {
            "preset_key": "gamble",
            "label": "勝負",
            "n_bet_races": 300,
            "n_bets": 360,
            "mean_tickets_per_race": 1.2,
            "median_single_stake_jpy": 2000.0,
            "mean_bet_type_hhi": 0.90,
            "mean_distinct_horses": 1.5,
            "ticket_hit_rate": 0.08,
        },
    }
    checks = evaluate_v3_section_61_post_o2(cast(dict[str, TacticStructureAggregate], structure))
    assert all(check["passed"] for check in checks)
