"""既存 mvp_weekly 週次 JSON に doctrine_alignment ブロックを再生成して追記する."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.doctrine_alignment import DoctrineAlignmentBlock, build_doctrine_alignment_block
from vanguard.analysis.doctrine_layer_a_config import MVP_WEEKLY_DIR, PROD_PORTFOLIO_CONFIG

logger = structlog.get_logger()


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_doctrine_penalty_alpha(*, portfolio_config_path: Path) -> float:
    if not portfolio_config_path.is_file():
        return 0.0
    import tomllib

    payload = tomllib.loads(portfolio_config_path.read_text(encoding="utf-8"))
    doctrine = payload.get("doctrine_alpha")
    if isinstance(doctrine, (int, float)):
        return float(doctrine)
    return 0.0


def backfill_doctrine_alignment_for_week(
    *,
    week_label: str,
    mvp_dir: Path,
    portfolio_config_path: Path,
) -> DoctrineAlignmentBlock:
    """1 週分の prod 週次 JSON に doctrine_alignment を書き込む."""
    weekly_path = mvp_dir / f"{week_label}.json"
    portfolio_bets_path = mvp_dir / f"{week_label}_portfolio_bets.csv"
    if not weekly_path.is_file():
        msg = f"週次 JSON が見つからない: {weekly_path}"
        raise FileNotFoundError(msg)
    if not portfolio_bets_path.is_file():
        msg = f"portfolio_bets.csv が見つからない: {portfolio_bets_path}"
        raise FileNotFoundError(msg)

    weekly = _load_json(weekly_path)
    weekly_roi = float(weekly.get("roi_proxy_corrected", 0.0) or 0.0)
    block = build_doctrine_alignment_block(
        portfolio_bets_path=portfolio_bets_path,
        weekly_roi=weekly_roi,
        doctrine_penalty_alpha=_load_doctrine_penalty_alpha(portfolio_config_path=portfolio_config_path),
    )
    weekly["doctrine_alignment"] = block
    weekly["zone_share"] = block["zone_share"]
    weekly_path.write_text(json.dumps(weekly, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "doctrine_alignment を追記した",
        week_label=week_label,
        available=block["available"],
        hit_rate_verdict=block["hit_rate_context"]["verdict"],
    )
    return block


def backfill_doctrine_alignment_weeks(
    *,
    week_labels: list[str],
    mvp_dir: Path,
    portfolio_config_path: Path,
) -> list[DoctrineAlignmentBlock]:
    results: list[DoctrineAlignmentBlock] = []
    for week_label in week_labels:
        results.append(
            backfill_doctrine_alignment_for_week(
                week_label=week_label,
                mvp_dir=mvp_dir,
                portfolio_config_path=portfolio_config_path,
            )
        )
    return results


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="mvp_weekly JSON に doctrine_alignment を backfill する")
    parser.add_argument(
        "--week-label",
        action="append",
        dest="week_labels",
        required=True,
        help="例: 2026w19. 複数指定可",
    )
    parser.add_argument("--mvp-dir", type=Path, default=MVP_WEEKLY_DIR)
    parser.add_argument("--portfolio-config-path", type=Path, default=PROD_PORTFOLIO_CONFIG)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    backfill_doctrine_alignment_weeks(
        week_labels=[str(label) for label in args.week_labels],
        mvp_dir=args.mvp_dir,
        portfolio_config_path=args.portfolio_config_path,
    )


if __name__ == "__main__":
    main()
