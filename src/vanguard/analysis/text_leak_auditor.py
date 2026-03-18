"""構造化コメント特徴量の時点リーク監査.

`race_comments_features` の `updated_at` が対象レース日(`race_entries.race_date`)を
超過していないかを自動検査し、監査レポートを出力する。
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import pandas as pd
import structlog

from vanguard.db.connection import get_connection

logger = structlog.get_logger()

_SQL_AGG = """
WITH base AS (
    SELECT
        rcf.race_id,
        rcf.horse_number,
        rcf.target_column,
        rcf.updated_at,
        re.race_date
    FROM race_comments_features rcf
    JOIN race_entries re ON rcf.race_id = re.race_id AND rcf.horse_number = re.horse_number
    WHERE rcf.target_column IN ('kb_stable_comment', 'nk_stable_comment', 'kb_training_analysis')
      AND re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND (%s IS NULL OR re.race_date >= %s)
      AND (%s IS NULL OR re.race_date <= %s)
)
SELECT
    target_column,
    COUNT(*)::bigint AS n_rows,
    COUNT(*) FILTER (WHERE updated_at IS NULL)::bigint AS n_updated_at_null,
    COUNT(*) FILTER (WHERE updated_at::date > race_date)::bigint AS n_leak_rows,
    MAX((updated_at::date - race_date)) FILTER (WHERE updated_at::date > race_date) AS max_lag_days,
    ROUND(
        (COUNT(*) FILTER (WHERE updated_at::date > race_date)::numeric / NULLIF(COUNT(*), 0)::numeric) * 100.0,
        4
    ) AS leak_rate_pct
FROM base
GROUP BY target_column
ORDER BY target_column
"""

_SQL_AGG_LATEST = """
WITH latest AS (
    SELECT
        rcf.race_id,
        rcf.horse_number,
        rcf.target_column,
        rcf.updated_at,
        re.race_date,
        ROW_NUMBER() OVER (
            PARTITION BY rcf.race_id, rcf.horse_number, rcf.target_column
            ORDER BY rcf.updated_at DESC, rcf.id DESC
        ) AS rn
    FROM race_comments_features rcf
    JOIN race_entries re ON rcf.race_id = re.race_id AND rcf.horse_number = re.horse_number
    WHERE rcf.target_column IN ('kb_stable_comment', 'nk_stable_comment', 'kb_training_analysis')
      AND re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND (%s IS NULL OR re.race_date >= %s)
      AND (%s IS NULL OR re.race_date <= %s)
)
SELECT
    target_column,
    COUNT(*)::bigint AS n_latest_rows,
    COUNT(*) FILTER (WHERE updated_at IS NULL)::bigint AS n_latest_updated_at_null,
    COUNT(*) FILTER (WHERE updated_at::date > race_date)::bigint AS n_latest_leak_rows,
    MAX((updated_at::date - race_date)) FILTER (WHERE updated_at::date > race_date) AS max_latest_lag_days,
    ROUND(
        (
            COUNT(*) FILTER (WHERE updated_at::date > race_date)::numeric
            / NULLIF(COUNT(*), 0)::numeric
        ) * 100.0,
        4
    ) AS latest_leak_rate_pct
FROM latest
WHERE rn = 1
GROUP BY target_column
ORDER BY target_column
"""

_SQL_SAMPLES_LATEST = """
WITH latest AS (
    SELECT
        rcf.race_id,
        rcf.horse_number,
        rcf.target_column,
        rcf.updated_at,
        re.race_date,
        ROW_NUMBER() OVER (
            PARTITION BY rcf.race_id, rcf.horse_number, rcf.target_column
            ORDER BY rcf.updated_at DESC, rcf.id DESC
        ) AS rn
    FROM race_comments_features rcf
    JOIN race_entries re ON rcf.race_id = re.race_id AND rcf.horse_number = re.horse_number
    WHERE rcf.target_column IN ('kb_stable_comment', 'nk_stable_comment', 'kb_training_analysis')
      AND re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND (%s IS NULL OR re.race_date >= %s)
      AND (%s IS NULL OR re.race_date <= %s)
)
SELECT
    target_column,
    race_id,
    horse_number,
    race_date,
    updated_at,
    (updated_at::date - race_date) AS lag_days
FROM latest
WHERE rn = 1
  AND updated_at::date > race_date
ORDER BY lag_days DESC, updated_at DESC
LIMIT %s
"""


@dataclass
class AuditSummary:
    start_date: str | None
    end_date: str | None
    checked_at: str
    strict_pass: bool
    total_latest_rows: int
    total_latest_leak_rows: int
    max_latest_lag_days: int | None


def _read_sql(query: str, params: tuple[object, ...]) -> pd.DataFrame:
    with get_connection(statement_timeout_ms=300_000) as conn:
        return pd.read_sql(query, conn, params=params)


def run_audit(
    *,
    start_date: str | None,
    end_date: str | None,
    sample_limit: int,
    output_dir: Path,
) -> Path:
    """時点リーク監査を実行し、レポートを保存する."""
    output_dir.mkdir(parents=True, exist_ok=True)

    params_common: tuple[object, ...] = (start_date, start_date, end_date, end_date)
    agg_df = _read_sql(_SQL_AGG, params_common)
    latest_df = _read_sql(_SQL_AGG_LATEST, params_common)
    samples_df = _read_sql(_SQL_SAMPLES_LATEST, (*params_common, sample_limit))

    total_latest_rows = int(latest_df["n_latest_rows"].sum()) if not latest_df.empty else 0
    total_latest_leak_rows = int(latest_df["n_latest_leak_rows"].sum()) if not latest_df.empty else 0

    max_lag: int | None = None
    if not latest_df.empty and latest_df["max_latest_lag_days"].notna().any():
        max_lag = int(latest_df["max_latest_lag_days"].max())

    strict_pass = total_latest_leak_rows == 0
    checked_at = datetime.now().isoformat(timespec="seconds")

    summary = AuditSummary(
        start_date=start_date,
        end_date=end_date,
        checked_at=checked_at,
        strict_pass=strict_pass,
        total_latest_rows=total_latest_rows,
        total_latest_leak_rows=total_latest_leak_rows,
        max_latest_lag_days=max_lag,
    )

    summary_path = output_dir / "summary.json"
    agg_path = output_dir / "aggregate_all_rows.csv"
    latest_path = output_dir / "aggregate_latest_rows.csv"
    sample_path = output_dir / "latest_leak_samples.csv"
    report_path = output_dir / "report.md"

    summary_path.write_text(json.dumps(asdict(summary), ensure_ascii=False, indent=2), encoding="utf-8")
    agg_df.to_csv(agg_path, index=False)
    latest_df.to_csv(latest_path, index=False)
    samples_df.to_csv(sample_path, index=False)

    lines: list[str] = [
        "# テキスト時点リーク監査レポート",
        "",
        f"- 実行時刻: `{checked_at}`",
        f"- 対象期間: `{start_date or 'NULL'} ~ {end_date or 'NULL'}`",
        f"- strict_pass: `{strict_pass}`",
        f"- latest_leak_rows: `{total_latest_leak_rows}` / `{total_latest_rows}`",
        (f"- max_latest_lag_days: `{max_lag}`" if max_lag is not None else "- max_latest_lag_days: `N/A`"),
        "",
        "## 集計 (全行)",
        "",
        "| target_column | n_rows | n_updated_at_null | n_leak_rows | max_lag_days | leak_rate_pct |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for _, row in agg_df.iterrows():
        lines.append(
            "| "
            f"{row['target_column']} | {int(row['n_rows'])} | {int(row['n_updated_at_null'])} | "
            f"{int(row['n_leak_rows'])} | "
            f"{('N/A' if pd.isna(row['max_lag_days']) else int(row['max_lag_days']))} | "
            f"{('N/A' if pd.isna(row['leak_rate_pct']) else float(row['leak_rate_pct']))} |"
        )

    lines.extend(
        [
            "",
            "## 集計 (latest 行のみ)",
            "",
            (
                "| target_column | n_latest_rows | n_latest_updated_at_null | "
                "n_latest_leak_rows | max_latest_lag_days | latest_leak_rate_pct |"
            ),
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for _, row in latest_df.iterrows():
        lines.append(
            "| "
            f"{row['target_column']} | {int(row['n_latest_rows'])} | {int(row['n_latest_updated_at_null'])} | "
            f"{int(row['n_latest_leak_rows'])} | "
            f"{('N/A' if pd.isna(row['max_latest_lag_days']) else int(row['max_latest_lag_days']))} | "
            f"{('N/A' if pd.isna(row['latest_leak_rate_pct']) else float(row['latest_leak_rate_pct']))} |"
        )

    if samples_df.empty:
        lines.extend(["", "## latest リークサンプル", "", "- 該当なし"])
    else:
        lines.extend(
            [
                "",
                "## latest リークサンプル",
                "",
                "| target_column | race_id | horse_number | race_date | updated_at | lag_days |",
                "| --- | --- | ---: | --- | --- | ---: |",
            ]
        )
        for _, row in samples_df.iterrows():
            lines.append(
                "| "
                f"{row['target_column']} | {row['race_id']} | {int(row['horse_number'])} | "
                f"{row['race_date']} | {row['updated_at']} | {int(row['lag_days'])} |"
            )

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    logger.info(
        "テキスト時点リーク監査が完了",
        output_dir=str(output_dir),
        strict_pass=strict_pass,
        total_latest_rows=total_latest_rows,
        total_latest_leak_rows=total_latest_leak_rows,
        max_latest_lag_days=max_lag,
    )
    return output_dir


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="race_comments_features の時点リーク監査")
    parser.add_argument("--start-date", default=None, help="開始日(YYYY-MM-DD)")
    parser.add_argument("--end-date", default=None, help="終了日(YYYY-MM-DD)")
    parser.add_argument("--sample-limit", type=int, default=50, help="リークサンプル出力件数")
    parser.add_argument(
        "--output-dir",
        default="artifacts/analysis/text_leak_audit/latest",
        help="監査レポート出力ディレクトリ",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    run_audit(
        start_date=args.start_date,
        end_date=args.end_date,
        sample_limit=args.sample_limit,
        output_dir=Path(args.output_dir),
    )


if __name__ == "__main__":
    main()
