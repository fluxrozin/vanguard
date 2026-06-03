"""戦術プリセット v3 O2-b — H2 drift 分解 · gamble 再 BT CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import DEFAULT_ARTIFACT_PATH
from vanguard.analysis.tactic_preset_v3_o2_drift_analysis import (
    DEFAULT_DRIFT_ARTIFACT_PATH,
    build_tactic_preset_v3_o2_drift_artifact,
    write_tactic_preset_v3_o2_drift_artifact,
)
from vanguard.analysis.tactic_preset_v3_oof_analysis import DEFAULT_V2_BASELINE_PATH


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="v3 O2-b H2 drift 分解 · gamble 再 BT artifact を生成する")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-2023", type=Path, default=DEFAULT_OOF_WINDOWS["2023_2024"])
    parser.add_argument("--oof-2024", type=Path, default=DEFAULT_OOF_WINDOWS["2024_2025"])
    parser.add_argument("--v3-artifact", type=Path, default=DEFAULT_ARTIFACT_PATH)
    parser.add_argument("--v2-baseline", type=Path, default=DEFAULT_V2_BASELINE_PATH)
    parser.add_argument("--output-path", type=Path, default=DEFAULT_DRIFT_ARTIFACT_PATH)
    parser.add_argument(
        "--max-races-per-window",
        type=int,
        default=0,
        help="デバッグ用: 窓あたりの評価レース数上限 (0 は全件)",
    )
    parser.add_argument(
        "--skip-gamble-rerun",
        action="store_true",
        help="gamble 再 BT をスキップし v3 artifact の値を使う (CI/デバッグ)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    window_to_path = {
        "2023_2024": args.oof_2023,
        "2024_2025": args.oof_2024,
    }
    artifact = build_tactic_preset_v3_o2_drift_artifact(
        params_toml=args.params_toml,
        window_to_path=window_to_path,
        v3_artifact_path=args.v3_artifact,
        v2_baseline_path=args.v2_baseline,
        max_races_per_window=int(args.max_races_per_window),
        skip_gamble_rerun=bool(args.skip_gamble_rerun),
    )
    write_tactic_preset_v3_o2_drift_artifact(artifact, output_path=args.output_path)
    print(  # noqa: T201
        f"wrote {args.output_path} "
        f"(rerun_repro={artifact.gamble_rerun_reproducible}, "
        f"h2_historical={artifact.h2_historical_pass}, "
        f"h2_rerun={artifact.h2_rerun_pass}, "
        f"drift={artifact.drift_classification['primary_cause']})"
    )


if __name__ == "__main__":
    main()
