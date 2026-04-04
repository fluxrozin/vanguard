"""predictions.csv の各行に対応する確定オッズを DB から一括エクスポートする.

`race_entries.data_division = '7'` (確定寄り) の odds のみを用いる。
`--strict` 時は predictions 上のキーがすべて DB に存在し odds>0 であることを検証する。
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import structlog

from vanguard.db.connection import get_connection

logger = structlog.get_logger()

_CHUNK = 2000


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="predictions キー単位で確定オッズ CSV を DB から出力する")
    p.add_argument(
        "--predictions-path",
        required=True,
        type=Path,
        help="predictions.csv (race_id, horse_number 必須)",
    )
    p.add_argument(
        "--output-path",
        required=True,
        type=Path,
        help="出力 CSV: race_id, horse_number, odds, odds_source",
    )
    p.add_argument(
        "--strict",
        action="store_true",
        help="predictions の全キーが DB に存在することを必須とする",
    )
    return p.parse_args()


def _normalize_keys(df: pd.DataFrame) -> pd.DataFrame:
    out = df[["race_id", "horse_number"]].copy()
    out["race_id"] = out["race_id"].astype(str)
    out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce").astype("Int64")
    out = out.dropna(subset=["horse_number"]).copy()
    out["horse_number"] = out["horse_number"].astype(int)
    return out.drop_duplicates()


def _fetch_div7_odds(*, race_ids: list[str]) -> pd.DataFrame:
    sql = """
SELECT
    race_id,
    horse_number,
    odds
FROM race_entries
WHERE data_division = '7'
  AND is_cancelled = false
  AND exception_cd = '0'
  AND odds > 0
  AND race_id = ANY(%s)
"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql, (race_ids,))
        rows = cur.fetchall()
        columns = [desc[0] for desc in cur.description] if cur.description is not None else []
    base = pd.DataFrame(rows, columns=columns)
    if base.empty:
        return pd.DataFrame(columns=["race_id", "horse_number", "odds"])
    base["race_id"] = base["race_id"].astype(str)
    base["horse_number"] = pd.to_numeric(base["horse_number"], errors="coerce").astype("Int64")
    base = base.dropna(subset=["horse_number"]).copy()
    base["horse_number"] = base["horse_number"].astype(int)
    base["odds"] = pd.to_numeric(base["odds"], errors="coerce")
    return base.dropna(subset=["odds"]).drop_duplicates(["race_id", "horse_number"], keep="first")


def main() -> None:
    args = _parse_args()
    pred_path = Path(args.predictions_path)
    out_path = Path(args.output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    pred = pd.read_csv(pred_path)
    if "race_id" not in pred.columns or "horse_number" not in pred.columns:
        msg = "predictions に race_id / horse_number が必要である"
        raise ValueError(msg)
    keys = _normalize_keys(pred)
    race_ids = sorted(keys["race_id"].unique().tolist())
    logger.info("確定オッズ取得を開始", n_keys=len(keys), n_races=len(race_ids))

    chunks: list[pd.DataFrame] = []
    for i in range(0, len(race_ids), _CHUNK):
        part = race_ids[i : i + _CHUNK]
        chunks.append(_fetch_div7_odds(race_ids=part))
    empty_cols = ["race_id", "horse_number", "odds"]
    db_all = pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame(columns=empty_cols)
    db_all = db_all.drop_duplicates(["race_id", "horse_number"], keep="first")

    merged = keys.merge(db_all, on=["race_id", "horse_number"], how="left")
    missing_n = int(merged["odds"].isna().sum())
    if bool(args.strict) and missing_n > 0:
        sample = merged.loc[merged["odds"].isna(), ["race_id", "horse_number"]].head(10)
        msg = f"strict: DB に存在しない predictions キーが {missing_n} 件ある: sample=\n{sample}"
        raise ValueError(msg)

    out = merged.dropna(subset=["odds"]).copy()
    out["odds_source"] = "race_entries.data_division_7"
    out = out[["race_id", "horse_number", "odds", "odds_source"]]
    out.to_csv(out_path, index=False)
    logger.info(
        "確定オッズ CSV を出力",
        output_path=str(out_path),
        output_rows=len(out),
        predictions_keys=len(keys),
        missing_keys=missing_n,
        strict=bool(args.strict),
    )


if __name__ == "__main__":
    main()
