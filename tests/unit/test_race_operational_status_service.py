"""レース運用ステータス集約のユニットテスト."""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest
from pytest_mock import MockerFixture

from tests.conftest import TEST_USER_ID
from tests.unit.test_prediction_snapshot_store import _bet_latest, _minimal_latest
from vanguard.config import settings_api
from vanguard.models.race import RaceSummary
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.evaluation_snapshot_store import read_evaluation_snapshot
from vanguard.services.play_session_service import create_play_session
from vanguard.services.prediction_snapshot_store import write_prediction_snapshot
from vanguard.services.race_operational_status_service import get_race_operational_statuses


def _race_summary(*, race_id: str) -> RaceSummary:
    return RaceSummary(
        race_id=race_id,
        race_name="テスト",
        race_number=11,
        course_cd="05",
        course_name="東京",
        start_time="15:40",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        grade="G1",
        starter_count=16,
        data_division="JRA",
    )


def _mock_race_list(mocker: MockerFixture, *, race_id: str, race_date: datetime.date) -> None:
    mocker.patch(
        "vanguard.services.race_operational_status_service.get_races_by_date",
        return_value=[_race_summary(race_id=race_id)],
    )


def _mock_payouts(mocker: MockerFixture, *, race_id: str) -> None:
    rows: list[PayoutRow] = [
        {"race_id": race_id, "payout_type": "win", "horse_numbers": [1], "payout_amount": 450},
    ]
    mocker.patch(
        "vanguard.services.prediction_evaluation_service.fetch_payouts_for_race",
        return_value=rows,
    )
    mocker.patch(
        "vanguard.services.race_operational_status_service.fetch_payouts_for_race",
        return_value=rows,
    )
    mocker.patch(
        "vanguard.services.prediction_evaluation_service.fetch_race_result_top_places",
        return_value=[
            {
                "finish_position": 1,
                "horse_number": 1,
                "horse_name": "勝ち馬",
            },
        ],
    )


def test_operational_status_pro_has_prediction(mocker: MockerFixture, tmp_path: Path) -> None:
    """PRO モードで予測済みステータスが返ること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_date = datetime.date(2026, 5, 10)
    race_id = "202605010811"
    _mock_race_list(mocker, race_id=race_id, race_date=race_date)
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_minimal_latest(
            race_id=race_id,
            prediction_version="pred_status01",
            generated_at="2026-05-10T12:00:00+09:00",
        ),
    )
    rows = get_race_operational_statuses(
        user_id=TEST_USER_ID,
        race_date=race_date,
        session_mode="pro",
    )
    assert len(rows) == 1
    assert rows[0].race_id == race_id
    assert rows[0].has_prediction is True
    assert rows[0].snapshot_count == 1


def test_operational_status_pro_adopted_version(mocker: MockerFixture, tmp_path: Path) -> None:
    """PRO 採用版が operational status に含まれること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_date = datetime.date(2026, 5, 10)
    race_id = "202605010811"
    _mock_race_list(mocker, race_id=race_id, race_date=race_date)
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_bet_latest(
            race_id=race_id,
            prediction_version="pred_status_bet",
            generated_at="2026-05-10T12:00:00+09:00",
        ),
    )
    rows = get_race_operational_statuses(
        user_id=TEST_USER_ID,
        race_date=race_date,
        session_mode="pro",
    )
    assert rows[0].adopted_prediction_version == "pred_status_bet"


def test_operational_status_pro_auto_evaluates_adopted_bet(mocker: MockerFixture, tmp_path: Path) -> None:
    """レース確定後、未評価の採用 BET 予測が一覧取得時に自動評価されること."""
    mocker.patch.object(settings_api, "prediction_snapshots_dir", tmp_path)
    race_date = datetime.date(2026, 5, 10)
    race_id = "202605010811"
    _mock_race_list(mocker, race_id=race_id, race_date=race_date)
    _mock_payouts(mocker, race_id=race_id)
    write_prediction_snapshot(
        user_id=TEST_USER_ID,
        latest=_bet_latest(
            race_id=race_id,
            prediction_version="pred_auto_eval",
            generated_at="2026-05-10T12:00:00+09:00",
        ),
    )
    rows = get_race_operational_statuses(
        user_id=TEST_USER_ID,
        race_date=race_date,
        session_mode="pro",
    )
    assert rows[0].evaluation_outcome == "hit"
    stored = read_evaluation_snapshot(
        user_id=TEST_USER_ID,
        race_id=race_id,
        prediction_version="pred_auto_eval",
    )
    assert stored is not None
    assert stored.total_return_jpy > 0


def test_operational_status_play_requires_session_id() -> None:
    """PLAY モードで session_id 未指定は ValueError であること."""
    with pytest.raises(ValueError, match="play_session_id"):
        get_race_operational_statuses(
            user_id=TEST_USER_ID,
            race_date=datetime.date(2026, 5, 10),
            session_mode="play",
            play_session_id=None,
        )


def test_operational_status_play_rejects_other_users_session(
    mocker: MockerFixture,
    tmp_path: Path,
) -> None:
    """PLAY モードで他人の session_id は拒否されること."""
    mocker.patch.object(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=5000)
    other_user = "22222222-2222-4222-8222-222222222222"
    with pytest.raises(ValueError, match="PLAY セッションが存在しない"):
        get_race_operational_statuses(
            user_id=other_user,
            race_date=datetime.date(2026, 5, 10),
            session_mode="play",
            play_session_id=session.session_id,
        )
