#!/usr/bin/env python3
"""L4-L3-1 — H1–H5 単列特徴量 ablation inventory."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from vanguard.analysis.stage1_l4_l3_feature_ablation import (
    DEFAULT_L3_WORK_ROOT,
    DEFAULT_L4_WF_TRAIN_CONFIG,
    build_l4_l3_paths,
    run_l4_l3_feature_ablation_inventory,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="L4-L3-1 — H1–H5 特徴量 ablation inventory")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_L3_WORK_ROOT)
    parser.add_argument("--baseline-config", type=Path, default=DEFAULT_L4_WF_TRAIN_CONFIG)
    parser.add_argument("--skip-write-configs", action="store_true")
    args = parser.parse_args()
    paths = build_l4_l3_paths(work_root=args.work_root, baseline_config=args.baseline_config)
    artifact = run_l4_l3_feature_ablation_inventory(
        lane_paths=paths,
        write_configs=not args.skip_write_configs,
    )
    sys.stdout.write(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
