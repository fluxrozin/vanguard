"""auto_halt 破産確率トリガ (M-S4)."""

from __future__ import annotations

from vanguard.analysis.auto_halt import AutoHaltHistory, auto_halt_check
from vanguard.analysis.ruin_probability import RUIN_PROBABILITY_HALT_THRESHOLD, RUIN_PROBABILITY_WARN_THRESHOLD


def test_ruin_probability_triggers_halt() -> None:
    history = AutoHaltHistory(ruin_probability_mc=RUIN_PROBABILITY_HALT_THRESHOLD + 0.01)
    result = auto_halt_check(history)
    assert result.should_halt is True
    assert "ruin_probability_mc_high" in result.triggered


def test_ruin_probability_triggers_warn() -> None:
    history = AutoHaltHistory(ruin_probability_mc=RUIN_PROBABILITY_WARN_THRESHOLD + 0.01)
    result = auto_halt_check(history)
    assert result.should_halt is False
    assert result.status == "warn"
    assert "ruin_probability_mc_elevated" in result.triggered
