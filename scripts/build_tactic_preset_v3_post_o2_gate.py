"""戦術プリセット v3 Post-O2 — Gate 再評価 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_ARTIFACT_PATH,
    DEFAULT_SETTLEMENT_DIR,
)
from vanguard.analysis.tactic_preset_v3_o2_drift_analysis import DEFAULT_V2_BASELINE_PATH
from vanguard.analysis.tactic_preset_v3_post_o2_gate import run_post_o2_pipeline


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="v3 戦術 Post-O2 Gate 再評価 (BT · §6.1 · drift · AC · pipeline)")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-2023", type=Path, default=DEFAULT_OOF_WINDOWS["2023_2024"])
    parser.add_argument("--oof-2024", type=Path, default=DEFAULT_OOF_WINDOWS["2024_2025"])
    parser.add_argument("--v3-artifact", type=Path, default=DEFAULT_ARTIFACT_PATH)
    parser.add_argument("--v2-baseline", type=Path, default=DEFAULT_V2_BASELINE_PATH)
    parser.add_argument("--settlement-dir", type=Path, default=DEFAULT_SETTLEMENT_DIR)
    parser.add_argument(
        "--gate-output",
        type=Path,
        default=Path("artifacts/monitoring/tactic_preset_v3_post_o2_gate.json"),
    )
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument(
        "--skip-backtest",
        action="store_true",
        help="preset_backtest_milp.json を再生成しない (§6.1 構造のみ現行コードで再集計)",
    )
    parser.add_argument(
        "--run-backtest",
        action="store_true",
        help="MILP フル BT を再実行する (既定は skip)",
    )
    parser.add_argument("--export-settlement", action="store_true")
    parser.add_argument("--force-settlement-export", action="store_true")
    parser.add_argument("--run-gamble-rerun", action="store_true", help="O2-b gamble 再 BT を実行する")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    window_to_path = {
        "2023_2024": args.oof_2023,
        "2024_2025": args.oof_2024,
    }
    skip_bt = args.skip_backtest or not args.run_backtest
    gate = run_post_o2_pipeline(
        params_toml=args.params_toml,
        window_to_path=window_to_path,
        v3_artifact_path=args.v3_artifact,
        v2_baseline_path=args.v2_baseline,
        settlement_dir=args.settlement_dir,
        gate_output=args.gate_output,
        max_races_per_window=int(args.max_races_per_window),
        skip_backtest=skip_bt,
        skip_gamble_rerun=not args.run_gamble_rerun,
        export_settlement=args.export_settlement,
        force_settlement_export=args.force_settlement_export,
    )
    print(  # noqa: T201
        f"wrote {args.gate_output} "
        f"verdict={gate.gate_o2_verdict} "
        f"§6.1_post_o2={gate.section_61_post_o2_pass_count}/{gate.section_61_total} "
        f"§6.1_o2={gate.section_61_o2_pass_count}/{gate.section_61_total}"
    )


if __name__ == "__main__":
    main()
