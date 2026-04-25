"""Decision v0 CSV に対するロジスティック学習スタブ (メトリクス JSON 出力)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from vanguard.analysis.decision_stub_train import train_decision_logistic_stub


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Decision v0 向けロジスティック学習スタブ")
    p.add_argument("--dataset-path", type=Path, required=True, help="build_decision_dataset の出力 CSV")
    p.add_argument(
        "--metrics-path",
        type=Path,
        default=None,
        help="メトリクス JSON の出力先 (省略時は標準出力)",
    )
    p.add_argument("--test-size", type=float, default=0.25, help="ホールドアウト比率")
    p.add_argument("--seed", type=int, default=42, help="乱数シード")
    p.add_argument("--min-rows", type=int, default=8, help="これ未満の行数は拒否")
    p.add_argument(
        "--split-mode",
        choices=("group_race_id", "stratified_row"),
        default="group_race_id",
        help="group_race_id: race_id 単位でホールドアウト (既定)。stratified_row: 行単位層化",
    )
    p.add_argument(
        "--feature-set",
        choices=("v0", "v0_1"),
        default="v0",
        help="v0: 従来7特徴。v0_1: log_odds_layer1_over_pre_race_db を追加 (対応する Decision CSV 必須)",
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if not args.dataset_path.is_file():
        sys.stderr.write(f"入力が見つからない: {args.dataset_path}\n")
        sys.exit(1)
    df = pd.read_csv(args.dataset_path)
    metrics = train_decision_logistic_stub(
        df,
        test_size=args.test_size,
        random_state=args.seed,
        min_rows=args.min_rows,
        split_mode=args.split_mode,
        feature_set=args.feature_set,
    )
    text = json.dumps(metrics, ensure_ascii=False, indent=2) + "\n"
    if args.metrics_path is not None:
        args.metrics_path.parent.mkdir(parents=True, exist_ok=True)
        args.metrics_path.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
