"""app_db 推論キャッシュ・manual lock の単体テスト."""

from __future__ import annotations

import datetime
from contextlib import contextmanager
from typing import TYPE_CHECKING
from unittest.mock import MagicMock

from pytest_mock import MockerFixture

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.app_db.inference_cache import get_race_inference_cache, upsert_race_inference_cache
from vanguard.app_db.user_race_manual_lock import has_manual_prediction_lock, upsert_manual_prediction_lock
from vanguard.models.race import RaceDetail, RaceEntry
from vanguard.models.race_inference_cache import RaceInferenceCache

if TYPE_CHECKING:
    from collections.abc import Generator


def _race_detail() -> RaceDetail:
    return RaceDetail(
        race_id="202605290101",
        race_name="テスト",
        race_number=1,
        race_date=datetime.date(2026, 5, 29),
        course_name="東京",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        starter_count=1,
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
                odds=3.5,
                popularity=1,
            ),
        ],
    )


def _cache_row() -> RaceInferenceCache:
    return RaceInferenceCache(
        race_id="202605290101",
        race_date=datetime.date(2026, 5, 29),
        data_version="dv1",
        snapshot_at="t",
        detail=_race_detail(),
        entry_snapshot=[],
        candidate_tickets=[],
        base_params=PortfolioParams(),
        ev_thresholds={"win": 1.0},
    )


def _mock_app_db(mocker: MockerFixture, *, fetchone: object) -> MagicMock:
    cursor = MagicMock()
    cursor.fetchone.return_value = fetchone

    @contextmanager
    def fake_get_app_connection() -> Generator[MagicMock]:
        yield MagicMock()

    @contextmanager
    def fake_dict_cursor(_conn: MagicMock) -> Generator[MagicMock]:
        yield cursor

    mocker.patch("vanguard.app_db.inference_cache.get_app_connection", fake_get_app_connection)
    mocker.patch("vanguard.app_db.inference_cache.dict_cursor", fake_dict_cursor)
    return cursor


def _mock_manual_lock_db(mocker: MockerFixture, *, fetchone: object) -> MagicMock:
    cursor = MagicMock()
    cursor.fetchone.return_value = fetchone

    @contextmanager
    def fake_get_app_connection() -> Generator[MagicMock]:
        conn = MagicMock()
        yield conn

    @contextmanager
    def fake_dict_cursor(_conn: MagicMock) -> Generator[MagicMock]:
        yield cursor

    mocker.patch("vanguard.app_db.user_race_manual_lock.get_app_connection", fake_get_app_connection)
    mocker.patch("vanguard.app_db.user_race_manual_lock.dict_cursor", fake_dict_cursor)
    return cursor


def test_get_race_inference_cache_hit(mocker: MockerFixture) -> None:
    """DB 行から RaceInferenceCache を復元できること."""
    cache = _cache_row()
    payload = cache.model_dump(mode="json")
    _mock_app_db(mocker, fetchone={"inference_json": payload})

    loaded = get_race_inference_cache(race_id=cache.race_id, race_date=datetime.date(2026, 5, 29))
    assert loaded is not None
    assert loaded.race_id == cache.race_id


def test_upsert_race_inference_cache_executes_sql(mocker: MockerFixture) -> None:
    """upsert が INSERT を発行すること."""
    cache = _cache_row()
    cursor = _mock_app_db(mocker, fetchone=None)

    upsert_race_inference_cache(cache=cache, data_version="dv1")
    cursor.execute.assert_called_once()
    sql = cursor.execute.call_args[0][0]
    assert "INSERT INTO race_inference_cache" in sql


def test_manual_lock_upsert(mocker: MockerFixture) -> None:
    """manual lock upsert が SQL を発行すること."""
    cursor = _mock_manual_lock_db(mocker, fetchone=None)

    upsert_manual_prediction_lock(
        user_id="11111111-1111-4111-8111-111111111111",
        race_id="202605290101",
        race_date=datetime.date(2026, 5, 29),
    )
    cursor.execute.assert_called_once()
    sql = cursor.execute.call_args[0][0]
    assert "INSERT INTO user_race_manual_lock" in sql


def test_has_manual_prediction_lock_true(mocker: MockerFixture) -> None:
    """lock 行があれば True を返すこと."""
    _mock_manual_lock_db(mocker, fetchone={"exists": 1})

    assert has_manual_prediction_lock(
        user_id="11111111-1111-4111-8111-111111111111",
        race_id="202605290101",
        race_date=datetime.date(2026, 5, 29),
    )
