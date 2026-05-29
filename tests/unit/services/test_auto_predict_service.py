"""auto_predict_service の単体テスト."""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from unittest.mock import MagicMock

from pytest_mock import MockerFixture

from vanguard.app_db.auto_predict_runs import AutoPredictRunRecord
from vanguard.app_db.users import AdminUserRow
from vanguard.models.prediction import LatestPredictionResponse, PredictionStrategySummary
from vanguard.models.race import RaceDetail, RaceEntry, RaceSummary
from vanguard.services import auto_predict_service
from vanguard.services.auto_predict_service import run_auto_predict_for_user, run_auto_predict_poll_cycle


def _race_detail(*, race_id: str = "202605290101") -> RaceDetail:
    return RaceDetail(
        race_id=race_id,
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


def _latest_response(*, race_id: str = "202605290101") -> LatestPredictionResponse:
    return LatestPredictionResponse(
        race_id=race_id,
        prediction_version="v1",
        generated_at="2026-05-29T00:00:00Z",
        data_version="dv1",
        snapshot_at="2026-05-29T00:00:00Z",
        fallback_used=False,
        decision="NO_BET",
        tickets=[],
        strategy_summary=PredictionStrategySummary(
            strategy_name="test",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180_000,
            caution_message="",
        ),
    )


def _active_user(*, user_id: str = "00000000-0000-4000-8000-000000000001") -> AdminUserRow:
    now = datetime.datetime(2026, 5, 29, tzinfo=datetime.UTC)
    return AdminUserRow(
        user_id=user_id,
        email="user@example.com",
        display_name="User",
        role="member",
        status="active",
        kelly_bankroll_jpy=100_000,
        max_bet_per_race_jpy=5_000,
        max_bet_per_day_jpy=180_000,
        created_at=now,
        last_login_at=now,
    )


def test_run_auto_predict_skips_on_manual_lock(mocker: MockerFixture) -> None:
    """手動 lock がある user は skipped."""
    detail = _race_detail()
    mocker.patch(
        "vanguard.services.auto_predict_service.has_manual_prediction_lock",
        return_value=True,
    )
    insert_skipped = mocker.patch("vanguard.services.auto_predict_service.insert_skipped_auto_predict_run")

    outcome = run_auto_predict_for_user(user_id="u1", detail=detail)

    assert outcome.status == "skipped"
    assert outcome.skip_reason == "manual_prediction_exists"
    insert_skipped.assert_called_once()


def test_run_auto_predict_already_done(mocker: MockerFixture) -> None:
    """success 済み run は再実行しない."""
    detail = _race_detail()
    mocker.patch("vanguard.services.auto_predict_service.has_manual_prediction_lock", return_value=False)
    mocker.patch(
        "vanguard.services.auto_predict_service.get_auto_predict_run",
        return_value=AutoPredictRunRecord(
            race_id=detail.race_id,
            race_date=detail.race_date,
            user_id="u1",
            status="success",
            skip_reason=None,
            job_id="j1",
            triggered_at=datetime.datetime(2026, 5, 29, tzinfo=datetime.UTC),
            finished_at=datetime.datetime(2026, 5, 29, tzinfo=datetime.UTC),
            error_message=None,
        ),
    )
    claim = mocker.patch("vanguard.services.auto_predict_service.try_claim_auto_predict_run")

    outcome = run_auto_predict_for_user(user_id="u1", detail=detail)

    assert outcome.status == "already_done"
    claim.assert_not_called()


def test_run_auto_predict_success(mocker: MockerFixture) -> None:
    """claim 成功時は execute_pro_prediction_for_user を呼び success."""
    detail = _race_detail()
    latest = _latest_response()
    mocker.patch("vanguard.services.auto_predict_service.has_manual_prediction_lock", return_value=False)
    mocker.patch("vanguard.services.auto_predict_service.get_auto_predict_run", return_value=None)
    mocker.patch("vanguard.services.auto_predict_service.try_claim_auto_predict_run", return_value="claimed")
    execute = mocker.patch(
        "vanguard.services.auto_predict_service.execute_pro_prediction_for_user",
        return_value=latest,
    )
    finish = mocker.patch("vanguard.services.auto_predict_service.finish_auto_predict_run")

    outcome = run_auto_predict_for_user(user_id="u1", detail=detail)

    assert outcome.status == "success"
    assert outcome.latest is latest
    execute.assert_called_once()
    kwargs = execute.call_args.kwargs
    assert kwargs["strategy_mode"] == "long_horizon"
    assert kwargs["pro_race_tactic"] is None
    assert kwargs["prediction_source"] == "auto"
    finish.assert_called_once_with(
        user_id="u1",
        race_id=detail.race_id,
        race_date=detail.race_date,
        status="success",
    )


@dataclass(frozen=True, slots=True)
class _PollMocks:
    list_users: MagicMock
    get_races: MagicMock
    minutes: MagicMock
    t6_ready: MagicMock
    get_detail: MagicMock
    ensure_cache: MagicMock
    run_user: MagicMock


def _setup_poll_mocks(mocker: MockerFixture, *, minutes: int, t6_ready: bool) -> _PollMocks:
    detail = _race_detail()
    race = RaceSummary(
        race_id=detail.race_id,
        race_name=detail.race_name,
        race_number=detail.race_number,
        course_cd="05",
        course_name=detail.course_name,
        start_time="15:00",
        track_type=detail.track_type,
        distance=detail.distance,
        track_condition=detail.track_condition,
        weather=detail.weather,
        starter_count=detail.starter_count,
    )
    mocker.patch.object(auto_predict_service.settings_auto_predict, "enabled", True)
    mocker.patch("vanguard.config.settings_app_db", mocker.Mock(is_configured=True))
    list_users = mocker.patch(
        "vanguard.app_db.users.list_active_users",
        return_value=[_active_user()],
    )
    get_races = mocker.patch(
        "vanguard.services.race_service.get_races_by_date",
        return_value=[race],
    )
    minutes_fn = mocker.patch(
        "vanguard.services.race_service.compute_minutes_before_start",
        return_value=minutes,
    )
    t6_fn = mocker.patch(
        "vanguard.services.race_service.is_t6_odds_ready",
        return_value=(t6_ready, 1.0 if t6_ready else 0.2),
    )
    get_detail = mocker.patch(
        "vanguard.services.race_service.get_race_detail",
        return_value=detail,
    )
    ensure_cache = mocker.patch(
        "vanguard.services.auto_predict_service.ensure_race_inference_cache",
        return_value=mocker.Mock(),
    )
    run_user = mocker.patch("vanguard.services.auto_predict_service.run_auto_predict_for_user")
    return _PollMocks(list_users, get_races, minutes_fn, t6_fn, get_detail, ensure_cache, run_user)


def test_run_auto_predict_poll_cycle_outside_window(mocker: MockerFixture) -> None:
    """実行ウィンドウ外のレースはスキップ."""
    mocks = _setup_poll_mocks(mocker, minutes=40, t6_ready=True)
    run_auto_predict_poll_cycle(reference_date=datetime.date(2026, 5, 29))
    mocks.run_user.assert_not_called()


def test_run_auto_predict_poll_cycle_retries_when_t6_not_ready(mocker: MockerFixture) -> None:
    """t6 未到着時は user 執行しない."""
    mocks = _setup_poll_mocks(mocker, minutes=20, t6_ready=False)
    run_auto_predict_poll_cycle(reference_date=datetime.date(2026, 5, 29))
    mocks.run_user.assert_not_called()
    mocks.ensure_cache.assert_not_called()


def test_run_auto_predict_poll_cycle_runs_in_window(mocker: MockerFixture) -> None:
    """ウィンドウ内かつ t6 ready なら active user 分実行."""
    mocks = _setup_poll_mocks(mocker, minutes=20, t6_ready=True)
    run_auto_predict_poll_cycle(reference_date=datetime.date(2026, 5, 29))
    mocks.ensure_cache.assert_called_once()
    mocks.run_user.assert_called_once()
    assert mocks.run_user.call_args.kwargs["user_id"] == "00000000-0000-4000-8000-000000000001"
