"""戦術 v3 O2 フォロー — v2 baseline 再生成 + drift 再評価 (M6)."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_ARTIFACT_PATH,
    run_and_save_preset_backtest_milp,
)
from vanguard.analysis.tactic_preset_v2_baseline_backtest import (
    DEFAULT_V2_BASELINE_HISTORICAL_PATH,
    DEFAULT_V2_BASELINE_PATH,
    run_and_save_v2_baseline_preset_backtest_milp,
)
from vanguard.analysis.tactic_preset_v3_o2_drift_analysis import (
    DEFAULT_DRIFT_ARTIFACT_PATH,
    build_tactic_preset_v3_o2_drift_artifact,
    write_tactic_preset_v3_o2_drift_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="O2 フォロー: v2 baseline 再 BT + drift 再集計")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-2023", type=Path, default=DEFAULT_OOF_WINDOWS["2023_2024"])
    parser.add_argument("--oof-2024", type=Path, default=DEFAULT_OOF_WINDOWS["2024_2025"])
    parser.add_argument("--v3-artifact", type=Path, default=DEFAULT_ARTIFACT_PATH)
    parser.add_argument("--v2-baseline", type=Path, default=DEFAULT_V2_BASELINE_PATH)
    parser.add_argument(
        "--v2-historical",
        type=Path,
        default=DEFAULT_V2_BASELINE_HISTORICAL_PATH,
        help="再生成前の historical baseline (記録用・比較には使わない)",
    )
    parser.add_argument("--drift-output", type=Path, default=DEFAULT_DRIFT_ARTIFACT_PATH)
    parser.add_argument(
        "--refresh-v3-backtest",
        action="store_true",
        help="v3 preset_backtest_milp.json を現行コードで再生成してから drift を実行",
    )
    parser.add_argument("--skip-v2-rerun", action="store_true", help="v2 baseline 再 BT をスキップ")
    parser.add_argument("--skip-gamble-rerun", action="store_true", help="drift 内 gamble 再 BT をスキップ")
    parser.add_argument("--max-races-per-window", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    window_to_path = {
        "2023_2024": args.oof_2023,
        "2024_2025": args.oof_2024,
    }

    if args.refresh_v3_backtest:
        run_and_save_preset_backtest_milp(
            params_toml=args.params_toml,
            window_to_path=window_to_path,
            max_races_per_window=int(args.max_races_per_window),
            output_path=args.v3_artifact,
        )
        print(f"v3 backtest refreshed: {args.v3_artifact}")  # noqa: T201

    if not args.skip_v2_rerun:
        run_and_save_v2_baseline_preset_backtest_milp(
            params_toml=args.params_toml,
            window_to_path=window_to_path,
            max_races_per_window=int(args.max_races_per_window),
            output_path=args.v2_baseline,
        )
        print(f"v2 baseline: {args.v2_baseline}")  # noqa: T201
    else:
        print(f"v2 baseline skip (use {args.v2_baseline})")  # noqa: T201

    print(f"v2 historical (archive): {args.v2_historical}")  # noqa: T201

    drift = build_tactic_preset_v3_o2_drift_artifact(
        params_toml=args.params_toml,
        window_to_path=window_to_path,
        v3_artifact_path=args.v3_artifact,
        v2_baseline_path=args.v2_baseline,
        max_races_per_window=int(args.max_races_per_window),
        skip_gamble_rerun=bool(args.skip_gamble_rerun),
    )
    write_tactic_preset_v3_o2_drift_artifact(drift, output_path=args.drift_output)
    print(  # noqa: T201
        f"drift: {args.drift_output} "
        f"h2_historical={drift.h2_historical_pass} "
        f"h2_rerun={drift.h2_rerun_pass} "
        f"g2={drift.gate_o2_g2_note}"
    )


if __name__ == "__main__":
    main()
