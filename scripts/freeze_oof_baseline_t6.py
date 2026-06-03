"""Phase E1: t6 ベース OOF baseline を再凍結する CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.oof_baseline_t6 import DEFAULT_T6_BASELINE_ROOT, freeze_t6_baseline_windows
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS

DEFAULT_LEGACY_WINDOWS = DEFAULT_OOF_WINDOWS


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="t6 ベース OOF baseline 再凍結 (Phase E1)")
    parser.add_argument(
        "--legacy-2023",
        type=Path,
        default=DEFAULT_LEGACY_WINDOWS["2023_2024"],
        help="2023_2024 レガシー OOF 入力",
    )
    parser.add_argument(
        "--legacy-2024",
        type=Path,
        default=DEFAULT_LEGACY_WINDOWS["2024_2025"],
        help="2024_2025 レガシー OOF 入力",
    )
    parser.add_argument("--output-root", type=Path, default=DEFAULT_T6_BASELINE_ROOT)
    parser.add_argument("--snapshot-key", type=str, default="t6")
    parser.add_argument("--min-t6-coverage", type=float, default=0.95)
    parser.add_argument(
        "--manifest-path",
        type=Path,
        default=DEFAULT_T6_BASELINE_ROOT / "baseline_t6_metrics.json",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = freeze_t6_baseline_windows(
        window_to_source={
            "2023_2024": args.legacy_2023,
            "2024_2025": args.legacy_2024,
        },
        output_root=args.output_root,
        snapshot_key=args.snapshot_key,
        min_t6_coverage=args.min_t6_coverage,
        manifest_path=args.manifest_path,
    )
    print(f"wrote manifest {args.manifest_path}")  # noqa: T201
    for label, detail in artifact["windows"].items():
        row = as_dict(detail)
        print(f"{label}: {row.get('output_path')}")  # noqa: T201


if __name__ == "__main__":
    main()
