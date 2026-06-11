"""Phase T U4 守備ゼロベース設計のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.phase_t_u4_defensive_zerobase_design import (
    evaluate_shrinkage_guard,
    jaccard_similarity,
    subset_ratio,
)


def test_jaccard_and_subset_ratio() -> None:
    """Jaccard と部分集合率が期待どおり算出される."""
    left = {"a", "b", "c"}
    right = {"b", "c", "d"}
    assert jaccard_similarity(left, right) == 0.5
    assert subset_ratio({"b", "c"}, left) == 1.0


def test_shrinkage_guard_rejects_low_participation() -> None:
    """参戦率不足は縮退解として不合格になる."""
    holdout = {
        "total_profit_jpy": 1000,
        "roi_pct": 120.0,
        "n_bet_races": 10,
        "monthly": [{"n_bet_races": 5}],
    }
    standard = {"roi_pct": 125.0, "n_bet_races": 200}
    out = evaluate_shrinkage_guard(holdout_metrics=holdout, standard_holdout=standard)
    assert out["passes"] is False
    assert out["checks"]["bet_race_share_ok"] is False
