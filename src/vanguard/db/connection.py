"""PostgreSQL 接続のコンテキストマネージャとカーソルヘルパー."""

from collections.abc import Generator
from contextlib import contextmanager

import psycopg2
import psycopg2.extensions
import psycopg2.extras
import structlog

from vanguard.config import settings_db
from vanguard.exceptions import DbConnectionError

logger = structlog.get_logger()


def dict_cursor(conn: psycopg2.extensions.connection) -> psycopg2.extensions.cursor:
    """RealDictCursor を返す."""
    return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)


@contextmanager
def get_connection(*, statement_timeout_ms: int | None = None) -> Generator[psycopg2.extensions.connection]:
    """PostgreSQL 接続を提供するコンテキストマネージャ.

    Args:
        statement_timeout_ms: セッション単位の statement_timeout(ms)。None で未設定。

    Yields:
        psycopg2 のコネクションオブジェクト.

    Raises:
        DbConnectionError: DB 接続に失敗した場合.
    """
    conn = None
    try:
        conn = psycopg2.connect(settings_db.dsn)
        if statement_timeout_ms is not None and statement_timeout_ms > 0:
            with conn.cursor() as cur:
                cur.execute("SET statement_timeout = %s", (statement_timeout_ms,))
        logger.debug("DB 接続を確立", host=settings_db.host, dbname=settings_db.name)
        yield conn
    except psycopg2.OperationalError as e:
        logger.error("DB 接続に失敗", error=str(e), host=settings_db.host)
        raise DbConnectionError(f"DB 接続エラー: {e}") from e
    finally:
        if conn is not None:
            conn.close()
            logger.debug("DB 接続を閉じた")
