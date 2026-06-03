"""v3.1 本番写像 parity レポート (experiment ↔ production) を生成する."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.v31_production_pipeline import build_v31_parity_artifact, save_v31_parity_artifact
from vanguard.analysis.v31_production_preset import V31ProductionPresetKey

DEFAULT_OUTPUT = Path("artifacts/monitoring/v31_production_parity_d6_20260602.json")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="v3.1 本番写像 parity レポート")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-2023", type=Path, default=DEFAULT_OOF_WINDOWS["2023_2024"])
    parser.add_argument("--oof-2024", type=Path, default=DEFAULT_OOF_WINDOWS["2024_2025"])
    parser.add_argument("--output-path", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--settlement-dir", type=Path, default=DEFAULT_SETTLEMENT_DIR)
    parser.add_argument("--export-settlement", action="store_true")
    parser.add_argument("--force-settlement-export", action="store_true")
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    parser.add_argument(
        "--preset-key",
        type=str,
        default="standard_v31_balanced",
        choices=("standard_v31_balanced", "standard_v31_strict"),
        help="Primary: balanced (D6). Secondary: strict (D3).",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    window_to_path = {
        "2023_2024": args.oof_2023,
        "2024_2025": args.oof_2024,
    }
    supplements = resolve_settlement_supplements(
        window_to_path=window_to_path,
        settlement_dir=args.settlement_dir,
        export_missing=bool(args.export_settlement or args.force_settlement_export),
        force_export=bool(args.force_settlement_export),
    )
    preset_key: V31ProductionPresetKey = args.preset_key  # type: ignore[assignment]
    cfg = LongtermRunConfig(
        params_toml=args.params_toml,
        normalize_budget_jpy=args.normalize_budget_jpy,
        max_races_per_window=int(args.max_races_per_window),
    )
    artifact = build_v31_parity_artifact(
        preset_key=preset_key,
        window_to_path=window_to_path,
        params_toml=args.params_toml,
        settlement_supplements=supplements,
        config=cfg,
    )
    save_v31_parity_artifact(artifact, args.output_path)
    print(f"wrote {args.output_path}")  # noqa: T201
    print(f"preset_key={artifact.get('preset_key')} parity_passed={artifact.get('parity_passed')}")  # noqa: T201
    for check in artifact.get("parity_checks", []):
        if isinstance(check, dict):
            status = "OK" if check.get("passed") else "NG"
            print(f"  [{status}] {check.get('metric')}: delta={check.get('delta')}")  # noqa: T201


if __name__ == "__main__":
    main()
