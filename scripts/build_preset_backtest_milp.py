"""4 プリセット single_race MILP フル BT (Approach B) CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_ARTIFACT_PATH,
    DEFAULT_SETTLEMENT_DIR,
    run_and_save_preset_backtest_milp,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="4 プリセット single_race MILP フル BT artifact を生成する (Approach B)",
    )
    parser.add_argument(
        "--params-toml",
        type=Path,
        default=DEFAULT_PARAMS_TOML,
        help="portfolio パラメータ TOML",
    )
    parser.add_argument(
        "--oof-2023",
        type=Path,
        default=DEFAULT_OOF_WINDOWS["2023_2024"],
        help="OOF 予測 CSV (2023-2024 窓)",
    )
    parser.add_argument(
        "--oof-2024",
        type=Path,
        default=DEFAULT_OOF_WINDOWS["2024_2025"],
        help="OOF 予測 CSV (2024-2025 窓)",
    )
    parser.add_argument(
        "--output-path",
        type=Path,
        default=DEFAULT_ARTIFACT_PATH,
        help="出力 JSON パス",
    )
    parser.add_argument(
        "--settlement-dir",
        type=Path,
        default=DEFAULT_SETTLEMENT_DIR,
        help="連系払戻 supplement CSV の保存ディレクトリ",
    )
    parser.add_argument(
        "--export-settlement",
        action="store_true",
        help="supplement CSV が無い窓について DB から export する",
    )
    parser.add_argument(
        "--force-settlement-export",
        action="store_true",
        help="supplement CSV を DB から強制再生成する",
    )
    parser.add_argument(
        "--force-milp",
        action="store_true",
        help="legacy 比較用: 全 preset で single_race_selector_mode=milp を強制する",
    )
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
    artifact = run_and_save_preset_backtest_milp(
        params_toml=args.params_toml,
        window_to_path=window_to_path,
        export_settlement=bool(args.export_settlement or args.force_settlement_export),
        force_settlement_export=bool(args.force_settlement_export),
        settlement_dir=args.settlement_dir,
        max_races_per_window=int(args.max_races_per_window),
        force_milp=bool(args.force_milp),
        output_path=args.output_path,
    )
    print(f"wrote {args.output_path} ({len(artifact.get('presets', []))} presets)")  # noqa: T201


if __name__ == "__main__":
    main()
