"""候補 v3 券種アブレーション (A0-A6) バッチ artifact を生成する."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.standard_v3_ablation import (
    AblationId,
    build_ablation_batch_artifact,
    save_ablation_batch_artifact,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig

DEFAULT_OUTPUT = Path("artifacts/monitoring/standard_v3_ablation_batch_20260602.json")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="v3 券種アブレーション A0-A6 バッチ")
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
        "--ablation-ids",
        type=str,
        default="A0,A1,A2,A3,A4,A5,A6",
        help="カンマ区切り (例: A0,A4)",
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
    ablation_ids = tuple(part.strip() for part in args.ablation_ids.split(",") if part.strip())  # validated at runtime
    typed_ids: tuple[AblationId, ...] = tuple(ablation_ids)  # type: ignore[assignment]
    cfg = LongtermRunConfig(
        params_toml=args.params_toml,
        normalize_budget_jpy=args.normalize_budget_jpy,
        max_races_per_window=int(args.max_races_per_window),
    )
    artifact = build_ablation_batch_artifact(
        window_to_path=window_to_path,
        params_toml=args.params_toml,
        settlement_supplements=supplements,
        config=cfg,
        ablation_ids=typed_ids,
    )
    save_ablation_batch_artifact(artifact, args.output_path)
    a0_check = artifact.get("a0_reproduction_check", {})
    print(f"wrote {args.output_path}")  # noqa: T201
    print(f"A0 reproduction within_tolerance={a0_check.get('within_tolerance')}")  # noqa: T201


if __name__ == "__main__":
    main()
