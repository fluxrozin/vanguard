#!/usr/bin/env python3
"""PG-5: shadow pilot 封印窓 · DSR/PBSR 評価."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import DEFAULT_JOINT_GATES_TRIAL_NUMBER
from vanguard.analysis.stage1_deploy_pg5_sealed_dsr_pbsr import (
    DEFAULT_COMBINED_CACHE_ROOT,
    DEFAULT_JOINT_GATES_OPTUNA_JSON,
    DEFAULT_MANIFEST_PATH,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_PG9_CACHE_ROOT,
    DEFAULT_PG9_OPTUNA_JSON,
    DEFAULT_PG9_TRIAL_NUMBER,
    run_stage1_deploy_pg5_evaluation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PG-5 shadow pilot 封印窓 · DSR/PBSR")
    parser.add_argument("--manifest-path", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--pg9-cache-root", type=Path, default=DEFAULT_PG9_CACHE_ROOT)
    parser.add_argument("--combined-cache-root", type=Path, default=DEFAULT_COMBINED_CACHE_ROOT)
    parser.add_argument("--pg9-optuna-json", type=Path, default=DEFAULT_PG9_OPTUNA_JSON)
    parser.add_argument("--pg9-trial", type=int, default=DEFAULT_PG9_TRIAL_NUMBER)
    parser.add_argument("--joint-gates-json", type=Path, default=DEFAULT_JOINT_GATES_OPTUNA_JSON)
    parser.add_argument("--joint-gates-trial", type=int, default=DEFAULT_JOINT_GATES_TRIAL_NUMBER)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--evidence-md", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    result = run_stage1_deploy_pg5_evaluation(
        manifest_path=args.manifest_path,
        pg9_cache_root=args.pg9_cache_root,
        combined_cache_root=args.combined_cache_root,
        pg9_optuna_json=args.pg9_optuna_json,
        pg9_trial_number=int(args.pg9_trial),
        joint_gates_json=args.joint_gates_json,
        joint_gates_trial=int(args.joint_gates_trial),
        output_root=args.output_root,
        evidence_md_path=args.evidence_md,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("PG-5 評価に失敗", error=str(exc))
        sys.exit(1)
