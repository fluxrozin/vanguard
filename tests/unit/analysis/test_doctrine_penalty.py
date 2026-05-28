"""doctrine_penalty の単体テスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.portfolio_optimizer import (
    DOCTRINE_BOUNDS,
    _doctrine_interior_penalty,
    _doctrine_penalty,
    _objective_value,
    aggregate_doctrine_penalty_inputs,
    compute_kl_violation_from_tickets,
    resolve_doctrine_alpha_search,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, SimulationMetrics, WindowSimulationResult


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


def _metrics_df(*, roi: float = 1.0, n_bets: int = 200) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "window": "2024_2025",
                "roi_slippage_3pct": roi,
                "sharpe_ratio": 0.5,
                "turnover": 0.1,
                "max_drawdown": -0.05,
                "n_bets": n_bets,
            }
        ]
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


class TestDoctrineInteriorPenalty:
    def test_interior_penalty_zero_when_zone_at_mid(self) -> None:
        params = PortfolioParams(
            zone_share_min={"A": 0.2, "B": 0.3, "C": 0.1},
            zone_share_max={"A": 0.4, "B": 0.5, "C": 0.3},
        )
        zone_share = {"A": 0.3, "B": 0.4, "C": 0.2}
        assert _doctrine_interior_penalty(params, zone_share_actual=zone_share, kl_violation=0.0) == pytest.approx(0.0)

    def test_interior_penalty_increases_with_kl_violation(self) -> None:
        params = PortfolioParams(
            zone_share_min={"A": 0.0, "B": 0.0, "C": 0.0},
            zone_share_max={"A": 1.0, "B": 1.0, "C": 1.0},
        )
        zone_share = {"A": 0.5, "B": 0.5, "C": 0.0}
        low = _doctrine_interior_penalty(params, zone_share_actual=zone_share, kl_violation=0.0)
        high = _doctrine_interior_penalty(params, zone_share_actual=zone_share, kl_violation=0.5)
        assert high > low


class TestObjectiveInteriorPenalty:
    def test_interior_penalty_reduces_score_when_alpha_positive(self) -> None:
        params = _compliant_params()
        metrics_df = _metrics_df()
        zone_share = {"A": 0.6, "B": 0.3, "C": 0.1}
        without = _objective_value(
            metrics_df,
            params=params,
            lambda_dd=2.0,
            mu_sharpe=0.15,
            nu_turnover=0.02,
            dd_limit=-0.20,
            min_bets=150,
            doctrine_alpha=0.20,
            zone_share_actual=zone_share,
            kl_violation=0.1,
            use_interior_penalty=False,
        )
        with_penalty = _objective_value(
            metrics_df,
            params=params,
            lambda_dd=2.0,
            mu_sharpe=0.15,
            nu_turnover=0.02,
            dd_limit=-0.20,
            min_bets=150,
            doctrine_alpha=0.20,
            zone_share_actual=zone_share,
            kl_violation=0.1,
            use_interior_penalty=True,
        )
        assert with_penalty < without

    def test_interior_penalty_disabled_when_alpha_zero(self) -> None:
        params = _compliant_params()
        metrics_df = _metrics_df()
        zone_share = {"A": 0.6, "B": 0.3, "C": 0.1}
        without = _objective_value(
            metrics_df,
            params=params,
            lambda_dd=2.0,
            mu_sharpe=0.15,
            nu_turnover=0.02,
            dd_limit=-0.20,
            min_bets=150,
            doctrine_alpha=0.0,
            zone_share_actual=zone_share,
            kl_violation=0.5,
            use_interior_penalty=False,
        )
        with_penalty = _objective_value(
            metrics_df,
            params=params,
            lambda_dd=2.0,
            mu_sharpe=0.15,
            nu_turnover=0.02,
            dd_limit=-0.20,
            min_bets=150,
            doctrine_alpha=0.0,
            zone_share_actual=zone_share,
            kl_violation=0.5,
            use_interior_penalty=True,
        )
        assert without == with_penalty


class TestKlViolationFromTickets:
    def test_empty_tickets_returns_zero(self) -> None:
        params = PortfolioParams()
        assert compute_kl_violation_from_tickets(tickets=pd.DataFrame(), params=params) == 0.0


class TestAggregateDoctrinePenaltyInputs:
    def test_empty_results_returns_zero_penalty_inputs(self) -> None:
        params = PortfolioParams()
        zone_share, kl_violation = aggregate_doctrine_penalty_inputs([], params=params)
        assert zone_share == {"A": 0.0, "B": 0.0, "C": 0.0}
        assert kl_violation == 0.0

    def test_aggregates_zone_share_from_tickets(self) -> None:
        params = PortfolioParams()
        tickets = pd.DataFrame(
            {
                "zone": ["A", "B"],
                "signed_kl": [0.0, 0.0],
                "bet_amount": [100.0, 100.0],
            }
        )
        empty_metrics = SimulationMetrics(
            roi_slippage_3pct=0.0,
            max_drawdown=0.0,
            sharpe_ratio=0.0,
            n_bets=2,
            total_bet=200,
            total_return=0,
            total_profit=0,
            skip_rate=0.0,
            skipped_race_count=0,
            n_races=1,
            turnover=0.0,
        )
        results = [
            WindowSimulationResult(
                window="w",
                metrics=empty_metrics,
                race_decision=pd.DataFrame(),
                tickets=tickets,
                daily_summary=pd.DataFrame(),
            )
        ]
        zone_share, kl_violation = aggregate_doctrine_penalty_inputs(results, params=params)
        assert zone_share["A"] == pytest.approx(0.5)
        assert zone_share["B"] == pytest.approx(0.5)
        assert kl_violation >= 0.0


class TestResolveDoctrineAlphaSearch:
    def test_baseline_stage(self) -> None:
        assert resolve_doctrine_alpha_search("baseline") == [0.0]

    def test_soft_stage(self) -> None:
        assert resolve_doctrine_alpha_search("soft") == [0.0, 0.05]

    def test_hard_stage(self) -> None:
        assert resolve_doctrine_alpha_search("hard") == [0.20]

    def test_unknown_stage_falls_back_to_baseline(self) -> None:
        assert resolve_doctrine_alpha_search("unknown") == [0.0]
