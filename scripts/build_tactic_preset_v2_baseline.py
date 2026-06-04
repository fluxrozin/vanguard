"""v2 対照用 preset MILP BT baseline を現行コードで再生成する CLI (O2 フォロー M6)."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import DEFAULT_SETTLEMENT_DIR
from vanguard.analysis.tactic_preset_v2_baseline_backtest import (
    DEFAULT_V2_BASELINE_PATH,
    run_and_save_v2_baseline_preset_backtest_milp,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="v2 定義 4 preset の MILP BT baseline を再生成する (aggressive=gamble)",
    )
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-2023", type=Path, default=DEFAULT_OOF_WINDOWS["2023_2024"])
    parser.add_argument("--oof-2024", type=Path, default=DEFAULT_OOF_WINDOWS["2024_2025"])
    parser.add_argument("--output-path", type=Path, default=DEFAULT_V2_BASELINE_PATH)
    parser.add_argument("--settlement-dir", type=Path, default=DEFAULT_SETTLEMENT_DIR)
    parser.add_argument("--export-settlement", action="store_true")
    parser.add_argument("--force-settlement-export", action="store_true")
    parser.add_argument(
        "--max-races-per-window",
        type=int,
        default=0,
        help="デバッグ用: 窓あたりの評価レース数上限 (0 は全件)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    window_to_path = {
        "2023_2024": args.oof_2023,
        "2024_2025": args.oof_2024,
    }
    artifact = run_and_save_v2_baseline_preset_backtest_milp(
        params_toml=args.params_toml,
        window_to_path=window_to_path,
        settlement_dir=args.settlement_dir,
        export_settlement=bool(args.export_settlement or args.force_settlement_export),
        force_settlement_export=bool(args.force_settlement_export),
        max_races_per_window=int(args.max_races_per_window),
        output_path=args.output_path,
    )
    presets = artifact.get("presets", [])
    print(f"wrote {args.output_path} ({len(presets)} presets)")  # noqa: T201
    for preset in presets:
        if isinstance(preset, dict):
            print(  # noqa: T201
                f"  {preset.get('key')}: n_bets={preset.get('n_bets')} "
                f"roi={preset.get('roi'):.3f} hit={preset.get('hit_rate'):.3f}"
            )


if __name__ == "__main__":
    main()
