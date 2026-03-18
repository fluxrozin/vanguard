"""DB スキーマインベントリを CSV に出力するスクリプト."""

import csv
import sys
from pathlib import Path

import structlog

from vanguard.db.connection import get_connection

logger = structlog.get_logger()

OUTPUT_DIR = Path("artifacts/feature_exploration")
OUTPUT_FILE = OUTPUT_DIR / "db_schema_inventory.csv"

SCHEMA_QUERY = """
SELECT
    c.table_schema,
    c.table_name,
    t.table_type,
    c.column_name,
    c.ordinal_position,
    c.data_type,
    c.is_nullable,
    COALESCE(s.n_live_tup, 0) AS estimated_row_count
FROM information_schema.columns AS c
JOIN information_schema.tables AS t
    ON c.table_schema = t.table_schema AND c.table_name = t.table_name
LEFT JOIN pg_stat_user_tables AS s
    ON c.table_schema = s.schemaname AND c.table_name = s.relname
WHERE c.table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY c.table_schema, c.table_name, c.ordinal_position
"""


def main() -> None:
    """スキーマ情報を取得して CSV に書き出す."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with get_connection(statement_timeout_ms=60_000) as conn, conn.cursor() as cur:
        cur.execute(SCHEMA_QUERY)
        rows = cur.fetchall()
        col_names = [
            "table_schema",
            "table_name",
            "table_type",
            "column_name",
            "ordinal_position",
            "data_type",
            "is_nullable",
            "estimated_row_count",
        ]

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(col_names)
        writer.writerows(rows)

    logger.info("CSV 出力完了", path=str(OUTPUT_FILE), total_rows=len(rows))

    # サマリーを集計
    tables: dict[tuple[str, str, str, int], bool] = {}
    for row in rows:
        key = (row[0], row[1], row[2], row[7])  # schema, table, type, row_count
        tables[key] = True

    table_count = len(tables)
    column_count = len(rows)
    base_tables = [k for k in tables if k[2] == "BASE TABLE"]
    views = [k for k in tables if k[2] == "VIEW"]

    logger.info(
        "サマリー",
        tables=table_count,
        columns=column_count,
        base_tables=len(base_tables),
        views=len(views),
    )

    # テーブルごとの内訳を表示
    for schema, table, ttype, est_rows in sorted(tables):
        col_count = sum(1 for r in rows if r[0] == schema and r[1] == table)
        logger.info(
            "テーブル詳細",
            schema=schema,
            table=table,
            type=ttype,
            columns=col_count,
            estimated_rows=est_rows,
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error("スクリプト実行に失敗", error=str(e), exc_info=True)
        sys.exit(1)
