"""performance_dashboard.json を生成する CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_builder import (
    DEFAULT_MVP_WEEKLY_BASE,
    DEFAULT_OUTPUT_PATH,
    build_performance_dashboard,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="性能ダッシュボード JSON を生成する")
    parser.add_argument(
        "--mvp-weekly-base",
        type=Path,
        default=DEFAULT_MVP_WEEKLY_BASE,
        help="mvp_weekly ディレクトリ",
    )
    parser.add_argument(
        "--output-path",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="出力 JSON パス",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    build_performance_dashboard(
        mvp_weekly_base=args.mvp_weekly_base,
        output_path=args.output_path,
    )


if __name__ == "__main__":
    main()
