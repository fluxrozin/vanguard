"""予測分析の信頼度 (購入推奨度とは別軸)."""

from __future__ import annotations

from typing import NamedTuple

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import RealtimeMlDiagnostics


class PredictionConfidenceRating(NamedTuple):
    """分析信頼度 (100点満点 + 5段階星)."""

    score: int
    stars: int


def _stars_from_confidence_score(score: int) -> int:
    if score <= 0:
        return 0
    return min(5, max(1, (score + 19) // 20))


def _confidence_gap_score(
    win_probs_by_horse: dict[int, float] | None,
    *,
    min_confidence_gap: float,
) -> float:
    if not win_probs_by_horse or len(win_probs_by_horse) < 2 or min_confidence_gap <= 0:
        return 12.0
    top_two = sorted(win_probs_by_horse.values(), reverse=True)[:2]
    gap = top_two[0] - top_two[1]
    ratio = min(max(gap / min_confidence_gap, 0.0), 1.5)
    return min(25.0, ratio / 1.5 * 25.0)


def _confidence_feature_score(
    feature_missing_rate: float | None,
    *,
    skip_threshold: float,
) -> float:
    if feature_missing_rate is None:
        return 12.0
    if skip_threshold <= 0:
        return 25.0
    headroom = max(0.0, 1.0 - feature_missing_rate / skip_threshold)
    return headroom * 25.0


def _confidence_ml_score(diagnostics: RealtimeMlDiagnostics) -> float:
    if diagnostics.success:
        return 35.0
    if diagnostics.attempted:
        return 8.0
    return 18.0


def compute_prediction_confidence(
    *,
    realtime_ml_diagnostics: RealtimeMlDiagnostics,
    win_probs_by_horse: dict[int, float] | None,
    feature_missing_rate: float | None,
    params: PortfolioParams,
    fallback_used: bool,
) -> PredictionConfidenceRating:
    """ML 成功・pred_proba gap・特徴量品質から分析信頼度を算出する."""
    score_f = (
        _confidence_ml_score(realtime_ml_diagnostics)
        + _confidence_gap_score(
            win_probs_by_horse,
            min_confidence_gap=params.no_bet.min_confidence_gap,
        )
        + _confidence_feature_score(
            feature_missing_rate,
            skip_threshold=params.no_bet.skip_if_feature_missing_rate_gt,
        )
    )
    if fallback_used:
        score_f -= 15.0
    score = int(max(0, min(100, round(score_f))))
    return PredictionConfidenceRating(score=score, stars=_stars_from_confidence_score(score))
