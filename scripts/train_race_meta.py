"""race-meta 層 LightGBM 学習 CLI (Plan §5.9 Phase 1)."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.race_meta_train import (
    aggregate_race_meta_frame,
    load_race_meta_horse_frame,
    train_race_meta_models,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="race-meta 層 Phase 1 学習")
    parser.add_argument("--start", required=True, help="学習開始日 (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, help="学習終了日 (YYYY-MM-DD)")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/race_meta/phase1"),
        help="メタデータ JSON とモデル pickle の出力先",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="DB 接続・学習を行わず設定のみ記録する",
    )
    parser.add_argument(
        "--n-splits",
        type=int,
        default=5,
        help="GroupKFold 分割数 (race_date 月次グループ)",
    )
    parser.add_argument(
        "--statement-timeout-ms",
        type=int,
        default=600_000,
        help="PostgreSQL statement_timeout (ms)",
    )
    return parser.parse_args()


def build_dry_run_payload(*, start: str, end: str) -> dict[str, Any]:
    """dry-run 用メタデータ."""
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "phase": 1,
        "status": "dry_run",
        "train_range": {"start": start, "end": end},
        "models": {
            "pace_scenario": {"type": "lightgbm_multiclass", "trained": False},
            "track_bias_inner_outer": {"type": "lightgbm_regression", "trained": False},
            "track_bias_front_back": {"type": "lightgbm_regression", "trained": False},
        },
        "note": "Phase 1: 学習のみ。Decision 配線は Phase 2。Layer1 入力への混入禁止。",
    }


def main() -> None:
    args = _parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(tz=UTC).strftime("%Y%m%d")
    out_path = args.output_dir / f"race_meta_phase1_{stamp}.json"

    if args.dry_run:
        payload = build_dry_run_payload(start=args.start, end=args.end)
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        logger.info("race-meta Phase 1 dry-run を出力", path=str(out_path))
        return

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

    result = train_race_meta_models(
        race_df,
        n_splits=args.n_splits,
        model_output_dir=args.output_dir / "models",
    )
    payload: dict[str, Any] = dict(result)
    payload["train_range"] = {"start": args.start, "end": args.end}
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info(
        "race-meta Phase 1 学習完了",
        path=str(out_path),
        oof_metrics=result["oof_metrics"],
        n_races_labeled=result["n_races_labeled"],
    )


if __name__ == "__main__":
    main()
