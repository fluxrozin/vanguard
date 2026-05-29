"""PRO 自動予測 asyncio ポーリングスケジューラ."""

from __future__ import annotations

import asyncio
from contextlib import suppress

import structlog

from vanguard.config import settings_app_db, settings_auto_predict
from vanguard.services.auto_predict_service import run_auto_predict_poll_cycle

logger = structlog.get_logger()

_poll_task: asyncio.Task[None] | None = None


async def _auto_predict_loop() -> None:
    """設定間隔で sync ポールサイクルを実行する."""
    poll_seconds = max(settings_auto_predict.poll_seconds, 30)
    logger.info(
        "自動予測スケジューラを開始",
        poll_seconds=poll_seconds,
        enabled=settings_auto_predict.enabled,
    )
    while True:
        try:
            await asyncio.to_thread(run_auto_predict_poll_cycle)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("自動予測ポールサイクルで未処理例外")
        await asyncio.sleep(poll_seconds)


def start_auto_predict_scheduler() -> None:
    """lifespan から asyncio タスクを起動する."""
    global _poll_task
    if not settings_auto_predict.enabled:
        logger.info("VANGUARD_AUTO_PREDICT_ENABLED=0 のためスケジューラは起動しない")
        return
    if not settings_app_db.is_configured:
        logger.warning("app-db 未設定のため自動予測スケジューラは起動しない")
        return
    if _poll_task is not None and not _poll_task.done():
        return
    loop = asyncio.get_running_loop()
    _poll_task = loop.create_task(_auto_predict_loop(), name="auto_predict_poll")


async def stop_auto_predict_scheduler() -> None:
    """lifespan shutdown でタスクをキャンセルする."""
    global _poll_task
    if _poll_task is None:
        return
    _poll_task.cancel()
    with suppress(asyncio.CancelledError):
        await _poll_task
    _poll_task = None
    logger.info("自動予測スケジューラを停止")
