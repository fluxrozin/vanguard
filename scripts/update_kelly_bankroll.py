"""kelly_bankroll 月次更新 CLI (Plan §5.1.4 / runbook §1.6)."""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

import structlog

from vanguard.analysis.bankroll_update import (
    append_bankroll_log_entry,
    build_log_entry,
    compute_kelly_bankroll_update,
    load_initial_kelly_bankroll_from_log,
    write_kelly_bankroll_to_toml,
)
from vanguard.analysis.portfolio_toml import budget_profile_toml_path

logger = structlog.get_logger()

DEFAULT_LOG_PATH = Path("artifacts/monitoring/bankroll_log.jsonl")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="kelly_bankroll 月次更新を計算し bankroll_log.jsonl に記録する")
    parser.add_argument("--month-label", required=True, help="対象月 (例: 2026-05)")
    parser.add_argument("--month-end-net-worth", type=int, required=True, help="前月末純資金 (円)")
    parser.add_argument(
        "--portfolio-toml-path",
        type=Path,
        default=None,
        help="Portfolio TOML (省略時: budget_profile_5000_180000.toml)",
    )
    parser.add_argument("--log-path", type=Path, default=DEFAULT_LOG_PATH, help="bankroll_log.jsonl パス")
    parser.add_argument(
        "--initial-kelly-bankroll",
        type=int,
        default=None,
        help="初期 bankroll (省略時: ログ先頭行または TOML 現行値)",
    )
    parser.add_argument(
        "--write-toml",
        action="store_true",
        help="計算結果を Portfolio TOML の kelly_bankroll に書き込む",
    )
    parser.add_argument("--dry-run", action="store_true", help="ログ/TOML を更新せず結果のみ表示")
    return parser.parse_args()


def _load_current_kelly_bankroll(toml_path: Path) -> int:
    with toml_path.open("rb") as f:
        payload = tomllib.load(f)
    value = payload.get("kelly_bankroll")
    if not isinstance(value, int):
        msg = f"kelly_bankroll が整数でない: {toml_path}"
        raise ValueError(msg)
    return value


def main() -> None:
    args = _parse_args()
    toml_path = args.portfolio_toml_path or budget_profile_toml_path()
    if not toml_path.is_file():
        raise SystemExit(f"Portfolio TOML が見つからない: {toml_path}")

    current = _load_current_kelly_bankroll(toml_path)
    initial = args.initial_kelly_bankroll
    if initial is None:
        initial = load_initial_kelly_bankroll_from_log(args.log_path)
    if initial is None:
        initial = current

    result = compute_kelly_bankroll_update(
        current_kelly_bankroll=current,
        initial_kelly_bankroll=initial,
        month_end_net_worth=int(args.month_end_net_worth),
    )
    entry = build_log_entry(
        result=result,
        month_label=str(args.month_label).strip(),
        month_end_net_worth=int(args.month_end_net_worth),
        portfolio_toml_path=toml_path,
    )

    print(json.dumps(entry, ensure_ascii=False, indent=2))  # noqa: T201

    if result.staking_mode_recommendation == "fixed_halt":
        logger.warning(
            "bankroll が下限を下回る",
            new_kelly_bankroll=result.new_kelly_bankroll,
            floor=result.floor_kelly_bankroll,
        )

    if args.dry_run:
        logger.info("dry-run のためログ/TOML は更新しない")
        return

    append_bankroll_log_entry(log_path=args.log_path, entry=entry)
    logger.info("bankroll_log を更新", path=str(args.log_path))

    if args.write_toml and result.changed:
        write_kelly_bankroll_to_toml(toml_path=toml_path, new_kelly_bankroll=result.new_kelly_bankroll)
        logger.info("Portfolio TOML を更新", path=str(toml_path), kelly_bankroll=result.new_kelly_bankroll)
    elif args.write_toml and not result.changed:
        logger.info("bankroll 変更なしのため TOML は更新しない")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        logger.error("bankroll 更新に失敗", error=str(exc))
        sys.exit(1)
