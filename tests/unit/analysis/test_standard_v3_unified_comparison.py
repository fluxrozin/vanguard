"""standard_v3_unified 比較のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.standard_v3_unified_comparison import (
    UNIFIED_PRESET_SLOTS,
    _multi_preset_comparison,
    comparison_by_bet_type_multi,
)


def test_unified_preset_slots_count() -> None:
    assert len(UNIFIED_PRESET_SLOTS) == 4
    keys = {s.key for s in UNIFIED_PRESET_SLOTS}
    assert keys == {"standard", "candidate_standard_v3", "v31_d3", "v31_d6"}


def test_multi_preset_comparison() -> None:
    presets = [
        {"key": "standard", "roi": 0.9, "total_profit": -100, "max_drawdown": -1.0, "purchase_rate": 0.2},
        {"key": "candidate_standard_v3", "roi": 1.0, "total_profit": 50, "max_drawdown": -0.5, "purchase_rate": 0.06},
        {"key": "v31_d3", "roi": 1.4, "total_profit": 100, "max_drawdown": -0.3, "purchase_rate": 0.02},
        {"key": "v31_d6", "roi": 1.1, "total_profit": 80, "max_drawdown": -0.4, "purchase_rate": 0.1},
    ]
    comp = _multi_preset_comparison(presets)
    assert comp["winner_by_roi"] == "v31_d3"
    deltas = comp["deltas_vs_baseline"]
    assert isinstance(deltas, dict)
    assert "candidate_standard_v3" in deltas


def test_comparison_by_bet_type_multi() -> None:
    presets = [
        {
            "key": "standard",
            "by_bet_type": [{"bet_type": "win", "roi": 0.9, "n_bets": 10}],
        },
        {
            "key": "v31_d3",
            "by_bet_type": [{"bet_type": "win", "roi": 1.2, "n_bets": 5}],
        },
    ]
    rows = comparison_by_bet_type_multi(presets)
    assert len(rows) == 1
    assert rows[0]["bet_type"] == "win"
