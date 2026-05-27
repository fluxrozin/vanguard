"""Decision 層の LightGBM 学習 CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from vanguard.analysis.decision_train import train_decision_lgbm


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Decision LightGBM 学習・評価")
    p.add_argument("--dataset-path", type=Path, required=True, help="Decision CSV パス")
    p.add_argument("--metrics-path", type=Path, default=None, help="メトリクス JSON 出力パス")
    p.add_argument("--model-output-path", type=Path, default=None, help="学習済みモデル pickle 出力パス")
    p.add_argument("--split-mode", default="group_race_id", choices=["group_race_id", "stratified_row"])
    p.add_argument("--test-size", type=float, default=0.25)
    p.add_argument("--random-state", type=int, default=42)
    p.add_argument(
        "--feature-set",
        choices=("v0", "v0_1", "v0_2", "v0_2_race_meta", "v0_2_pre_off", "v0_2_race_meta_pre_off"),
        default="v0",
        help="v0: 従来7特徴。v0_1: log_odds 追加。v0_2: Zone/signed KL 追加。v0_2_pre_off: Pre-Off 列追加",
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if not args.dataset_path.is_file():
        sys.stderr.write(f"入力が見つからない: {args.dataset_path}\n")
        sys.exit(1)
    if args.dataset_path.suffix.lower() == ".parquet":
        df = pd.read_parquet(args.dataset_path)
    else:
        df = pd.read_csv(args.dataset_path)
    result = train_decision_lgbm(
        df,
        test_size=args.test_size,
        random_state=args.random_state,
        split_mode=args.split_mode,
        model_output_path=args.model_output_path,
        feature_set=args.feature_set,
    )
    payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.metrics_path:
        args.metrics_path.parent.mkdir(parents=True, exist_ok=True)
        args.metrics_path.write_text(payload)
        sys.stderr.write(f"status={result['status']} -> {args.metrics_path}\n")
    else:
        sys.stdout.write(payload)


if __name__ == "__main__":
    main()
