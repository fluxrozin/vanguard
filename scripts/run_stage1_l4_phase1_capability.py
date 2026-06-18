"""L4 Phase 1 能力検証 CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from vanguard.analysis.stage1_l4_phase1_capability import run_l4_phase1_capability


def main() -> None:
    parser = argparse.ArgumentParser(description="L4 Phase 1: L1-L4 能力層検証")
    parser.add_argument(
        "--rescore-path",
        type=Path,
        default=Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv"),
    )
    parser.add_argument(
        "--oof-path",
        type=Path,
        default=Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv"),
    )
    parser.add_argument(
        "--cache-root",
        type=Path,
        default=Path("artifacts/monitoring/stage1_deploy_remediation"),
    )
    parser.add_argument(
        "--layer1-config",
        type=Path,
        default=Path("configs/backtest/layer1_pure_wf_l1_1_i2_20260602.toml"),
    )
    parser.add_argument(
        "--json-path",
        type=Path,
        default=Path("artifacts/monitoring/stage1_l4_phase1/stage1_l4_phase1_capability_20260615.json"),
    )
    parser.add_argument(
        "--md-path",
        type=Path,
        default=Path("docs/analysis/evidence/stage1_l4_phase1_capability_20260615.md"),
    )
    args = parser.parse_args()
    artifact = run_l4_phase1_capability(
        rescore_path=args.rescore_path,
        oof_path=args.oof_path,
        cache_root=args.cache_root,
        layer1_config_path=args.layer1_config,
        json_path=args.json_path,
        md_path=args.md_path,
    )
    sys.stdout.write(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
