"""COMBO-87106 定期観察 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.combo87106_observation import (
    DEFAULT_JSON,
    DEFAULT_MD,
    PREVIOUS_JSON,
    Combo87106ObservationConfig,
    run_combo87106_observation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="COMBO-87106 開発 Shadow 定期観察")
    parser.add_argument("--round", type=int, default=4, help="観察ラウンド番号")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--previous-json", type=Path, default=PREVIOUS_JSON)
    parser.add_argument(
        "--skip-bt-rerun",
        action="store_true",
        help="既存 combo87106_combo_bt.json を使い BT 再実行を省略",
    )
    parser.add_argument(
        "--backup-oof-first",
        action="store_true",
        help="BT 再実行前に promoted L1 OOF をバックアップ (B3)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_combo87106_observation(
        cfg=Combo87106ObservationConfig(
            observation_round=args.round,
            approach_version=f"observation_v{args.round}",
            json_path=args.json_path,
            md_path=args.md_path,
            previous_json=args.previous_json,
            skip_bt_rerun=args.skip_bt_rerun,
            backup_oof_first=args.backup_oof_first,
        ),
    )
    logger.info(
        "combo87106_observation_script_complete",
        round=args.round,
        verdict=artifact.get("verdict"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
