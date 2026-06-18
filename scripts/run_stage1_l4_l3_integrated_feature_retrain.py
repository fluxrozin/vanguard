#!/usr/bin/env python3
"""L4-L3-3 — 改善特徴セット統合 WF 再学習."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_l4_l3_feature_ablation import DEFAULT_L3_WORK_ROOT
from vanguard.analysis.stage1_l4_l3_integrated_feature_retrain import run_l4_l3_integrated_feature_retrain
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_TRAIN_CONFIG, DEFAULT_WORK_ROOT

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="L4-L3-3 — 統合特徴 WF 再学習")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_L3_WORK_ROOT)
    parser.add_argument("--baseline-config", type=Path, default=DEFAULT_TRAIN_CONFIG)
    parser.add_argument("--l4-wf-work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--skip-train", action="store_true")
    parser.add_argument("--plan-only", action="store_true", help="採否判定と TOML のみ (WF 学習しない)")
    args = parser.parse_args()
    artifact = run_l4_l3_integrated_feature_retrain(
        work_root=args.work_root,
        baseline_config=args.baseline_config,
        l4_wf_work_root=args.l4_wf_work_root,
        skip_train=args.skip_train,
        run_wf=not args.plan_only,
    )
    sys.stdout.write(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4-L3-3 統合再学習に失敗", error=str(exc))
        sys.exit(1)
