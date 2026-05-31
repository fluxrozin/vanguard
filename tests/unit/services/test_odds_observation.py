"""OddsObservation 契約のユニットテスト."""

from __future__ import annotations

import datetime
from typing import cast

import pandas as pd
from pytest_mock import MockerFixture

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.odds_observation import OddsObservation
from vanguard.models.race import RaceDetail, RaceEntry
from vanguard.repositories.race_repository import RacePreRaceWinOddsRow
from vanguard.services.odds_observation import (
    build_odds_observations,
    odds_observations_equal,
)


def _detail_with_odds() -> RaceDetail:
    return RaceDetail(
        race_id="202605310801",
        race_name="テスト",
        race_number=1,
        race_date=datetime.date(2026, 5, 31),
        course_name="東京",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        starter_count=2,
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="馬A",
                sex="牡",
                age=4,
                jockey_name="騎手A",
                trainer_name="調教師A",
                impost_weight=57.0,
                odds=6.2,
                popularity=2,
            ),
            RaceEntry(
                bracket_number=2,
                horse_number=2,
                horse_name="馬B",
                sex="牡",
                age=4,
                jockey_name="騎手B",
                trainer_name="調教師B",
                impost_weight=57.0,
                odds=4.7,
                popularity=1,
            ),
        ],
    )


def test_build_odds_observations_from_history_rows() -> None:
    """履歴行ごとの minutes_before_start が観測に反映されること."""
    rows: list[RacePreRaceWinOddsRow] = [
        {
            "horse_number": 1,
            "odds_value": 6.2,
            "announcement_timestamp": datetime.datetime(2026, 5, 31, 9, 19, tzinfo=datetime.UTC),
            "minutes_before_start": 36,
        },
        {
            "horse_number": 2,
            "odds_value": 4.7,
            "announcement_timestamp": datetime.datetime(2026, 5, 31, 9, 25, tzinfo=datetime.UTC),
            "minutes_before_start": 30,
        },
    ]
    observations = build_odds_observations(
        _detail_with_odds(),
        source="history",
        applied_minutes_before=30,
        history_rows=rows,
    )
    assert len(observations) == 2
    by_hn = {obs.horse_number: obs for obs in observations}
    assert by_hn[1].minutes_before_start == 36
    assert by_hn[2].minutes_before_start == 30
    assert by_hn[1].source == "history"
    assert by_hn[1].odds_value == 6.2


def test_odds_observations_equal_detects_change() -> None:
    """オッズ値の差分を検出できること."""
    left = [
        OddsObservation(
            horse_number=1,
            odds_value=3.0,
            minutes_before_start=30,
            source="history",
        ),
    ]
    right = [
        OddsObservation(
            horse_number=1,
            odds_value=3.5,
            minutes_before_start=30,
            source="history",
        ),
    ]
    assert not odds_observations_equal(left, right)


def test_build_pipeline_candidates_prefers_live_detail_odds(mocker: MockerFixture) -> None:
    """パイプライン CSV の odds_t30 より出走表の観測オッズを EV に使うこと."""
    from vanguard.services import prediction_service

    detail = _detail_with_odds()
    dataset = pd.DataFrame(
        {
            "race_id": [detail.race_id, detail.race_id],
            "horse_number": [1, 2],
            "pred_proba": [0.6, 0.4],
            "odds_t30": [99.0, 88.0],
        }
    )
    mocker.patch.object(prediction_service, "_load_pipeline_predictions", return_value=dataset)
    captured_runners: list[tuple[int, str, float, float, float | None]] = []

    def _capture_runners(**kwargs: object) -> list[object]:
        runners = kwargs.get("runners")
        if isinstance(runners, list):
            for runner in runners:
                if isinstance(runner, tuple) and len(runner) == 5:
                    captured_runners.append(
                        cast("tuple[int, str, float, float, float | None]", runner),
                    )
        return []

    mocker.patch.object(prediction_service, "_build_ticket_candidates", side_effect=_capture_runners)

    prediction_service._build_pipeline_candidates(detail, params=PortfolioParams())

    assert captured_runners
    odds_used = {hn: odds for hn, _name, _wp, odds, _pop in captured_runners}
    assert odds_used[1] == 6.2
    assert odds_used[2] == 4.7
