#!/usr/bin/env python3
"""L4-L3-4 — 統合 OOF deploy · 校正 · FPA 再監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_l4_l3_feature_ablation import DEFAULT_L3_WORK_ROOT
from vanguard.analysis.stage1_l4_l3_oof_fpa_audit import run_l4_l3_oof_fpa_audit_pipeline

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="L4-L3-4 — OOF/rescore/FPA 再監査")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_L3_WORK_ROOT)
    parser.add_argument("--skip-rescore", action="store_true")
    parser.add_argument("--no-resume", action="store_true", help="再スコアを先頭から")
    parser.add_argument("--skip-milp-cache", action="store_true")
    parser.add_argument("--skip-fpa-audit", action="store_true")
    args = parser.parse_args()
    artifact = run_l4_l3_oof_fpa_audit_pipeline(
        work_root=args.work_root,
        skip_rescore=args.skip_rescore,
        skip_milp_cache=args.skip_milp_cache,
        skip_fpa_audit=args.skip_fpa_audit,
        resume_rescore=not args.no_resume,
    )
    sys.stdout.write(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4-L3-4 パイプラインに失敗", error=str(exc))
        sys.exit(1)
