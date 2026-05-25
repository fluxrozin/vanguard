"""doctrine_shadow_diff の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.doctrine_shadow_diff import ShadowMetrics, build_staking_mode_shadow_diff


def test_build_staking_mode_shadow_diff() -> None:
    prod: ShadowMetrics = {"roi_proxy_corrected": 1.0, "max_drawdown": -0.05, "n_bets": 100}
    shadow: ShadowMetrics = {"roi_proxy_corrected": 1.04, "max_drawdown": -0.04, "n_bets": 95}
    diff = build_staking_mode_shadow_diff(prod=prod, kelly_full=shadow)
    assert diff["roi_proxy_diff_pct"] == pytest.approx(4.0)
    assert diff["max_drawdown_diff"] == pytest.approx(0.01)
    assert diff["n_bets_diff_pct"] == pytest.approx(-5.0)
