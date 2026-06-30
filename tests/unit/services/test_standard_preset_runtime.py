"""standard_preset_runtime のユニットテスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services.standard_preset_runtime import resolve_steady_style_standard_params


def test_resolve_steady_style_standard_params_applies_psych_v1_and_participation() -> None:
    """堅実正本が psych v1 と PG-8 参戦レバーを適用すること."""
    base = PortfolioParams(
        max_bet_per_race=4000,
        single_race_min_expected_return_index=1.03,
        ev_threshold_win=0.01,
    )
    resolved = resolve_steady_style_standard_params(base, standard_psych_profile="v1")
    assert resolved.single_race_max_bet_per_race == 4000
    assert resolved.single_race_objective_or_hit_weight == pytest.approx(0.20)
    assert resolved.single_race_selector_mode == "greedy"
    assert resolved.ev_threshold_win < 0.01
