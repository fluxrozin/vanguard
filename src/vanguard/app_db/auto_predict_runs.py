"""auto_predict_runs テーブル操作 — 自動予測の冪等管理."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal, cast

import structlog

from vanguard.app_db.connection import dict_cursor, get_app_connection
from vanguard.exceptions import DbConnectionError

logger = structlog.get_logger()

AutoPredictRunStatus = Literal["pending", "running", "success", "skipped", "failed"]


@dataclass(frozen=True, slots=True)
class AutoPredictRunRecord:
    """auto_predict_runs 行."""

    race_id: str
    race_date: date
    user_id: str
    status: AutoPredictRunStatus
    skip_reason: str | None
    job_id: str | None
    triggered_at: datetime
    finished_at: datetime | None
    error_message: str | None


_SELECT = """
    SELECT
      race_id,
      race_date,
      user_id::text,
      status,
      skip_reason,
      job_id,
      triggered_at,
      finished_at,
      error_message
    FROM auto_predict_runs
"""


def _row_to_record(row: dict[str, object]) -> AutoPredictRunRecord:
    finished = row.get("finished_at")
    return AutoPredictRunRecord(
        race_id=str(row["race_id"]),
        race_date=cast(date, row["race_date"]),
        user_id=str(row["user_id"]),
        status=cast(AutoPredictRunStatus, row["status"]),
        skip_reason=cast(str | None, row.get("skip_reason")),
        job_id=cast(str | None, row.get("job_id")),
        triggered_at=cast(datetime, row["triggered_at"]),
        finished_at=finished if isinstance(finished, datetime) else None,
        error_message=cast(str | None, row.get("error_message")),
    )


def get_auto_predict_run(*, user_id: str, race_id: str, race_date: date) -> AutoPredictRunRecord | None:
    """既存 run 行を取得する."""
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                f"{_SELECT} WHERE user_id = %s::uuid AND race_id = %s AND race_date = %s",
                (user_id, race_id, race_date),
            )
            row = cur.fetchone()
    except DbConnectionError:
        return None
    if row is None:
        return None
    return _row_to_record(row)


def list_auto_predict_runs(*, race_date: date | None = None) -> list[AutoPredictRunRecord]:
    """auto_predict_runs 一覧を取得する (export 用)."""
    query = f"{_SELECT}"
    params: tuple[object, ...] = ()
    if race_date is not None:
        query += " WHERE race_date = %s"
        params = (race_date,)
    query += " ORDER BY race_date DESC, triggered_at DESC"
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(query, params)
            rows = cur.fetchall()
    except DbConnectionError:
        raise
    return [_row_to_record(row) for row in rows]


def insert_skipped_auto_predict_run(
    *,
    user_id: str,
    race_id: str,
    race_date: date,
    skip_reason: str,
    job_id: str | None = None,
) -> None:
    """skipped 行を upsert する (手動 lock 等)."""
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                """
                INSERT INTO auto_predict_runs (
                  race_id, race_date, user_id, status, skip_reason, job_id, finished_at
                )
                VALUES (%s, %s, %s::uuid, 'skipped', %s, %s, now())
                ON CONFLICT (race_id, race_date, user_id)
                DO UPDATE SET
                  status = 'skipped',
                  skip_reason = EXCLUDED.skip_reason,
                  job_id = EXCLUDED.job_id,
                  finished_at = now(),
                  error_message = NULL
                WHERE auto_predict_runs.status NOT IN ('success', 'running')
                """,
                (race_id, race_date, user_id, skip_reason, job_id),
            )
            conn.commit()
    except DbConnectionError:
        logger.warning(
            "auto_predict skipped 記録に失敗",
            user_id=user_id,
            race_id=race_id,
            race_date=str(race_date),
        )


def try_claim_auto_predict_run(
    *,
    user_id: str,
    race_id: str,
    race_date: date,
    job_id: str,
) -> Literal["claimed", "already_done", "busy"]:
    """running 状態を claim する. success/skipped は already_done."""
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                f"{_SELECT} WHERE user_id = %s::uuid AND race_id = %s AND race_date = %s FOR UPDATE",
                (user_id, race_id, race_date),
            )
            existing = cur.fetchone()
            if existing is not None:
                status = str(existing["status"])
                if status in ("success", "skipped"):
                    conn.commit()
                    return "already_done"
                if status == "running":
                    conn.commit()
                    return "busy"

            cur.execute(
                """
                INSERT INTO auto_predict_runs (
                  race_id, race_date, user_id, status, job_id, triggered_at
                )
                VALUES (%s, %s, %s::uuid, 'running', %s, now())
                ON CONFLICT (race_id, race_date, user_id)
                DO UPDATE SET
                  status = 'running',
                  job_id = EXCLUDED.job_id,
                  triggered_at = now(),
                  finished_at = NULL,
                  error_message = NULL,
                  skip_reason = NULL
                WHERE auto_predict_runs.status IN ('failed', 'pending')
                """,
                (race_id, race_date, user_id, job_id),
            )
            conn.commit()
    except DbConnectionError:
        return "busy"

    refreshed = get_auto_predict_run(user_id=user_id, race_id=race_id, race_date=race_date)
    if refreshed is not None and refreshed.status in ("success", "skipped"):
        return "already_done"
    if refreshed is not None and refreshed.job_id == job_id and refreshed.status == "running":
        return "claimed"
    return "busy"


def finish_auto_predict_run(
    *,
    user_id: str,
    race_id: str,
    race_date: date,
    status: Literal["success", "failed"],
    error_message: str | None = None,
) -> None:
    """run を success / failed で終了する."""
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                """
                UPDATE auto_predict_runs
                SET status = %s,
                    finished_at = now(),
                    error_message = %s
                WHERE user_id = %s::uuid AND race_id = %s AND race_date = %s
                """,
                (status, error_message, user_id, race_id, race_date),
            )
            conn.commit()
    except DbConnectionError:
        logger.warning(
            "auto_predict 完了記録に失敗",
            user_id=user_id,
            race_id=race_id,
            race_date=str(race_date),
            status=status,
        )
