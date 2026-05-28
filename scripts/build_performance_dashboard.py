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
    parser.add_argument(
        "--run-preset-backtest",
        action="store_true",
        help="Approach A: OOF 4 プリセット再シミュレーションを実行してから集約する",
    )
    parser.add_argument(
        "--run-preset-backtest-milp",
        action="store_true",
        help="Approach B: single_race MILP 4 プリセット BT を実行してから集約する",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    build_performance_dashboard(
        mvp_weekly_base=args.mvp_weekly_base,
        output_path=args.output_path,
        run_preset_backtest=args.run_preset_backtest,
        run_preset_backtest_milp=args.run_preset_backtest_milp,
    )


if __name__ == "__main__":
    main()
