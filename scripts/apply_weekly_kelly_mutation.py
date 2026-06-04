#!/usr/bin/env python3
"""週次 ``kelly_bankroll_recommendation`` を mutation preview→commit で反映する (I5 準拠)."""

from __future__ import annotations

import argparse
import json
import sys

from vanguard.models.portfolio_mutation import (
    PortfolioMutationCommitRequest,
    PortfolioMutationPreviewRequest,
)
from vanguard.services.portfolio_mutation_service import (
    commit_portfolio_mutation,
    get_latest_weekly_kelly_sync,
    preview_portfolio_mutation,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="週次 Kelly 推奨を PRO 予算へ反映する")
    parser.add_argument(
        "--user-id",
        default=None,
        help="per-user 予算 UUID。未指定時はグローバル runtime override",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="プレビューのみ。commit しない",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    sync = get_latest_weekly_kelly_sync()
    if not sync.available or sync.recommended_kelly_bankroll_jpy is None:
        sys.stderr.write(f"週次 Kelly 推奨が利用できない: {sync.reason}\n")
        return 1

    preview = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="bankroll_adjustment",
            apply_latest_weekly_kelly=True,
        ),
        user_id=args.user_id,
    )
    payload = {
        "weekly_kelly_sync": sync.model_dump(mode="json"),
        "preview": preview.model_dump(mode="json"),
    }
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")

    if args.dry_run:
        return 0

    committed = commit_portfolio_mutation(
        PortfolioMutationCommitRequest(
            preview_hash=preview.preview_hash,
            mutation_kind="bankroll_adjustment",
        ),
        user_id=args.user_id,
    )
    sys.stdout.write(
        json.dumps(committed.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
