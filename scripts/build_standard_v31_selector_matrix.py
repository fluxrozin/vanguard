"""v3.1 統合プロファイルの 4 セル selector 分解 artifact を生成する."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_phase_d import (
    PhaseDId,
    build_v31_selector_matrix_artifact,
    get_phase_d_profile,
    save_v31_selector_matrix_artifact,
)

DEFAULT_OUTPUT = Path("artifacts/monitoring/standard_v31_selector_matrix_20260602.json")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="v3.1 4 セル selector 分解")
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
        "--v31-profile-id",
        type=str,
        default="D3",
        help="v3.1 プロファイル ID (D3, D6 等)",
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
    profile_id: PhaseDId = args.v31_profile_id  # type: ignore[assignment]
    profile = get_phase_d_profile(profile_id)
    cfg = LongtermRunConfig(
        params_toml=args.params_toml,
        normalize_budget_jpy=args.normalize_budget_jpy,
        max_races_per_window=int(args.max_races_per_window),
    )
    artifact = build_v31_selector_matrix_artifact(
        v31_profile=profile,
        window_to_path=window_to_path,
        params_toml=args.params_toml,
        settlement_supplements=supplements,
        config=cfg,
    )
    save_v31_selector_matrix_artifact(artifact, args.output_path)
    print(f"wrote {args.output_path}")  # noqa: T201
    milp = artifact.get("milp_adoption", {})
    print(f"milp_adoption={milp}")  # noqa: T201
    for cell in artifact.get("cells", []):
        if isinstance(cell, dict):
            print(  # noqa: T201
                f"  {cell.get('matrix_cell_id')}: roi={cell.get('roi')} "
                f"purchase_rate={cell.get('purchase_rate')} total_profit={cell.get('total_profit')}"
            )


if __name__ == "__main__":
    main()
