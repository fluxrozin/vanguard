"""P4 Firm Shadow 層 B replay (Plan §5.4 / Gate 2 条件 #10).

Soft baseline と Firm (doctrine_alpha=0.10) 候補を w10-w13 で portfolio-audit-only 比較する。
本番 progress.json は更新しない (--no-sync-run-meta)。
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import structlog

from vanguard.analysis.p4_gate10_tools import (
    DEFAULT_META_FALLBACK,
    DEFAULT_SOFT_CONFIG,
    MID4_WEEKS,
    run_firm_shadow_replay,
)

DEFAULT_FIRM_CONFIG = Path("artifacts/portfolio_opt/firm_shadow_20260527/best_portfolio_config.toml")

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P4 Firm Shadow 層 B replay を実行する")
    parser.add_argument("--replay-id", default=datetime.now(tz=UTC).strftime("%Y%m%d"))
    parser.add_argument("--weeks", default=",".join(MID4_WEEKS), help="カンマ区切り週ラベル")
    parser.add_argument("--soft-config", type=Path, default=DEFAULT_SOFT_CONFIG)
    parser.add_argument("--firm-config", type=Path, default=DEFAULT_FIRM_CONFIG)
    parser.add_argument("--meta-fallback", type=Path, default=DEFAULT_META_FALLBACK)
    parser.add_argument("--output-root", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    replay_id = str(args.replay_id).strip()
    week_labels = [w.strip() for w in str(args.weeks).split(",") if w.strip()]
    output_root = args.output_root or Path(f"artifacts/portfolio_sim_shadow/p4_firm_shadow_{replay_id}")
    summary = run_firm_shadow_replay(
        replay_id=replay_id,
        week_labels=week_labels,
        soft_config=args.soft_config,
        firm_config=args.firm_config,
        meta_fallback=args.meta_fallback,
        output_root=output_root,
    )
    summary_path = output_root / f"p4_firm_shadow_{replay_id}.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("P4 Firm replay 集計を出力", path=str(summary_path), status=summary["status"])
    print(  # noqa: T201
        json.dumps(
            {"status": summary["status"], "gate10_pass": summary["gate10_evaluation"]["gate10_pass"]},
            ensure_ascii=False,
        )
    )
    if summary["status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
