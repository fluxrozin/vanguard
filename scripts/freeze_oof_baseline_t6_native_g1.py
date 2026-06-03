"""Phase G G1-short: t6-native OOF baseline 凍結 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_MANIFEST_PATH,
    DEFAULT_T6_NATIVE_BASELINE_ROOT,
    freeze_t6_native_baseline_short,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase G G1-short t6-native OOF 凍結")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_T6_NATIVE_BASELINE_ROOT / "short")
    parser.add_argument("--manifest-path", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--min-t6-coverage", type=float, default=0.95)
    parser.add_argument(
        "--legacy-pred-path",
        type=Path,
        action="append",
        default=None,
        help="legacy pred ソース (複数指定可)。未指定時は既定3ファイル",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    paths = tuple(args.legacy_pred_path) if args.legacy_pred_path else None
    artifact = freeze_t6_native_baseline_short(
        legacy_pred_paths=paths,
        output_root=args.output_root,
        min_t6_coverage=args.min_t6_coverage,
        manifest_path=args.manifest_path,
    )
    print(f"wrote manifest {args.manifest_path}")  # noqa: T201
    for row in artifact["windows"]:
        print(f"{row['window_key']}: {row['output_path']} rows={row['rows']}")  # noqa: T201


if __name__ == "__main__":
    main()
