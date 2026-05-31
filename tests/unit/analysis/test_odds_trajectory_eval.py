"""OTP-E 評価モジュールの単体テスト (DB 非依存)."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.odds_trajectory_eval import (
    join_predictions_with_trajectory,
    summarize_sample_race,
)
from vanguard.analysis.odds_trajectory_features import (
    ODDS_AT_TAU_NOW_COLUMN,
    resolve_tau_minutes,
)


def test_resolve_tau_minutes_from_applied() -> None:
    """applied_minutes_before を整数 τ に丸めること."""
    assert resolve_tau_minutes(29.2) == 29
    assert resolve_tau_minutes(None, default_tau=30) == 30


def test_join_predictions_with_trajectory() -> None:
    """LEFT JOIN が (race_id, horse_number) で整合すること."""
    pred = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "target_win": [1, 0],
            "race_date": ["2026-05-24", "2026-05-24"],
        },
    )
    traj = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            ODDS_AT_TAU_NOW_COLUMN: [3.5, 8.0],
            "otp_e_tau_minutes": [29, 29],
        },
    )
    joined = join_predictions_with_trajectory(pred, traj)
    assert len(joined) == 2
    assert joined.loc[0, ODDS_AT_TAU_NOW_COLUMN] == 3.5


def test_summarize_sample_race() -> None:
    """サンプルレース要約に馬別軌道が含まれること."""
    joined = pd.DataFrame(
        {
            "race_id": ["202605240511"] * 2,
            "horse_number": [1, 2],
            "target_win": [0, 1],
            "pred_proba": [0.01, 0.5],
            "otp_e_tau_minutes": [29, 29],
            ODDS_AT_TAU_NOW_COLUMN: [10.0, 4.0],
            "drift_60_30": [0.1, -0.05],
            "late_drift": [0.02, 0.01],
            "popularity_shift": [float("nan"), float("nan")],
            "otp_e_n_snapshots": [50, 48],
        },
    )
    summary = summarize_sample_race(joined, race_id="202605240511")
    assert summary is not None
    assert summary["race_id"] == "202605240511"
    assert summary["winner_horse_numbers"] == [2]
    horses = summary["horses"]
    assert isinstance(horses, list)
    assert len(horses) == 2
