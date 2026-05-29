"""auto_predict スケジューラの単体テスト."""

from __future__ import annotations

import asyncio

from pytest_mock import MockerFixture

from vanguard.scheduler import auto_predict as scheduler_module


def test_start_disabled_does_not_create_task(mocker: MockerFixture) -> None:
    """enabled=False ではタスクを起動しない."""
    mocker.patch.object(scheduler_module.settings_auto_predict, "enabled", False)
    scheduler_module._poll_task = None
    scheduler_module.start_auto_predict_scheduler()
    assert scheduler_module._poll_task is None


def test_start_creates_task_when_enabled(mocker: MockerFixture) -> None:
    """enabled かつ app-db 設定済みなら asyncio タスクを起動."""
    mocker.patch.object(scheduler_module.settings_auto_predict, "enabled", True)
    mocker.patch.object(scheduler_module, "settings_app_db", mocker.Mock(is_configured=True))
    mocker.patch.object(scheduler_module.settings_auto_predict, "poll_seconds", 30)
    mocker.patch("vanguard.scheduler.auto_predict.run_auto_predict_poll_cycle")
    scheduler_module._poll_task = None

    async def _run() -> None:
        scheduler_module.start_auto_predict_scheduler()
        assert scheduler_module._poll_task is not None
        assert not scheduler_module._poll_task.done()
        await scheduler_module.stop_auto_predict_scheduler()

    asyncio.run(asyncio.wait_for(_run(), timeout=2.0))
    assert scheduler_module._poll_task is None


def test_stop_cancels_running_task(mocker: MockerFixture) -> None:
    """stop でポールタスクがキャンセルされる."""
    mocker.patch.object(scheduler_module.settings_auto_predict, "enabled", True)
    mocker.patch.object(scheduler_module, "settings_app_db", mocker.Mock(is_configured=True))
    mocker.patch.object(scheduler_module.settings_auto_predict, "poll_seconds", 30)
    mocker.patch("vanguard.scheduler.auto_predict.run_auto_predict_poll_cycle")

    async def _run() -> None:
        scheduler_module._poll_task = None
        scheduler_module.start_auto_predict_scheduler()
        task = scheduler_module._poll_task
        assert task is not None
        await scheduler_module.stop_auto_predict_scheduler()
        assert task.cancelled() or task.done()

    asyncio.run(asyncio.wait_for(_run(), timeout=2.0))
