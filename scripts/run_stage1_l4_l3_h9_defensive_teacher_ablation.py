#!/usr/bin/env python3
"""L4-L3-2 — H9 別券種専用教師 ablation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_l4_l3_feature_ablation import DEFAULT_L3_WORK_ROOT
from vanguard.analysis.stage1_l4_l3_h9_defensive_teacher_ablation import run_l4_l3_h9_defensive_teacher_ablation
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_TRAIN_CONFIG

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="L4-L3-2 — H9 別券種専用教師 ablation")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_L3_WORK_ROOT)
    parser.add_argument("--baseline-config", type=Path, default=DEFAULT_TRAIN_CONFIG)
    parser.add_argument("--skip-train", action="store_true")
    args = parser.parse_args()
    artifact = run_l4_l3_h9_defensive_teacher_ablation(
        work_root=args.work_root,
        baseline_config=args.baseline_config,
        skip_train=args.skip_train,
    )
    sys.stdout.write(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4-L3-2 H9 ablation に失敗", error=str(exc))
        sys.exit(1)
