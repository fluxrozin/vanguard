"""Phase D: v3.1 統合プロファイル (D0-D6) 長期 BT artifact を生成する."""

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
    build_phase_d_batch_artifact,
    save_phase_d_batch_artifact,
)

DEFAULT_OUTPUT = Path("artifacts/monitoring/standard_v3_phase_d_batch_20260602.json")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase D v3.1 統合プロファイル長期 BT (D0-D6)")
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
        "--profile-ids",
        type=str,
        default="D0,D1,D2,D3,D4,D5,D6",
        help="カンマ区切り (例: D3,D6)",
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
    profile_ids = tuple(part.strip() for part in args.profile_ids.split(",") if part.strip())
    typed_ids: tuple[PhaseDId, ...] = tuple(profile_ids)  # type: ignore[assignment]
    cfg = LongtermRunConfig(
        params_toml=args.params_toml,
        normalize_budget_jpy=args.normalize_budget_jpy,
        max_races_per_window=int(args.max_races_per_window),
    )
    artifact = build_phase_d_batch_artifact(
        window_to_path=window_to_path,
        params_toml=args.params_toml,
        settlement_supplements=supplements,
        config=cfg,
        profile_ids=typed_ids,
    )
    save_phase_d_batch_artifact(artifact, args.output_path)
    print(f"wrote {args.output_path}")  # noqa: T201
    recommended = artifact.get("recommended_v31_profile_id")
    print(f"recommended_v31_profile_id={recommended}")  # noqa: T201
    for run in artifact.get("runs", []):
        if isinstance(run, dict):
            print(  # noqa: T201
                f"  {run.get('ablation_id')}: roi={run.get('roi')} "
                f"total_profit={run.get('total_profit')} purchase_rate={run.get('purchase_rate')}"
            )


if __name__ == "__main__":
    main()
