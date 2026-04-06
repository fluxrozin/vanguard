"""バックテスト実行前のデータ準備状態を検証する."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.pandas_datetime import as_python_date
from vanguard.db.connection import get_connection

logger = structlog.get_logger()

DEFAULT_REQUIRED_COLUMNS = (
    "race_id",
    "horse_number",
    "race_date",
    "target_return",
    "is_profitable_bet",
    "odds_t30",
    "pred_proba",
    "base_ev",
)


@dataclass(frozen=True)
class ReadinessConfig:
    start_date: date
    end_date: date
    max_null_rate: float
    required_columns: tuple[str, ...]
    snapshot_key: str
    check_odds_anomaly_db: bool


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="バックテスト前のデータ準備状態を検証する")
    parser.add_argument(
        "--dataset-path",
        default="artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv",
        help="検証対象メタデータセット CSV",
    )
    parser.add_argument("--start-date", default="2025-01-01", help="検証期間開始日 (YYYY-MM-DD)")
    parser.add_argument("--end-date", default="2025-12-31", help="検証期間終了日 (YYYY-MM-DD)")
    parser.add_argument(
        "--required-columns",
        default=",".join(DEFAULT_REQUIRED_COLUMNS),
        help="必須カラムのカンマ区切り",
    )
    parser.add_argument(
        "--max-null-rate",
        type=float,
        default=0.05,
        help="必須カラムの許容欠損率",
    )
    parser.add_argument(
        "--snapshot-key",
        default="t6",
        help="odds_anomaly snapshots の確認キー",
    )
    parser.add_argument(
        "--skip-odds-anomaly-db-check",
        action="store_true",
        help="指定時は DB 上の odds_anomaly 充足確認をスキップする",
    )
    parser.add_argument(
        "--min-week-snapshot-cov",
        type=float,
        default=0.95,
        help=(
            "odds_anomaly 週次レポート用: この週次 snapshot 充足率以上を「安定充足」とみなし、"
            "first_week_label_snapshot_cov_ge_threshold を求める (0〜1)"
        ),
    )
    parser.add_argument(
        "--output-json",
        default=None,
        help="検証結果JSONの出力先(任意)",
    )
    return parser.parse_args()


def _parse_required_columns(raw: str) -> tuple[str, ...]:
    cols = tuple(x.strip() for x in raw.split(",") if x.strip())
    if not cols:
        msg = "required_columns が空である"
        raise ValueError(msg)
    return cols


def _parse_date(raw: str) -> date:
    return as_python_date(raw)


def _odds_anomaly_onset_from_weekly_df(
    df: pd.DataFrame,
    *,
    min_snapshot_cov: float,
) -> dict[str, object]:
    """週次の odds_anomaly 集計から、スナップショット開始週と充足が安定した週を求める.

    ``week_label`` は表示用でありソートに使わない。``iso_year`` / ``iso_week`` で時系列順とする。
    """
    if df.empty:
        return {
            "first_week_label_any_snapshot": None,
            "first_week_label_snapshot_cov_ge_threshold": None,
            "last_week_label_any_snapshot": None,
            "min_snapshot_cov_threshold": float(min_snapshot_cov),
        }
    sorted_df = df.sort_values(by=["iso_year", "iso_week"], kind="mergesort")
    any_rows = sorted_df[sorted_df["snapshot_filled"] > 0]
    first_week_any = str(any_rows.iloc[0]["week_label"]) if not any_rows.empty else None
    last_week_any = str(any_rows.iloc[-1]["week_label"]) if not any_rows.empty else None

    ge_rows = sorted_df[sorted_df["snapshot_cov"] + 1e-12 >= float(min_snapshot_cov)]
    first_week_ge = str(ge_rows.iloc[0]["week_label"]) if not ge_rows.empty else None

    return {
        "first_week_label_any_snapshot": first_week_any,
        "first_week_label_snapshot_cov_ge_threshold": first_week_ge,
        "last_week_label_any_snapshot": last_week_any,
        "min_snapshot_cov_threshold": float(min_snapshot_cov),
    }


def _to_float(value: object, *, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default
    return default


def _build_expected_weeks(start_date: date, end_date: date) -> set[str]:
    weeks: set[str] = set()
    restrict_single_year = start_date.year == end_date.year
    cur = start_date
    while cur <= end_date:
        iso_year, iso_week, _ = cur.isocalendar()
        if restrict_single_year and iso_year != start_date.year:
            cur += timedelta(days=1)
            continue
        weeks.add(f"{iso_year}w{iso_week:02d}")
        cur += timedelta(days=1)
    return weeks


def _query_odds_anomaly_coverage(
    *,
    start_date: date,
    end_date: date,
    snapshot_key: str,
    min_week_snapshot_cov: float,
) -> dict[str, object]:
    sql = """
SELECT
  EXTRACT(ISOYEAR FROM re.race_date)::int AS iso_year,
  EXTRACT(WEEK FROM re.race_date)::int AS iso_week,
  COUNT(*) AS total_rows,
  SUM(
    CASE WHEN re.odds_anomaly IS NOT NULL AND re.odds_anomaly::text <> '{}' THEN 1 ELSE 0 END
  ) AS odds_anomaly_filled,
  SUM(
    CASE
      WHEN re.odds_anomaly IS NOT NULL
       AND re.odds_anomaly::text <> '{}'
       AND re.odds_anomaly->'snapshots' ? %s
       AND (re.odds_anomaly->'snapshots'->>%s) IS NOT NULL
       AND (re.odds_anomaly->'snapshots'->>%s)::float > 0
      THEN 1 ELSE 0
    END
  ) AS snapshot_filled
FROM race_entries re
WHERE re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND re.race_date >= %s
  AND re.race_date <= %s
GROUP BY 1, 2
ORDER BY 1, 2
"""
    with get_connection() as conn:
        df = pd.read_sql_query(
            sql,
            conn,
            params=[snapshot_key, snapshot_key, snapshot_key, start_date.isoformat(), end_date.isoformat()],
        )

    if df.empty:
        return {
            "available": False,
            "rows": 0,
            **_odds_anomaly_onset_from_weekly_df(df, min_snapshot_cov=min_week_snapshot_cov),
        }

    for col in ("total_rows", "odds_anomaly_filled", "snapshot_filled"):
        df[col] = df[col].astype(int)
    df["week_label"] = (
        df["iso_year"].astype(int).astype(str) + "w" + df["iso_week"].astype(int).map(lambda x: f"{x:02d}")
    )
    df["odds_anomaly_cov"] = (df["odds_anomaly_filled"] / df["total_rows"]).round(4)
    df["snapshot_cov"] = (df["snapshot_filled"] / df["total_rows"]).round(4)

    min_odds_cov = float(df["odds_anomaly_cov"].min())
    min_snapshot_cov = float(df["snapshot_cov"].min())
    onset = _odds_anomaly_onset_from_weekly_df(df, min_snapshot_cov=min_week_snapshot_cov)
    last_week_any = onset["last_week_label_any_snapshot"]
    # 後方互換: 従来キーは「最終的にスナップショットが存在する週」(時系列の最後)
    max_week_any_snapshot = last_week_any

    return {
        "available": True,
        "rows": len(df),
        "min_odds_anomaly_cov": min_odds_cov,
        "min_snapshot_cov": min_snapshot_cov,
        "max_week_any_snapshot": max_week_any_snapshot,
        **onset,
    }


def main() -> None:
    args = _parse_args()
    min_week_cov = float(args.min_week_snapshot_cov)
    if not 0.0 <= min_week_cov <= 1.0:
        msg = "min-week-snapshot-cov は 0.0 以上 1.0 以下である必要がある"
        raise ValueError(msg)

    cfg = ReadinessConfig(
        start_date=_parse_date(args.start_date),
        end_date=_parse_date(args.end_date),
        max_null_rate=float(args.max_null_rate),
        required_columns=_parse_required_columns(args.required_columns),
        snapshot_key=str(args.snapshot_key),
        check_odds_anomaly_db=not bool(args.skip_odds_anomaly_db_check),
    )
    if cfg.start_date > cfg.end_date:
        msg = "start_date は end_date 以下である必要がある"
        raise ValueError(msg)

    dataset_path = Path(args.dataset_path)
    if not dataset_path.exists():
        msg = f"dataset が存在しない: {dataset_path}"
        raise FileNotFoundError(msg)

    df = pd.read_csv(dataset_path)
    missing_columns = [col for col in cfg.required_columns if col not in df.columns]
    if missing_columns:
        msg = f"必須カラム不足: {missing_columns}"
        raise RuntimeError(msg)

    df["race_date"] = pd.to_datetime(df["race_date"], errors="coerce")
    scoped = df[
        (df["race_date"] >= pd.Timestamp(cfg.start_date)) & (df["race_date"] <= pd.Timestamp(cfg.end_date))
    ].copy()
    if scoped.empty:
        msg = "対象期間のデータが存在しない"
        raise RuntimeError(msg)

    scoped["week_label"] = (
        scoped["race_date"].dt.isocalendar().year.astype(str)
        + "w"
        + scoped["race_date"].dt.isocalendar().week.map(lambda x: f"{int(x):02d}")
    )
    week_counts = scoped.groupby("week_label", as_index=False).size().rename(columns={"size": "rows"})

    expected_weeks = _build_expected_weeks(cfg.start_date, cfg.end_date)
    observed_weeks = set(week_counts["week_label"].tolist())
    missing_weeks = sorted(expected_weeks - observed_weeks)

    null_rates = {}
    failed_null_columns: list[str] = []
    for col in cfg.required_columns:
        rate = float(scoped[col].isna().mean())
        null_rates[col] = rate
        if rate > cfg.max_null_rate:
            failed_null_columns.append(col)

    odds_anomaly_report: dict[str, object] = {"available": False, "skipped": True}
    if cfg.check_odds_anomaly_db:
        odds_anomaly_report = _query_odds_anomaly_coverage(
            start_date=cfg.start_date,
            end_date=cfg.end_date,
            snapshot_key=cfg.snapshot_key,
            min_week_snapshot_cov=min_week_cov,
        )
        odds_anomaly_report["skipped"] = False

    report = {
        "dataset_path": str(dataset_path),
        "start_date": cfg.start_date.isoformat(),
        "end_date": cfg.end_date.isoformat(),
        "rows_scoped": len(scoped),
        "weeks_observed": len(observed_weeks),
        "weeks_missing": missing_weeks,
        "required_columns": list(cfg.required_columns),
        "null_rates": null_rates,
        "max_null_rate": cfg.max_null_rate,
        "failed_null_columns": failed_null_columns,
        "odds_anomaly_db": odds_anomaly_report,
    }

    logger.info("バックテストデータ準備チェック結果", report=report)

    if args.output_json:
        out = Path(args.output_json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info("バックテストデータ準備チェックJSONを出力", output_path=str(out))

    if failed_null_columns:
        msg = f"必須カラム欠損率が閾値超過: {failed_null_columns}"
        raise RuntimeError(msg)
    if cfg.check_odds_anomaly_db and bool(odds_anomaly_report.get("available")):
        min_cov = _to_float(odds_anomaly_report.get("min_snapshot_cov", 0.0))
        if min_cov <= 0.0:
            msg = f"odds_anomaly snapshots.{cfg.snapshot_key} の充足が確認できない"
            raise RuntimeError(msg)


if __name__ == "__main__":
    main()
