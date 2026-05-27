"""race-meta 層 LightGBM 学習スクリプト骨格 (Plan §5.9 Phase 1).

Phase 1 は学習パイプラインの骨格のみ。Decision 配線は Phase 2 で行う。
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="race-meta 層 Phase 1 学習骨格")
    parser.add_argument("--start", required=True, help="学習開始日 (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, help="学習終了日 (YYYY-MM-DD)")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/race_meta/phase1_skeleton"),
        help="メタデータ JSON の出力先",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="DB 接続・学習を行わず骨格のみ記録する",
    )
    return parser.parse_args()


def build_phase1_skeleton(*, start: str, end: str, dry_run: bool) -> dict[str, Any]:
    """Phase 1 骨格メタデータを構築する."""
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "phase": 1,
        "status": "skeleton",
        "train_range": {"start": start, "end": end},
        "dry_run": dry_run,
        "models": {
            "pace_scenario": {"type": "lightgbm_multiclass", "trained": False},
            "track_bias": {"type": "lightgbm_regression", "trained": False},
        },
        "note": "Phase 1: 学習のみ。Decision 配線は Phase 2。Layer1 入力への混入禁止。",
    }


def main() -> None:
    args = _parse_args()
    payload = build_phase1_skeleton(start=args.start, end=args.end, dry_run=args.dry_run)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    out_path = args.output_dir / f"race_meta_phase1_{datetime.now(tz=UTC).strftime('%Y%m%d')}.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info("race-meta Phase 1 骨格を出力", path=str(out_path), dry_run=args.dry_run)
    if not args.dry_run:
        logger.warning(
            "本格学習は未実装",
            hint="DB からレース特徴量をロードする loader 接続後に pace_scenario / track_bias を学習する",
        )
        sys.exit(2)


if __name__ == "__main__":
    main()
