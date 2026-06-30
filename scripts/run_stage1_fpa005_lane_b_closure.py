"""FPA005 レーン B（監査レポート完走）判定を実行する."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_fpa005_lane_b_closure import export_lane_b_closure

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FPA005 レーン B 完走判定 · JSON 出力")
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/monitoring/stage1_fpa005_lane_b/stage1_fpa005_lane_b_closure.json"),
    )
    parser.add_argument(
        "--artifact-json",
        type=Path,
        default=Path("docs/review/20260625_u4_plus_trial_presets_performance_audit_fpa005/artifact.json"),
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    out = export_lane_b_closure(
        output_json=args.output_json,
        artifact_path=args.artifact_json,
    )
    print(f"wrote {out}")  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, KeyError) as exc:
        logger.error("レーン B 完走判定に失敗", error=str(exc))
        sys.exit(1)
