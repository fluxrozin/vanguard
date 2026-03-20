"""P1-1 向けの特徴量カラム棚卸 CSV を生成するスクリプト."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import psycopg2
import structlog

from vanguard.db.connection import get_connection

logger = structlog.get_logger()

OUTPUT_DIR = Path("artifacts/feature_exploration")
OUTPUT_FILE = OUTPUT_DIR / "feature_column_inventory.csv"
SHORTLIST_FILE = OUTPUT_DIR / "feature_column_inventory_shortlist.csv"

TARGET_TABLES = {
    "race_entries",
    "race_entry_stats",
    "race_entries_extra",
    "race_comments_features",
    "horses",
    "payouts",
    "courses",
    "v_horse_previous_races",
}

INVENTORY_QUERY = """
SELECT
    c.table_schema,
    c.table_name,
    c.column_name,
    c.ordinal_position,
    c.data_type,
    c.is_nullable,
    cls.relkind,
    COALESCE(st.n_live_tup, 0) AS estimated_row_count,
    ps.null_frac
FROM information_schema.columns AS c
JOIN pg_namespace AS ns
    ON ns.nspname = c.table_schema
JOIN pg_class AS cls
    ON cls.relnamespace = ns.oid
   AND cls.relname = c.table_name
LEFT JOIN pg_stat_user_tables AS st
    ON st.schemaname = c.table_schema
   AND st.relname = c.table_name
LEFT JOIN pg_stats AS ps
    ON ps.schemaname = c.table_schema
   AND ps.tablename = c.table_name
   AND ps.attname = c.column_name
WHERE c.table_schema = 'public'
  AND c.table_name = ANY(%s)
ORDER BY c.table_name, c.ordinal_position;
"""


@dataclass(frozen=True)
class InventoryRow:
    """CSV 出力用の1行データ."""

    table_schema: str
    table_name: str
    relation_kind: str
    column_name: str
    ordinal_position: int
    data_type: str
    is_nullable: str
    estimated_row_count: int
    null_fraction_estimated: float | None
    non_null_rate_estimated: float | None
    leak_risk: str
    availability_timing: str
    candidate_scope: str


def _relation_kind_label(relkind: str) -> str:
    mapping = {
        "r": "base_table",
        "p": "partitioned_table",
        "v": "view",
        "m": "materialized_view",
    }
    return mapping.get(relkind, relkind)


def _classify_leak_risk(table_name: str, column_name: str) -> str:
    """列名ベースでリークリスクを簡易分類する."""
    col = column_name.lower()
    tbl = table_name.lower()

    high_risk_tokens = (
        "post_",
        "payout",
        "payoff",
        "result",
        "rank",
        "final",
        "finish",
        "arrival",
        "winning",
        "time_diff",
    )
    medium_risk_tokens = (
        "odds",
        "popularity",
        "win_rate",
    )

    if tbl == "payouts":
        return "high"
    if any(token in col for token in high_risk_tokens):
        return "high"
    if any(token in col for token in medium_risk_tokens):
        return "medium"
    return "low"


def _classify_availability_timing(table_name: str, column_name: str) -> str:
    """予測時点での取得可否を簡易分類する."""
    col = column_name.lower()
    tbl = table_name.lower()

    if tbl == "payouts":
        return "post_race_only"
    if col.startswith("post_"):
        return "post_race_only"
    if "result" in col or "final" in col or "rank" in col:
        return "post_race_only"
    if "odds" in col:
        return "pre_race_snapshot_required"
    return "pre_race_available"


def _to_int(value: object, *, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return int(float(raw))
        except ValueError:
            return default
    return default


def _to_float_or_none(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        try:
            return float(raw)
        except ValueError:
            return None
    return None


def _to_inventory_row(raw: tuple[object, ...]) -> InventoryRow:
    table_schema = str(raw[0])
    table_name = str(raw[1])
    column_name = str(raw[2])
    ordinal_position = _to_int(raw[3])
    data_type = str(raw[4])
    is_nullable = str(raw[5])
    relation_kind = _relation_kind_label(str(raw[6]))
    estimated_row_count = _to_int(raw[7], default=0)
    null_frac_raw = raw[8]
    null_frac = _to_float_or_none(null_frac_raw)
    non_null_rate = None if null_frac is None else 1.0 - null_frac

    return InventoryRow(
        table_schema=table_schema,
        table_name=table_name,
        relation_kind=relation_kind,
        column_name=column_name,
        ordinal_position=ordinal_position,
        data_type=data_type,
        is_nullable=is_nullable,
        estimated_row_count=estimated_row_count,
        null_fraction_estimated=null_frac,
        non_null_rate_estimated=non_null_rate,
        leak_risk=_classify_leak_risk(table_name, column_name),
        availability_timing=_classify_availability_timing(table_name, column_name),
        candidate_scope="p1_target",
    )


def _write_csv(rows: list[InventoryRow]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "table_schema",
                "table_name",
                "relation_kind",
                "column_name",
                "ordinal_position",
                "data_type",
                "is_nullable",
                "estimated_row_count",
                "null_fraction_estimated",
                "non_null_rate_estimated",
                "leak_risk",
                "availability_timing",
                "candidate_scope",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row.table_schema,
                    row.table_name,
                    row.relation_kind,
                    row.column_name,
                    row.ordinal_position,
                    row.data_type,
                    row.is_nullable,
                    row.estimated_row_count,
                    "" if row.null_fraction_estimated is None else f"{row.null_fraction_estimated:.6f}",
                    "" if row.non_null_rate_estimated is None else f"{row.non_null_rate_estimated:.6f}",
                    row.leak_risk,
                    row.availability_timing,
                    row.candidate_scope,
                ]
            )


def _write_shortlist_csv(rows: list[InventoryRow]) -> int:
    """単変量スクリーニング投入候補を出力する."""
    shortlist = [
        row
        for row in rows
        if row.availability_timing in {"pre_race_available", "pre_race_snapshot_required"}
        and row.leak_risk in {"low", "medium"}
        and (row.non_null_rate_estimated is None or row.non_null_rate_estimated >= 0.70)
    ]

    with SHORTLIST_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "table_name",
                "column_name",
                "data_type",
                "non_null_rate_estimated",
                "leak_risk",
                "availability_timing",
            ]
        )
        for row in shortlist:
            writer.writerow(
                [
                    row.table_name,
                    row.column_name,
                    row.data_type,
                    "" if row.non_null_rate_estimated is None else f"{row.non_null_rate_estimated:.6f}",
                    row.leak_risk,
                    row.availability_timing,
                ]
            )
    return len(shortlist)


def main() -> None:
    """ターゲットテーブルの特徴量棚卸 CSV を生成する."""
    with get_connection(statement_timeout_ms=120_000) as conn, conn.cursor() as cur:
        cur.execute(INVENTORY_QUERY, (sorted(TARGET_TABLES),))
        raw_rows = cur.fetchall()

    rows = [_to_inventory_row(raw) for raw in raw_rows]
    _write_csv(rows)
    shortlist_count = _write_shortlist_csv(rows)

    high_risk = sum(1 for row in rows if row.leak_risk == "high")
    medium_risk = sum(1 for row in rows if row.leak_risk == "medium")
    no_stats = sum(1 for row in rows if row.null_fraction_estimated is None)
    tables = sorted({row.table_name for row in rows})

    logger.info(
        "特徴量カラム棚卸を出力",
        output_path=str(OUTPUT_FILE),
        total_columns=len(rows),
        tables=tables,
        high_risk_columns=high_risk,
        medium_risk_columns=medium_risk,
        no_stats_columns=no_stats,
        shortlist_columns=shortlist_count,
        shortlist_path=str(SHORTLIST_FILE),
    )


if __name__ == "__main__":
    try:
        main()
    except (psycopg2.Error, OSError, ValueError, TypeError) as e:
        logger.error("特徴量カラム棚卸の生成に失敗", error=str(e), exc_info=True)
        raise
