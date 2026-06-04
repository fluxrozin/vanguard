"""現行標準 + 四戦術 5 preset 指南書準拠長期 BT 比較."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_q3_execution_layer import resolve_q2_c8_window_paths
from vanguard.analysis.pro_preset_quint_backtest_review import (
    DEFAULT_EVIDENCE_MD,
    DEFAULT_JSON,
    DEFAULT_REVIEW_MD,
    run_pro_quint_backtest_review,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig


def _default_c8_paths() -> dict[str, Path]:
    return resolve_q2_c8_window_paths()


def _parse_args() -> argparse.Namespace:
    c8 = _default_c8_paths()
    parser = argparse.ArgumentParser(description="標準 + 四戦術 長期 BT レビュー (backtest_reporting_guide 準拠)")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-2023", type=Path, default=c8["2023_2024"])
    parser.add_argument("--oof-2024", type=Path, default=c8["2024_2025"])
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--review-md", type=Path, default=DEFAULT_REVIEW_MD)
    parser.add_argument("--evidence-md", type=Path, default=DEFAULT_EVIDENCE_MD)
    parser.add_argument("--settlement-dir", type=Path, default=DEFAULT_SETTLEMENT_DIR)
    parser.add_argument("--export-settlement", action="store_true")
    parser.add_argument("--force-settlement-export", action="store_true")
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    window_to_path = {
        "2023_2024": args.oof_2023,
        "2024_2025": args.oof_2024,
    }
    supplements = resolve_settlement_supplements(
        window_to_path=window_to_path,
        settlement_dir=args.settlement_dir / "q2_calibrated",
        export_missing=bool(args.export_settlement or args.force_settlement_export),
        force_export=bool(args.force_settlement_export),
    )
    cfg = LongtermRunConfig(
        params_toml=args.params_toml,
        normalize_budget_jpy=args.normalize_budget_jpy,
        max_races_per_window=int(args.max_races_per_window),
    )
    _artifact, json_path, review_path, evidence_path = run_pro_quint_backtest_review(
        window_to_path=window_to_path,
        params_toml=args.params_toml,
        settlement_supplements=supplements,
        config=cfg,
        json_path=args.json_path,
        review_md=args.review_md,
        evidence_md=args.evidence_md,
    )
    print(f"wrote {json_path}")  # noqa: T201
    print(f"wrote {review_path}")  # noqa: T201
    print(f"wrote {evidence_path}")  # noqa: T201


if __name__ == "__main__":
    main()
