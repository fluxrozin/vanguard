"""race-meta pace_scenario Brier ablation CLI (Plan §5.9 Gate 3 向け)."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.race_meta_ablation import run_all_pace_ablations
from vanguard.analysis.race_meta_train import aggregate_race_meta_frame, load_race_meta_horse_frame

logger = structlog.get_logger()

BRIER_REFERENCE = 0.20


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="race-meta pace_scenario Brier ablation")
    parser.add_argument("--start", default="2024-01-01", help="学習開始日 (YYYY-MM-DD)")
    parser.add_argument("--end", default="2025-12-31", help="学習終了日 (YYYY-MM-DD)")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/race_meta/ablation"),
        help="JSON 出力先",
    )
    parser.add_argument("--n-splits", type=int, default=5, help="GroupKFold 分割数")
    parser.add_argument(
        "--statement-timeout-ms",
        type=int,
        default=600_000,
        help="PostgreSQL statement_timeout (ms)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(tz=UTC).strftime("%Y%m%d")
    out_path = args.output_dir / f"race_meta_brier_ablation_{stamp}.json"

    horse_df = load_race_meta_horse_frame(
        args.start,
        args.end,
        statement_timeout_ms=args.statement_timeout_ms,
    )
    if horse_df.empty:
        logger.error("学習データが空", start=args.start, end=args.end)
        sys.exit(1)

    race_df = aggregate_race_meta_frame(horse_df)
    if race_df.empty:
        logger.error("レース集約後データが空")
        sys.exit(1)

    results = run_all_pace_ablations(race_df, n_splits=args.n_splits)
    best = min(results, key=lambda r: r["pace_scenario_brier"])
    baseline = next(r for r in results if r["kind"] == "baseline_5class")

    payload: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "train_range": {"start": args.start, "end": args.end},
        "n_races_labeled": len(race_df),
        "brier_reference": BRIER_REFERENCE,
        "baseline_brier": baseline["pace_scenario_brier"],
        "best_ablation": {
            "kind": best["kind"],
            "brier": best["pace_scenario_brier"],
            "meets_reference": best["pace_scenario_brier"] < BRIER_REFERENCE,
        },
        "ablations": list(results),
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info(
        "race-meta Brier ablation 完了",
        path=str(out_path),
        baseline=baseline["pace_scenario_brier"],
        best_kind=best["kind"],
        best_brier=best["pace_scenario_brier"],
    )


if __name__ == "__main__":
    main()
