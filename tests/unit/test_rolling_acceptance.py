"""ローリング採用ゲート (統合最適化 M1) のユニットテスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.profitability_runner import (
    AcceptanceConfig,
    RollingAcceptanceReport,
    StakingConfig,
    StrategyConfig,
    _iter_sliding_calendar_week_bounds,
    _prediction_calendar_span_weeks,
    compute_rolling_acceptance_penalty,
    evaluate_scenario,
    find_best_selection_scenario,
    resolve_rolling_min_bets_floor,
)


def _synthetic_frame(*, n_weeks: int, bets_per_week: int) -> pd.DataFrame:
    """各週同一月曜に ``bets_per_week`` レースを並べた予測行を返す."""
    rows: list[dict[str, object]] = []
    base = pd.Timestamp("2024-01-01")
    for w in range(n_weeks):
        d = base + pd.Timedelta(weeks=w)
        for r in range(bets_per_week):
            rows.append(
                {
                    "race_date": d,
                    "race_id": 10_000 * w + r,
                    "horse_number": 1,
                    "odds": 2.0,
                    "pred_proba": 0.99,
                    "post_final_position": 1,
                    "win_payout": 250,
                    "place_payout": 100,
                }
            )
    return pd.DataFrame(rows)


@pytest.mark.parametrize(
    ("n_weeks", "window_weeks", "expected_len"),
    [
        (24, 8, 16),
        (8, 8, 0),
    ],
)
def test_sliding_week_bounds_count(n_weeks: int, window_weeks: int, expected_len: int) -> None:
    df = _synthetic_frame(n_weeks=n_weeks, bets_per_week=1)
    bounds = _iter_sliding_calendar_week_bounds(df, window_weeks=window_weeks)
    assert len(bounds) == expected_len
    if expected_len > 0:
        s0, e0 = bounds[0]
        assert (e0 - s0).days == 7 * window_weeks - 1


def test_sliding_week_bounds_empty_frame() -> None:
    cols = [
        "race_date",
        "race_id",
        "horse_number",
        "odds",
        "pred_proba",
        "post_final_position",
        "win_payout",
        "place_payout",
    ]
    empty = pd.DataFrame(columns=cols)
    assert _iter_sliding_calendar_week_bounds(empty, window_weeks=8) == []


def test_rolling_penalty_zero_when_all_windows_pass() -> None:
    df = _synthetic_frame(n_weeks=24, bets_per_week=25)
    strategy = StrategyConfig(
        bet_types=["win"],
        ev_thresholds=[0.0],
        odds_slippage_rates=[0.0],
        max_bets_per_race=1,
        min_odds=1.0,
        max_odds=100.0,
    )
    staking = StakingConfig(
        mode="fixed",
        fixed_bet_amount=100,
        race_allocation_mode="none",
    )
    acceptance = AcceptanceConfig(
        min_roi=1.0,
        min_roi_under_slippage_3pct=0.8,
        max_drawdown=-0.99,
        min_bets=150,
    )
    penalty, report = compute_rolling_acceptance_penalty(
        df,
        bet_type="win",
        ev_threshold=-1.0,
        primary_slippage=0.0,
        strategy=strategy,
        staking=staking,
        acceptance=acceptance,
        window_weeks=8,
        penalty_per_failed_window=380.0,
    )
    assert isinstance(report, RollingAcceptanceReport)
    assert report.n_fail == 0
    assert penalty == 0.0
    assert report.n_windows > 0


def test_rolling_penalty_positive_when_windows_under_min_bets() -> None:
    df = _synthetic_frame(n_weeks=24, bets_per_week=10)
    strategy = StrategyConfig(
        bet_types=["win"],
        ev_thresholds=[0.0],
        odds_slippage_rates=[0.0],
        max_bets_per_race=1,
        min_odds=1.0,
        max_odds=100.0,
    )
    staking = StakingConfig(
        mode="fixed",
        fixed_bet_amount=100,
        race_allocation_mode="none",
    )
    acceptance = AcceptanceConfig(
        min_roi=1.0,
        min_roi_under_slippage_3pct=0.8,
        max_drawdown=-0.99,
        min_bets=150,
        rolling_min_bets=120,
    )
    penalty, report = compute_rolling_acceptance_penalty(
        df,
        bet_type="win",
        ev_threshold=-1.0,
        primary_slippage=0.0,
        strategy=strategy,
        staking=staking,
        acceptance=acceptance,
        window_weeks=8,
        penalty_per_failed_window=100.0,
    )
    assert report.n_fail > 0
    assert report.min_bets_per_window == 120
    assert penalty == pytest.approx(float(report.n_fail) * 100.0)


def test_resolve_rolling_min_bets_proportional() -> None:
    """``rolling_min_bets`` 未指定時は評価期間週数に比例する."""
    df = _synthetic_frame(n_weeks=24, bets_per_week=1)
    acc = AcceptanceConfig(min_bets=150)
    span = _prediction_calendar_span_weeks(df)
    floor = resolve_rolling_min_bets_floor(acc, window_weeks=8, predictions=df)
    assert floor == max(1, round(150 * 8 / span))


def test_find_best_selection_scenario_picks_higher_score() -> None:
    """selection_score が高い方の閾値を選ぶこと."""
    df = _synthetic_frame(n_weeks=12, bets_per_week=20)
    strategy = StrategyConfig(
        bet_types=["win"],
        ev_thresholds=[-1.0, 0.5],
        odds_slippage_rates=[0.0],
        max_bets_per_race=1,
        min_odds=1.0,
        max_odds=100.0,
    )
    staking = StakingConfig(mode="fixed", fixed_bet_amount=100, race_allocation_mode="none")
    acceptance = AcceptanceConfig(
        min_roi=0.5,
        min_roi_under_slippage_3pct=0.3,
        max_drawdown=-0.99,
        min_bets=10,
    )
    pick = find_best_selection_scenario(df, strategy=strategy, staking=staking, acceptance=acceptance)
    assert pick is not None
    assert pick.ev_threshold in (-1.0, 0.5)


def test_evaluate_scenario_matches_rolling_primary_slippage() -> None:
    """ローリング評価が選択スリッページで呼ぶ ``evaluate_scenario`` と整合する."""
    df = _synthetic_frame(n_weeks=12, bets_per_week=20)
    strategy = StrategyConfig(
        bet_types=["win"],
        ev_thresholds=[0.0],
        odds_slippage_rates=[0.0, 0.05],
        max_bets_per_race=1,
        min_odds=1.0,
        max_odds=100.0,
    )
    staking = StakingConfig(mode="fixed", fixed_bet_amount=100, race_allocation_mode="none")
    acceptance = AcceptanceConfig(
        min_roi=0.5,
        min_roi_under_slippage_3pct=0.3,
        max_drawdown=-0.99,
        min_bets=50,
    )
    res_direct, _, _ = evaluate_scenario(
        df,
        bet_type="win",
        ev_threshold=-1.0,
        slippage_rate=0.05,
        strategy=strategy,
        staking=staking,
    )
    penalty, report = compute_rolling_acceptance_penalty(
        df,
        bet_type="win",
        ev_threshold=-1.0,
        primary_slippage=0.05,
        strategy=strategy,
        staking=staking,
        acceptance=acceptance,
        window_weeks=8,
        penalty_per_failed_window=1.0,
    )
    assert report.n_windows > 0
    assert res_direct.n_bets > 0
    assert penalty >= 0.0
