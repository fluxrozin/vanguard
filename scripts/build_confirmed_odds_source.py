"""週次用の確定オッズソースCSVを生成する."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import structlog

from vanguard.db.connection import get_connection

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="週次用の確定オッズソースCSVを生成する")
    parser.add_argument("--predictions-path", required=True, help="週限定 predictions CSV")
    parser.add_argument(
        "--base-confirmed-odds-source",
        default=None,
        help="既存確定オッズCSV (任意: 未指定時は predictions 側列のみで補完)",
    )
    parser.add_argument(
        "--fetch-from-db",
        action="store_true",
        help="指定時は race_entries(data_division='7') から odds を取得して補完する",
    )
    parser.add_argument("--output-path", required=True, help="出力CSV (race_id, horse_number, odds, odds_source)")
    return parser.parse_args()


def _key_normalize(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["race_id"] = out["race_id"].astype(str)
    out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce").astype("Int64")
    out = out.dropna(subset=["horse_number"]).copy()
    out["horse_number"] = out["horse_number"].astype(int)
    return out


def _load_base_from_db(pred: pd.DataFrame) -> pd.DataFrame:
    race_ids = sorted(pred["race_id"].astype(str).dropna().unique().tolist())
    if not race_ids:
        return pd.DataFrame(columns=["race_id", "horse_number", "odds"])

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
    base = _key_normalize(base)
    base["odds"] = pd.to_numeric(base["odds"], errors="coerce")
    return base.dropna(subset=["odds"]).drop_duplicates(["race_id", "horse_number"], keep="first")


def main() -> None:
    args = _parse_args()
    pred_path = Path(args.predictions_path)
    out_path = Path(args.output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    pred = _key_normalize(pd.read_csv(pred_path))
    if args.base_confirmed_odds_source:
        base_path = Path(args.base_confirmed_odds_source)
        base = _key_normalize(pd.read_csv(base_path))
        if "odds" not in base.columns:
            msg = "base-confirmed-odds-source に odds 列が存在しない"
            raise ValueError(msg)
        base = base[["race_id", "horse_number", "odds"]].copy()
        base["odds"] = pd.to_numeric(base["odds"], errors="coerce")
        base = base.dropna(subset=["odds"]).drop_duplicates(["race_id", "horse_number"], keep="first")
    elif bool(args.fetch_from_db):
        base = _load_base_from_db(pred)
    else:
        base = pd.DataFrame(columns=["race_id", "horse_number", "odds"])

    # 欠損補完の優先順: base.odds -> predictions.odds_confirmed -> predictions.odds_t30 -> predictions.odds
    pred_src = pred[["race_id", "horse_number"]].copy()
    pred_src["predictions.odds_confirmed"] = (
        pd.to_numeric(pred["odds_confirmed"], errors="coerce") if "odds_confirmed" in pred.columns else np.nan
    )
    pred_src["predictions.odds_t30"] = (
        pd.to_numeric(pred["odds_t30"], errors="coerce") if "odds_t30" in pred.columns else np.nan
    )
    pred_src["predictions.odds"] = pd.to_numeric(pred["odds"], errors="coerce") if "odds" in pred.columns else np.nan

    merged = pred_src.merge(base, on=["race_id", "horse_number"], how="left")
    base_odds = pd.to_numeric(merged["odds"], errors="coerce")
    confirmed_pred = pd.to_numeric(merged["predictions.odds_confirmed"], errors="coerce")
    t30_pred = pd.to_numeric(merged["predictions.odds_t30"], errors="coerce")
    odds_pred = pd.to_numeric(merged["predictions.odds"], errors="coerce")

    merged["odds_source"] = np.select(
        [
            base_odds.notna(),
            confirmed_pred.notna(),
            t30_pred.notna(),
            odds_pred.notna(),
        ],
        [
            "base.odds",
            "predictions.odds_confirmed",
            "predictions.odds_t30",
            "predictions.odds",
        ],
        default="missing",
    )
    merged["odds"] = base_odds.fillna(confirmed_pred).fillna(t30_pred).fillna(odds_pred)
    out = (
        merged[["race_id", "horse_number", "odds", "odds_source"]]
        .dropna(subset=["odds"])
        .drop_duplicates(
            ["race_id", "horse_number"],
            keep="first",
        )
    )
    out.to_csv(out_path, index=False)

    missing_after = int(len(pred_src) - len(out))
    logger.info(
        "週次確定オッズソース生成が完了",
        input_predictions_rows=len(pred),
        output_rows=len(out),
        missing_after=missing_after,
        output_path=str(out_path),
    )


if __name__ == "__main__":
    main()
