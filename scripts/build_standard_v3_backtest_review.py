"""指南書準拠の標準 vs v3 長期 BT レビュー (work/review MD + JSON)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import cast

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.standard_v3_backtest_review import (
    build_backtest_review_artifact,
    save_work_review_markdown,
)
from vanguard.analysis.standard_v3_longterm_comparison import (
    LongtermComparisonArtifact,
    LongtermRunConfig,
    save_standard_v3_longterm_artifact,
)

DEFAULT_JSON = Path("artifacts/monitoring/standard_v3_longterm_comparison_20260602.json")
DEFAULT_REVIEW_MD = Path("work/review/standard_v3_longterm_backtest_review_20260602.md")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="標準 vs v3 長期 BT レビュー (指南書準拠)")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-2023", type=Path, default=DEFAULT_OOF_WINDOWS["2023_2024"])
    parser.add_argument("--oof-2024", type=Path, default=DEFAULT_OOF_WINDOWS["2024_2025"])
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--review-md", type=Path, default=DEFAULT_REVIEW_MD)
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
        settlement_dir=args.settlement_dir,
        export_missing=bool(args.export_settlement or args.force_settlement_export),
        force_export=bool(args.force_settlement_export),
    )
    cfg = LongtermRunConfig(
        params_toml=args.params_toml,
        normalize_budget_jpy=args.normalize_budget_jpy,
        max_races_per_window=int(args.max_races_per_window),
    )
    artifact = build_backtest_review_artifact(
        window_to_path=window_to_path,
        params_toml=args.params_toml,
        settlement_supplements=supplements,
        config=cfg,
    )
    longterm = artifact.get("longterm", {})
    if isinstance(longterm, dict):
        save_standard_v3_longterm_artifact(cast(LongtermComparisonArtifact, longterm), args.json_path)
    review_path = Path(args.review_md)
    review_path, enriched_artifact = save_work_review_markdown(artifact, review_path)
    review_json = review_path.with_suffix(".artifact.json")
    review_json.parent.mkdir(parents=True, exist_ok=True)
    review_json.write_text(json.dumps(enriched_artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {review_path}")  # noqa: T201
    print(f"wrote {review_json}")  # noqa: T201


if __name__ == "__main__":
    main()
