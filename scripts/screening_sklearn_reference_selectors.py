"""参照用: L1 ロジスティック・RFE(RF)・Permutation Importance による列ごとの補助スコア出力.

本番採否の拒否権には使わない。`race_date <= train_end_date` の行のみで学習し、
単列 ablation の優先度や証跡の裏取りに使う。

使用例:

    uv run python scripts/screening_sklearn_reference_selectors.py \\
      --start-date 2024-01-01 --end-date 2026-03-15 \\
      --train-end-date 2025-12-31 \\
      --output-dir artifacts/feature_exploration/sklearn_reference_selection
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.data_loader import build_backtest_dataframe
from vanguard.analysis.features import (
    build_features,
    compute_target_encoding,
    get_feature_columns,
    get_target_encoding_columns,
)
from vanguard.analysis.sklearn_reference_selection import compute_reference_selection_table

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="sklearn 参照選択子 (補助) による列投票 CSV 出力")
    p.add_argument("--start-date", default="2024-01-01")
    p.add_argument("--end-date", default="2026-03-15")
    p.add_argument(
        "--train-end-date",
        required=True,
        help="この日付以前の race_date の行のみで選択子を学習する (YYYY-MM-DD)",
    )
    p.add_argument("--output-dir", default="artifacts/feature_exploration/sklearn_reference_selection")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--l1-c", type=float, default=1.0)
    p.add_argument("--rfe-n-features", type=int, default=40)
    p.add_argument("--rf-n-estimators", type=int, default=200)
    p.add_argument(
        "--perm-n-repeats",
        type=int,
        default=10,
        help="Permutation Importance のシャッフル反復回数",
    )
    p.add_argument("--include-odds", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--tier2", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--include-mining", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--include-burden", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument(
        "--include-structured-comment",
        action=argparse.BooleanOptionalAction,
        default=False,
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")

    logger.info(
        "データロード",
        start_date=args.start_date,
        end_date=args.end_date,
        train_end_date=args.train_end_date,
    )
    base_df = build_backtest_dataframe(
        start_date=args.start_date,
        end_date=args.end_date,
        include_previous_features=True,
        include_optional_joins=True,
        include_discourse_features=True,
        include_structured_comment_features=bool(args.include_structured_comment),
        include_expanded_stats=True,
        include_bloodline_features=True,
        include_course_features=True,
        include_mining_predictions=bool(args.include_mining),
    )
    feat_df = build_features(base_df)
    train_end = pd.Timestamp(args.train_end_date)
    slice_df = feat_df[feat_df["race_date"] <= train_end].copy()
    if len(slice_df) < 500:
        msg = f"学習窓の行数が少なすぎる: n={len(slice_df)}"
        raise ValueError(msg)

    slice_df = compute_target_encoding(slice_df, slice_df, "target_win")

    base_names = get_feature_columns(
        include_odds=bool(args.include_odds),
        expanded=False,
        tier2=bool(args.tier2),
        include_structured_comment=bool(args.include_structured_comment),
        include_structured_comment_split=False,
        include_mining=bool(args.include_mining),
        include_burden=bool(args.include_burden),
        include_cross=False,
        include_sire_stats=False,
        include_synthetic=False,
    )
    te_names = get_target_encoding_columns(expanded=False)
    want = [c for c in base_names + te_names if c in slice_df.columns]
    if not want:
        msg = "利用可能な特徴量列がない"
        raise ValueError(msg)

    sub = slice_df[[*want, "target_win"]].dropna(subset=["target_win"])
    x_matrix = sub[want].to_numpy(dtype=np.float64, copy=True)
    y = sub["target_win"].to_numpy(dtype=np.int32, copy=True)

    table = compute_reference_selection_table(
        x_matrix,
        y,
        want,
        seed=int(args.seed),
        l1_c=float(args.l1_c),
        rfe_n_features=int(args.rfe_n_features),
        rf_n_estimators=int(args.rf_n_estimators),
        perm_n_repeats=int(args.perm_n_repeats),
    )
    table = table.sort_values(["vote_count", "feature_name"], ascending=[False, True])

    csv_path = out_dir / f"sklearn_reference_selection_{ts}.csv"
    json_path = out_dir / f"sklearn_reference_selection_{ts}.json"
    table.to_csv(csv_path, index=False)

    meta = {
        "generated_at": ts,
        "start_date": args.start_date,
        "end_date": args.end_date,
        "train_end_date": args.train_end_date,
        "n_rows_fit": len(sub),
        "n_features": len(want),
        "seed": int(args.seed),
        "l1_c": float(args.l1_c),
        "rfe_n_features": int(args.rfe_n_features),
        "rf_n_estimators": int(args.rf_n_estimators),
        "perm_n_repeats": int(args.perm_n_repeats),
        "purpose": "補助参照のみ (採否の拒否権に使用しない)",
        "csv_path": str(csv_path),
    }
    json_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info("出力完了", csv=str(csv_path), n_features=len(want), n_rows=len(sub))


if __name__ == "__main__":
    main()
