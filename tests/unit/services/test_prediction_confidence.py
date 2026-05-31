"""prediction_confidence の単体テスト."""

from __future__ import annotations

from vanguard.analysis.portfolio_simulator import NoBetConfig, PortfolioParams
from vanguard.models.prediction import RealtimeMlDiagnostics
from vanguard.services.prediction_confidence import compute_prediction_confidence


def test_confidence_high_when_ml_success_and_healthy_metrics() -> None:
    params = PortfolioParams(
        no_bet=NoBetConfig(min_confidence_gap=0.03, skip_if_feature_missing_rate_gt=0.30),
    )
    rating = compute_prediction_confidence(
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=True),
        win_probs_by_horse={1: 0.60, 2: 0.25, 3: 0.15},
        feature_missing_rate=0.05,
        params=params,
        fallback_used=False,
    )
    assert rating.score >= 70
    assert rating.stars >= 4


def test_confidence_lower_when_feature_missing_high() -> None:
    params = PortfolioParams(no_bet=NoBetConfig(skip_if_feature_missing_rate_gt=0.30))
    rating = compute_prediction_confidence(
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=True),
        win_probs_by_horse={1: 0.55, 2: 0.30},
        feature_missing_rate=0.45,
        params=params,
        fallback_used=False,
    )
    assert rating.score < 70


def test_confidence_low_when_ml_failed_and_data_poor() -> None:
    params = PortfolioParams()
    rating = compute_prediction_confidence(
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=False),
        win_probs_by_horse=None,
        feature_missing_rate=0.9,
        params=params,
        fallback_used=True,
    )
    assert rating.score < 20
    assert rating.stars <= 1
