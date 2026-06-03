"""Phase I1b: legacy_odds 同一 t6-native eval 窓 Layer1 WF OOF 凍結 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_BACKTEST_ROOT,
    DEFAULT_MANIFEST_PATH_LEGACY_ODDS,
    DEFAULT_T6_NATIVE_BASELINE_ROOT,
    DEFAULT_T6_NATIVE_LEGACY_ODDS_WF_CONFIGS,
    freeze_t6_native_baseline_legacy_odds,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Phase I1b legacy_odds 同一窓 WF + t6 契約 OOF 凍結",
    )
    parser.add_argument("--output-root", type=Path, default=DEFAULT_T6_NATIVE_BASELINE_ROOT / "legacy_odds")
    parser.add_argument("--backtest-root", type=Path, default=DEFAULT_BACKTEST_ROOT)
    parser.add_argument("--manifest-path", type=Path, default=DEFAULT_MANIFEST_PATH_LEGACY_ODDS)
    parser.add_argument("--min-t6-coverage", type=float, default=0.95)
    parser.add_argument("--force-wf-rerun", action="store_true", help="既存 WF run を無視して再実行")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = freeze_t6_native_baseline_legacy_odds(
        output_root=args.output_root,
        backtest_root=args.backtest_root,
        force_wf_rerun=args.force_wf_rerun,
        min_t6_coverage=args.min_t6_coverage,
        manifest_path=args.manifest_path,
    )
    print(f"wrote manifest {args.manifest_path}")  # noqa: T201
    for row in artifact["windows"]:
        run_dir = row.get("wf_run_dir", "n/a")
        print(f"{row['window_key']}: rows={row['rows']} run={run_dir}")  # noqa: T201
    for key, path in DEFAULT_T6_NATIVE_LEGACY_ODDS_WF_CONFIGS.items():
        print(f"config {key}: {path}")  # noqa: T201


if __name__ == "__main__":
    main()
