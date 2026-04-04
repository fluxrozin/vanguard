"""predictions.csv に出てくる race_id について、DB payouts から単レース決済補助 CSV を出力する.

既定では ``win`` / ``place`` 行を除外する (単勝・複勝は predictions の win_payout / place_payout に任せ、
二重計上を避ける)。``--include-win-place`` で全種別を出す。
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.single_race_backtest_settlement import normalize_horse_numbers_for_settlement_csv
from vanguard.repositories.payout_repository import PayoutRow, fetch_payouts_for_races

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="単レース決済用の連系払戻補助 CSV を DB から出力する")
    p.add_argument(
        "--predictions-path",
        required=True,
        type=Path,
        help="predictions.csv (race_id 列必須)",
    )
    p.add_argument(
        "--output-path",
        required=True,
        type=Path,
        help="出力 CSV: race_id,payout_type,horse_numbers,payout_amount",
    )
    p.add_argument(
        "--include-win-place",
        action="store_true",
        help="単勝・複勝行も含める (通常は不要。predictions 側と二重になるため)",
    )
    return p.parse_args()


def _unique_race_ids(predictions_path: Path) -> list[str]:
    df = pd.read_csv(predictions_path)
    if "race_id" not in df.columns:
        msg = f"predictions に race_id 列が必要である: {predictions_path}"
        raise ValueError(msg)
    df["race_id"] = df["race_id"].astype(str).str.strip()
    return sorted(df["race_id"].unique().tolist())


def _filter_rows(rows: list[PayoutRow], *, include_win_place: bool) -> list[PayoutRow]:
    if include_win_place:
        return rows
    skip = frozenset({"win", "place"})
    return [r for r in rows if (r["payout_type"] or "").strip().lower() not in skip]


def main() -> None:
    args = _parse_args()
    pred_path = Path(args.predictions_path)
    out_path = Path(args.output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    race_ids = _unique_race_ids(pred_path)
    logger.info("払戻一括取得を開始", predictions_path=str(pred_path), n_races=len(race_ids))
    raw_rows = fetch_payouts_for_races(race_ids)
    filtered = _filter_rows(raw_rows, include_win_place=bool(args.include_win_place))

    records = [
        {
            "race_id": row["race_id"],
            "payout_type": (row["payout_type"] or "").strip(),
            "horse_numbers": normalize_horse_numbers_for_settlement_csv(row["horse_numbers"]),
            "payout_amount": int(row["payout_amount"]),
        }
        for row in filtered
    ]
    out = pd.DataFrame.from_records(records)
    if not out.empty:
        out = out[out["horse_numbers"].astype(str).str.len() > 0]
    out.to_csv(out_path, index=False)
    logger.info(
        "補助払戻 CSV を出力",
        output_path=str(out_path),
        output_rows=len(out),
        db_rows_before_filter=len(raw_rows),
        include_win_place=bool(args.include_win_place),
    )


if __name__ == "__main__":
    main()
