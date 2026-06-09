"""OTP 段階 4: オッズ軌道特徴の単体テスト."""

from __future__ import annotations

import math

import pandas as pd

from vanguard.analysis.odds_trajectory_features import (
    DRIFT_60_30_COLUMN,
    LATE_DRIFT_COLUMN,
    ODDS_AT_TAU_NOW_COLUMN,
    POPULARITY_SHIFT_COLUMN,
    OddsTrajectoryPoint,
    compute_horse_odds_trajectory_features,
    compute_horse_odds_trajectory_t2_t6_features,
    compute_race_odds_trajectory_frame,
    points_from_snapshot_odds_by_minute,
    resolve_tau_minutes,
    summarize_trajectory_coverage,
)


def test_tau_excludes_leak_observations_closer_than_tau() -> None:
    """発走 τ 分前より近い告知は使わないこと."""
    points: list[OddsTrajectoryPoint] = [
        {"minutes_before": 60, "odds": 10.0},
        {"minutes_before": 30, "odds": 8.0},
        {"minutes_before": 15, "odds": 5.0},
    ]
    row = compute_horse_odds_trajectory_features(points, horse_number=1, tau_minutes=20)
    assert row["otp_e_n_snapshots"] == 2
    assert row[ODDS_AT_TAU_NOW_COLUMN] == 8.0
    assert row[DRIFT_60_30_COLUMN] == (8.0 - 10.0) / 10.0


def test_late_drift_with_tau_29() -> None:
    """τ=29 のとき 29〜30 分ウィンドウで late_drift が算出されること."""
    points: list[OddsTrajectoryPoint] = [
        {"minutes_before": 60, "odds": 10.0},
        {"minutes_before": 30, "odds": 8.0},
        {"minutes_before": 29, "odds": 7.5},
    ]
    row = compute_horse_odds_trajectory_features(points, horse_number=5, tau_minutes=29)
    assert row[LATE_DRIFT_COLUMN] == (7.5 - 8.0) / 8.0


def test_late_drift_fallback_nearest_two_observations() -> None:
    """30 分以内が無いとき発走近傍 2 観測で late_drift を代用すること."""
    points: list[OddsTrajectoryPoint] = [
        {"minutes_before": 120, "odds": 12.0},
        {"minutes_before": 90, "odds": 11.0},
        {"minutes_before": 45, "odds": 10.0},
        {"minutes_before": 35, "odds": 9.0},
    ]
    row = compute_horse_odds_trajectory_features(points, horse_number=6, tau_minutes=30)
    assert row[LATE_DRIFT_COLUMN] == (10.0 - 9.0) / 9.0


def test_resolve_tau_rounds_applied() -> None:
    assert resolve_tau_minutes(29.7) == 30


def test_drift_60_30_and_late_drift() -> None:
    """60→30 ドリフトと直前 30 分ドリフトが算出されること."""
    points: list[OddsTrajectoryPoint] = [
        {"minutes_before": 90, "odds": 12.0},
        {"minutes_before": 60, "odds": 10.0},
        {"minutes_before": 45, "odds": 9.0},
        {"minutes_before": 30, "odds": 8.0},
        {"minutes_before": 25, "odds": 7.0},
    ]
    row = compute_horse_odds_trajectory_features(points, horse_number=2, tau_minutes=20)
    assert row[DRIFT_60_30_COLUMN] == (8.0 - 10.0) / 10.0
    assert row[LATE_DRIFT_COLUMN] == (7.0 - 8.0) / 8.0


def test_popularity_shift_when_popularity_present() -> None:
    """人気系列があるとき popularity_shift が算出されること."""
    points: list[OddsTrajectoryPoint] = [
        {"minutes_before": 60, "odds": 10.0, "popularity": 5},
        {"minutes_before": 30, "odds": 8.0, "popularity": 3},
        {"minutes_before": 22, "odds": 7.5, "popularity": 2},
    ]
    row = compute_horse_odds_trajectory_features(points, horse_number=3, tau_minutes=20)
    assert row[POPULARITY_SHIFT_COLUMN] == -3.0


def test_insufficient_snapshots_returns_nan() -> None:
    """有効観測が min_snapshots 未満なら NaN 行になること."""
    points: list[OddsTrajectoryPoint] = [{"minutes_before": 40, "odds": 4.0}]
    row = compute_horse_odds_trajectory_features(points, horse_number=4, tau_minutes=30)
    assert row["otp_e_n_snapshots"] == 0
    assert math.isnan(row[ODDS_AT_TAU_NOW_COLUMN])


def test_points_from_snapshot_odds_by_minute() -> None:
    """分前スナップショット dict から観測列を構築できること."""
    built = points_from_snapshot_odds_by_minute({6: 3.5, 30: 4.0, 60: 5.0})
    assert len(built) == 3


def test_compute_race_frame_and_coverage() -> None:
    """レース単位 DataFrame とカバレッジ要約が動作すること."""
    by_horse: dict[int, list[OddsTrajectoryPoint]] = {
        1: [
            {"minutes_before": 60, "odds": 10.0},
            {"minutes_before": 30, "odds": 8.0},
            {"minutes_before": 25, "odds": 7.0},
        ],
        2: [{"minutes_before": 50, "odds": 6.0}],
    }
    frame = compute_race_odds_trajectory_frame(by_horse, tau_minutes=20)
    assert len(frame) == 2
    cov = summarize_trajectory_coverage(frame)
    assert cov[DRIFT_60_30_COLUMN] == 0.5
    assert isinstance(frame, pd.DataFrame)


def test_t2_t6_missing_t6_all_nan_except_missing_count() -> None:
    row = compute_horse_odds_trajectory_t2_t6_features({"t5": 8.0}, horse_number=1)
    assert row["missing_snapshot_count_t2_t6"] == 5.0
    assert row["log_odds_delta_t5_t6"] != row["log_odds_delta_t5_t6"]  # NaN
