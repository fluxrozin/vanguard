#!/usr/bin/env python3
"""L4-L3-1 — H1–H5 単列 ablation WF 再学習."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_l4_l3_feature_ablation import DEFAULT_L3_WORK_ROOT, H1_H5_IDS
from vanguard.analysis.stage1_l4_l3_h1_h5_ablation_retrain import (
    run_l4_l3_h1_h5_ablation_batch,
    run_l4_l3_hypothesis_ablation_retrain,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4-L3-1 — H1–H5 ablation WF 再学習")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_L3_WORK_ROOT)
    parser.add_argument(
        "--hypothesis",
        type=str,
        choices=H1_H5_IDS,
        help="単一仮説のみ実行 (省略時は H1–H5 順次)",
    )
    parser.add_argument("--skip-completed", action="store_true", default=True)
    parser.add_argument("--no-skip-completed", action="store_false", dest="skip_completed")
    parser.add_argument("--skip-train", action="store_true", help="学習済み models があるとき再開")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if args.hypothesis:
        artifact = run_l4_l3_hypothesis_ablation_retrain(
            hypothesis_id=args.hypothesis,
            skip_train=args.skip_train,
        )
    else:
        artifact = run_l4_l3_h1_h5_ablation_batch(
            work_root=args.work_root,
            skip_completed=args.skip_completed,
            skip_train=args.skip_train,
        )
    sys.stdout.write(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4-L3-1 ablation 再学習に失敗", error=str(exc))
        sys.exit(1)
