"""doctrine_penalty の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.portfolio_optimizer import DOCTRINE_BOUNDS, _doctrine_penalty, resolve_doctrine_alpha_search
from vanguard.analysis.portfolio_simulator import PortfolioParams


def _compliant_params(
    *,
    w_quinella: float = 0.10,
    w_trio: float = 0.10,
    w_show: float = 0.05,
    w_exacta: float = 0.0,
    w_trifecta: float = 0.0,
    w_frame_quinella: float = 0.0,
) -> PortfolioParams:
    return PortfolioParams(
        w_quinella=w_quinella,
        w_trio=w_trio,
        w_show=w_show,
        w_exacta=w_exacta,
        w_trifecta=w_trifecta,
        w_frame_quinella=w_frame_quinella,
    )


class TestDoctrinePenalty:
    def test_alpha_zero_is_always_zero(self) -> None:
        params = PortfolioParams(w_quinella=0.0)
        assert _doctrine_penalty(params, alpha=0.0) == 0.0

    def test_soft_penalizes_quinella_below_min(self) -> None:
        params = _compliant_params(w_quinella=0.05)
        penalty = _doctrine_penalty(params, alpha=0.05)
        expected = 0.05 * (DOCTRINE_BOUNDS["w_quinella_min"] - 0.05) ** 2
        assert penalty == pytest.approx(expected)

    def test_soft_boundary_quinella_min_is_zero(self) -> None:
        params = _compliant_params(w_quinella=DOCTRINE_BOUNDS["w_quinella_min"])
        assert _doctrine_penalty(params, alpha=0.05) == 0.0


class TestResolveDoctrineAlphaSearch:
    def test_baseline_stage(self) -> None:
        assert resolve_doctrine_alpha_search("baseline") == [0.0]

    def test_soft_stage(self) -> None:
        assert resolve_doctrine_alpha_search("soft") == [0.0, 0.05]

    def test_unknown_stage_falls_back_to_baseline(self) -> None:
        assert resolve_doctrine_alpha_search("unknown") == [0.0]
