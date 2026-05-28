"""4 プリセット OOF 再シミュレーション (Approach A) CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_ARTIFACT_PATH,
    DEFAULT_MODELS_DIR,
    DEFAULT_OOF_WINDOWS,
    DEFAULT_PARAMS_TOML,
    run_and_save_preset_backtest_oof,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="4 プリセット OOF 再シミュレーション artifact を生成する (Approach A)",
    )
    parser.add_argument(
        "--params-toml",
        type=Path,
        default=DEFAULT_PARAMS_TOML,
        help="portfolio_simulator パラメータ TOML",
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
        "--models-dir",
        type=Path,
        default=DEFAULT_MODELS_DIR,
        help="校正モデルディレクトリ",
    )
    parser.add_argument(
        "--output-path",
        type=Path,
        default=DEFAULT_ARTIFACT_PATH,
        help="出力 JSON パス",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    window_to_path = {
        "2023_2024": args.oof_2023,
        "2024_2025": args.oof_2024,
    }
    artifact = run_and_save_preset_backtest_oof(
        params_toml=args.params_toml,
        window_to_path=window_to_path,
        models_dir=args.models_dir,
        output_path=args.output_path,
    )
    print(f"wrote {args.output_path} ({len(artifact.get('presets', []))} presets)")  # noqa: T201


if __name__ == "__main__":
    main()
