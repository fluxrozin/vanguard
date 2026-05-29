"""race_inference_cache テーブル操作."""

from __future__ import annotations

import json
from datetime import date
from typing import cast

import structlog

from vanguard.app_db.connection import dict_cursor, get_app_connection
from vanguard.exceptions import DbConnectionError
from vanguard.models.race_inference_cache import RaceInferenceCache

logger = structlog.get_logger()


def get_race_inference_cache(*, race_id: str, race_date: date) -> RaceInferenceCache | None:
    """DB から推論キャッシュを取得する."""
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                """
                SELECT inference_json
                FROM race_inference_cache
                WHERE race_id = %s AND race_date = %s
                """,
                (race_id, race_date),
            )
            row = cur.fetchone()
    except DbConnectionError:
        return None
    if row is None:
        return None
    raw = row["inference_json"]
    payload = json.loads(raw) if isinstance(raw, str) else raw
    try:
        return RaceInferenceCache.model_validate(payload)
    except Exception as exc:
        logger.warning(
            "推論キャッシュ JSON の復元に失敗したため無視する",
            race_id=race_id,
            race_date=str(race_date),
            error=str(exc),
        )
        return None


def upsert_race_inference_cache(*, cache: RaceInferenceCache, data_version: str) -> None:
    """推論キャッシュを DB に保存する."""
    if cache.race_date is None:
        return
    payload = cache.model_dump(mode="json")
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                """
                INSERT INTO race_inference_cache (race_id, race_date, data_version, inference_json)
                VALUES (%s, %s, %s, %s::jsonb)
                ON CONFLICT (race_id, race_date)
                DO UPDATE SET
                  data_version = EXCLUDED.data_version,
                  inference_json = EXCLUDED.inference_json,
                  created_at = now()
                """,
                (cache.race_id, cache.race_date, data_version, json.dumps(payload)),
            )
            conn.commit()
    except DbConnectionError:
        raise
    logger.info(
        "推論キャッシュを保存",
        race_id=cache.race_id,
        race_date=str(cache.race_date),
        data_version=data_version,
        candidate_count=len(cache.candidate_tickets),
    )


def delete_race_inference_cache(*, race_id: str, race_date: date) -> bool:
    """推論キャッシュを削除する (テスト用)."""
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                "DELETE FROM race_inference_cache WHERE race_id = %s AND race_date = %s",
                (race_id, race_date),
            )
            deleted = cur.rowcount > 0
            conn.commit()
    except DbConnectionError:
        return False
    return cast(bool, deleted)
