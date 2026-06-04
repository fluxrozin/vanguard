"""Phase Q3: L3-L4 執行層バッチ (pro_quint · c8 OOF)."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.phase_q3_execution_layer import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_q3_execution_batch,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase Q3 L3-L4 執行層中間 BT")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_q3_execution_batch(json_path=args.json_path, md_path=args.md_path)
    cmp = artifact.get("comparison") or {}
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"Q3 standard ROI={cmp.get('q3_standard_roi')} delta={cmp.get('delta_standard_roi_pct')}")  # noqa: T201


if __name__ == "__main__":
    main()
