"""L4 Decision v0_2 パイロット CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from vanguard.analysis.stage1_l4_decision_pilot import run_l4_decision_pilot


def main() -> None:
    parser = argparse.ArgumentParser(description="L4 Decision v0_2 パイロット")
    parser.add_argument(
        "--oof-path",
        type=Path,
        default=Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv"),
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("artifacts/monitoring/stage1_l4_decision_pilot"),
    )
    args = parser.parse_args()
    artifact = run_l4_decision_pilot(
        oof_path=args.oof_path,
        output_root=args.output_root,
    )
    sys.stdout.write(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
