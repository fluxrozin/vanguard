"""Layer1 ``predictions.csv`` に ``decision_score`` を付与 (Shadow 用)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from vanguard.analysis.decision_scorer import score_predictions


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="学習済み Decision モデルで predictions 行に decision_score を付与")
    p.add_argument(
        "--predictions-path",
        type=Path,
        required=True,
        help="Stage1 predictions.csv (pred_proba, odds 必須。同梱 db_* があると特徴に反映)",
    )
    p.add_argument(
        "--model-path",
        type=Path,
        required=True,
        help="train_decision_lgbm 等の pickle",
    )
    p.add_argument(
        "--output-path",
        type=Path,
        required=True,
        help="スコア付き CSV 出力",
    )
    p.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="decision_recommend の BET 閾値",
    )
    p.add_argument(
        "--feature-set",
        choices=(
            "auto",
            "v0",
            "v0_1",
            "v0_2",
            "v0_2_race_meta",
            "v0_2_pre_off",
            "v0_2_race_meta_pre_off",
        ),
        default="auto",
        help="auto: 学習済みの特徴数から推測。明示指定で上書き",
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if not args.predictions_path.is_file():
        sys.stderr.write(f"見つかりない: {args.predictions_path}\n")
        sys.exit(1)
    if not args.model_path.is_file():
        sys.stderr.write(f"見つかりない: {args.model_path}\n")
        sys.exit(1)
    pred = pd.read_csv(args.predictions_path)
    feature_set: str | None = None if args.feature_set == "auto" else str(args.feature_set)
    scored = score_predictions(
        pred,
        args.model_path,
        threshold=args.threshold,
        feature_set=feature_set,
    )
    args.output_path.parent.mkdir(parents=True, exist_ok=True)
    scored.to_csv(args.output_path, index=False)
    n = len(scored)
    sys.stderr.write(f"rows={n} -> {args.output_path}\n")


if __name__ == "__main__":
    main()
