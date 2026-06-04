"""tactic_preset_v2_baseline_backtest のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.tactic_preset_v2_baseline_backtest import V2_BASELINE_PRESET_RUNS


def test_v2_baseline_maps_aggressive_to_gamble_simulate_key() -> None:
    """v2 積極は gamble preset で BT し artifact key は aggressive とする."""
    keys = {row[0]: row[2] for row in V2_BASELINE_PRESET_RUNS}
    assert keys["aggressive"] == "gamble"
    assert keys["standard"] == "standard"
    assert len(V2_BASELINE_PRESET_RUNS) == 4
