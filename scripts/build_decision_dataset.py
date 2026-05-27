"""Decision 学習用データセット: v0 スキーマ JSON と ``predictions.csv`` からの CSV/Parquet 組み立て."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from vanguard.analysis.decision_contract import (
    decision_dataset_v0_1_column_order,
    decision_dataset_v0_2_column_order,
    decision_dataset_v0_2_pre_off_column_order,
    decision_dataset_v0_2_race_meta_column_order,
    decision_dataset_v0_2_race_meta_pre_off_column_order,
    decision_dataset_v0_column_order,
)
from vanguard.analysis.decision_dataset import (
    build_decision_dataset_from_predictions,
    load_pre_race_odds_snapshot_for_predictions,
)
from vanguard.analysis.decision_read_shadow import normalize_weekly_predictions_for_decision


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Decision データセット (v0 / v0.1 / v0.2)")
    p.add_argument(
        "--schema-only",
        action="store_true",
        help="列順の JSON を標準出力へ書いて終了する",
    )
    p.add_argument(
        "--predictions-path",
        type=Path,
        default=None,
        help="profitability_runner の predictions.csv",
    )
    p.add_argument(
        "--output-path",
        type=Path,
        default=None,
        help="出力 CSV または Parquet パス (.parquet 拡張子で形式判定)",
    )
    p.add_argument(
        "--odds-snapshot-id",
        default="predictions_csv_odds",
        help="DB 結合なし時の odds_snapshot_id 列の固定値",
    )
    p.add_argument(
        "--join-odds-snapshot",
        default=None,
        metavar="KEY",
        help="DB: race_entries.odds_anomaly のスナップショットキー (例 t6)。指定時は predictions に race_date が必要。"
        " 未指定で predictions に Phase A 同梱列 db_pre_race_odds 等がある場合は、DB を再照会せず同梱列を使う",
    )
    p.add_argument(
        "--db-statement-timeout-ms",
        type=int,
        default=None,
        help="DB クエリの statement_timeout_ms (任意)",
    )
    p.add_argument(
        "--no-predictions-odds-fallback",
        action="store_true",
        help="スナップショット結合時、欠損行を predictions.odds で埋めない",
    )
    p.add_argument(
        "--include-v0-1-extras",
        action="store_true",
        help="v0.1 列 (odds_layer1_backtest, log_odds_layer1_over_pre_race_db) を付与する",
    )
    p.add_argument(
        "--include-v0-2-extras",
        action="store_true",
        help="v0.2 列 (rank_ratio, zone_label, signed_kl 等) を付与する (v0.1 を内包)",
    )
    p.add_argument(
        "--include-race-meta",
        action="store_true",
        help="race-meta 列 (pace_scenario_prob_*, pace_controller_strength) を broadcast する",
    )
    p.add_argument(
        "--include-pre-off-extras",
        action="store_true",
        help="Pre-Off 列 (body_weight_today_z, odds_flow_signed) を付与する (v0.2 を内包)",
    )
    return p.parse_args()


def _write_dataset(df: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.suffix.lower() == ".parquet":
        df.to_parquet(output_path, index=False)
    else:
        df.to_csv(output_path, index=False)


def main() -> None:
    args = _parse_args()
    if args.schema_only:
        if args.predictions_path is not None or args.output_path is not None:
            sys.stderr.write("--schema-only は単独で指定すること。\n")
            sys.exit(2)
        payload = {
            "version": 0,
            "columns": decision_dataset_v0_column_order(),
            "v0_1": {"version": 0.1, "columns": decision_dataset_v0_1_column_order()},
            "v0_2": {"version": 0.2, "columns": decision_dataset_v0_2_column_order()},
            "v0_2_race_meta": {
                "version": "0.2+race_meta",
                "columns": decision_dataset_v0_2_race_meta_column_order(),
            },
            "v0_2_pre_off": {
                "version": "0.2+pre_off",
                "columns": decision_dataset_v0_2_pre_off_column_order(),
            },
            "v0_2_race_meta_pre_off": {
                "version": "0.2+race_meta+pre_off",
                "columns": decision_dataset_v0_2_race_meta_pre_off_column_order(),
            },
        }
        sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        return
    if args.predictions_path is None or args.output_path is None:
        sys.stderr.write("--predictions-path と --output-path を指定するか、--schema-only を使うこと。\n")
        sys.exit(2)
    if not args.predictions_path.is_file():
        sys.stderr.write(f"入力が見つからない: {args.predictions_path}\n")
        sys.exit(1)
    pred = pd.read_csv(args.predictions_path)
    pred = normalize_weekly_predictions_for_decision(pred)
    snap_df = None
    snap_label = "t6"
    if args.join_odds_snapshot:
        snap_df = load_pre_race_odds_snapshot_for_predictions(
            pred,
            snapshot_key=str(args.join_odds_snapshot),
            statement_timeout_ms=args.db_statement_timeout_ms,
        )
        snap_label = str(args.join_odds_snapshot)
    built = build_decision_dataset_from_predictions(
        pred,
        odds_snapshot_id=str(args.odds_snapshot_id),
        pre_race_odds_snapshot=snap_df,
        snapshot_label=snap_label,
        allow_predictions_odds_fallback=not args.no_predictions_odds_fallback,
        include_v0_1_extras=bool(args.include_v0_1_extras),
        include_v0_2_extras=bool(args.include_v0_2_extras),
        include_race_meta=bool(args.include_race_meta),
        include_pre_off_extras=bool(args.include_pre_off_extras),
    )
    _write_dataset(built, args.output_path)
    sys.stderr.write(f"rows={len(built)} cols={len(built.columns)} -> {args.output_path}\n")


if __name__ == "__main__":
    main()
