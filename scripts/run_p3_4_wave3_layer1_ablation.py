#!/usr/bin/env python3
"""P3-4 第3波 Phase 2 — Layer1 pure shadow WF ablation バッチ."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.p3_4_wave3_layer1_ablation import (
    DEFAULT_BASELINE_CONFIG,
    DEFAULT_WORK_ROOT,
    WAVE3_CANDIDATES,
    build_wave3_inventory,
    run_wave3_ablation_batch,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P3-4 Wave3 Layer1 ablation バッチ")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--baseline-config", type=Path, default=DEFAULT_BASELINE_CONFIG)
    parser.add_argument("--output-root", type=Path, default=Path("artifacts/backtest"))
    parser.add_argument(
        "--inventory-only",
        action="store_true",
        help="候補 TOML と manifest のみ生成 (BT しない)",
    )
    parser.add_argument("--skip-baseline", action="store_true", help="baseline を再実行せず最新 run を再利用")
    parser.add_argument("--no-skip-completed", action="store_false", dest="skip_completed", default=True)
    parser.add_argument(
        "--candidate",
        action="append",
        choices=[c.candidate_id for c in WAVE3_CANDIDATES],
        help="単一候補のみ実行 (省略時は W3-C1〜C5)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if args.inventory_only:
        artifact = build_wave3_inventory(
            work_root=args.work_root,
            baseline_config=args.baseline_config,
        )
    else:
        candidate_ids = tuple(args.candidate) if args.candidate else None
        artifact = run_wave3_ablation_batch(
            work_root=args.work_root,
            baseline_config=args.baseline_config,
            output_root=args.output_root,
            skip_baseline=args.skip_baseline,
            skip_completed=args.skip_completed,
            candidate_ids=candidate_ids,
        )
    sys.stdout.write(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
