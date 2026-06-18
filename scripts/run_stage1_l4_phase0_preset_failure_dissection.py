"""L4 Phase 0 — 3 枠失敗分解 CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from vanguard.analysis.stage1_l4_phase0_preset_failure_dissection import run_l4_phase0_preset_failure_dissection


def main() -> None:
    parser = argparse.ArgumentParser(description="L4 Phase 0: FPA009 3 枠失敗分解")
    parser.add_argument(
        "--cache-root",
        type=Path,
        default=Path("artifacts/monitoring/stage1_deploy_remediation"),
    )
    parser.add_argument(
        "--json-path",
        type=Path,
        default=Path("artifacts/monitoring/stage1_l4_phase0/stage1_l4_phase0_preset_failure_dissection_20260615.json"),
    )
    parser.add_argument(
        "--md-path",
        type=Path,
        default=Path("docs/analysis/evidence/stage1_l4_phase0_preset_failure_dissection_20260615.md"),
    )
    args = parser.parse_args()
    artifact = run_l4_phase0_preset_failure_dissection(
        cache_root=args.cache_root,
        json_path=args.json_path,
        md_path=args.md_path,
    )
    sys.stdout.write(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
