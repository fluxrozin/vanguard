"""weekly_predictions_export の単体テスト."""

from __future__ import annotations

import pandas as pd
from pytest_mock import MockerFixture

from vanguard.analysis.weekly_predictions_export import (
    DECISION_STYLE_EXPORT_COLUMNS,
    _compute_style_probs_from_counts,
    ensure_decision_style_columns,
)


def test_compute_style_probs_from_counts() -> None:
    """脚質カウントから確率列を算出できること."""
    frame = pd.DataFrame(
        {
            "horse_race_count": [10, 4],
            "horse_running_style_front": [3, 0],
            "horse_running_style_stalker": [5, 2],
            "horse_running_style_closer": [2, 2],
        }
    )
    out = _compute_style_probs_from_counts(frame)
    assert out.loc[0, "horse_front_runner_prob"] == 0.3
    assert out.loc[0, "horse_stalker_prob"] == 0.5
    assert out.loc[0, "horse_closer_prob"] == 0.2
    assert out.loc[1, "horse_stalker_prob"] == 0.5


def test_ensure_decision_style_columns_from_counts_without_db() -> None:
    """生カウント列がある場合は DB なしで脚質列を同梱できること."""
    predictions = pd.DataFrame(
        {
            "race_id": ["r1"],
            "horse_number": [1],
            "race_date": ["2026-03-02"],
            "horse_race_count": [10],
            "horse_running_style_front": [2],
            "horse_running_style_stalker": [6],
            "horse_running_style_closer": [2],
        }
    )
    out = ensure_decision_style_columns(predictions, enrich_from_db=False)
    for col in DECISION_STYLE_EXPORT_COLUMNS:
        assert col in out.columns
    assert float(out.loc[0, "horse_stalker_prob"]) == 0.6


def test_ensure_decision_style_columns_enriches_from_db(mocker: MockerFixture) -> None:
    """脚質列欠損時に DB lookup で補完できること."""
    predictions = pd.DataFrame(
        {
            "race_id": ["202603020101"],
            "horse_number": [3],
            "race_date": ["2026-03-02"],
        }
    )
    lookup = pd.DataFrame(
        {
            "race_id": ["202603020101"],
            "horse_number": [3],
            "horse_front_runner_prob": [0.1],
            "horse_stalker_prob": [0.7],
            "horse_closer_prob": [0.2],
        }
    )
    mocker.patch(
        "vanguard.analysis.weekly_predictions_export._load_style_lookup_from_db",
        return_value=lookup,
    )
    out = ensure_decision_style_columns(predictions, enrich_from_db=True)
    assert float(out.loc[0, "horse_stalker_prob"]) == 0.7


def test_ensure_decision_style_columns_skips_when_complete() -> None:
    """脚質列が揃っている場合は入力をそのまま返すこと."""
    predictions = pd.DataFrame(
        {
            "race_id": ["r1"],
            "horse_number": [1],
            "horse_front_runner_prob": [0.2],
            "horse_stalker_prob": [0.5],
            "horse_closer_prob": [0.3],
        }
    )
    out = ensure_decision_style_columns(predictions, enrich_from_db=False)
    pd.testing.assert_frame_equal(out, predictions)
