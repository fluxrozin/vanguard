#!/usr/bin/env python3
"""グローバル予算プロファイルを per-user 予算へ取り込む移行スクリプト.

マルチユーザー自動予測への移行で予測実行は per-user 予算 (``users`` テーブル) を
正本とする一方、予算設定 UI は長らくグローバル予算プロファイル
(``budget_profile`` + runtime override) を書き換えていた。本スクリプトは、
現在のグローバル有効予算を active ユーザーの ``users`` 行へ取り込み、両者を一致させる
(設計 §11.1「既存 override 値を admin user に取り込み後、ファイルは無視」)。

使い方:
    uv run python scripts/migrate_global_budget_to_users.py            # 全 active ユーザーへ適用
    uv run python scripts/migrate_global_budget_to_users.py --dry-run  # 変更内容のみ表示
    uv run python scripts/migrate_global_budget_to_users.py --only-default
        # 予算が承認テンプレ既定値のままのユーザーのみ対象 (個別設定済みは保護)
    uv run python scripts/migrate_global_budget_to_users.py --clear-override
        # 取り込み後にグローバル runtime override ファイルを削除
"""

from __future__ import annotations

import argparse

import structlog

from vanguard.analysis.portfolio_toml import (
    budget_profile_toml_path,
    load_effective_budget_dict,
    resolve_runtime_path,
)
from vanguard.app_db.users import AdminUserRow, list_active_users, update_user_budget
from vanguard.config import settings_api, settings_user_budget_defaults

logger = structlog.get_logger()


def _effective_global_budget() -> tuple[int, int, int]:
    """グローバル有効予算 (kelly, race, day) を返す."""
    effective = load_effective_budget_dict(
        budget_path=budget_profile_toml_path(),
        override_path=resolve_runtime_path(settings_api.portfolio_runtime_override_path),
    )
    kelly = int(effective.get("kelly_bankroll", settings_user_budget_defaults.kelly_bankroll_jpy))
    race = int(effective.get("max_bet_per_race", settings_user_budget_defaults.max_bet_per_race_jpy))
    day = int(effective.get("max_bet_per_day", settings_user_budget_defaults.max_bet_per_day_jpy))
    return kelly, race, day


def _is_template_default(row: AdminUserRow) -> bool:
    """承認テンプレ既定値のままか (個別設定されていないか)."""
    defaults = settings_user_budget_defaults
    return (
        row.kelly_bankroll_jpy == defaults.kelly_bankroll_jpy
        and row.max_bet_per_race_jpy == defaults.max_bet_per_race_jpy
        and row.max_bet_per_day_jpy == defaults.max_bet_per_day_jpy
    )


def _clear_runtime_override() -> bool:
    """グローバル runtime override ファイルを削除する (存在時)."""
    path = resolve_runtime_path(settings_api.portfolio_runtime_override_path)
    if path.is_file():
        path.unlink()
        logger.info("runtime override を削除", path=str(path))
        return True
    logger.info("runtime override は存在しない", path=str(path))
    return False


def migrate(*, dry_run: bool, only_default: bool, clear_override: bool) -> int:
    """移行を実行し、更新したユーザー数を返す."""
    kelly, race, day = _effective_global_budget()
    logger.info(
        "グローバル有効予算",
        kelly_bankroll_jpy=kelly,
        max_bet_per_race_jpy=race,
        max_bet_per_day_jpy=day,
    )

    users = list_active_users()
    updated = 0
    for row in users:
        if only_default and not _is_template_default(row):
            logger.info(
                "個別設定済みのためスキップ",
                user_id=row.user_id,
                email=row.email,
                max_bet_per_race_jpy=row.max_bet_per_race_jpy,
            )
            continue
        already_synced = (
            row.kelly_bankroll_jpy == kelly and row.max_bet_per_race_jpy == race and row.max_bet_per_day_jpy == day
        )
        if already_synced:
            logger.info("既に一致のためスキップ", user_id=row.user_id, email=row.email)
            continue
        logger.info(
            "予算を取り込み",
            user_id=row.user_id,
            email=row.email,
            before={
                "kelly_bankroll_jpy": row.kelly_bankroll_jpy,
                "max_bet_per_race_jpy": row.max_bet_per_race_jpy,
                "max_bet_per_day_jpy": row.max_bet_per_day_jpy,
            },
            after={
                "kelly_bankroll_jpy": kelly,
                "max_bet_per_race_jpy": race,
                "max_bet_per_day_jpy": day,
            },
            dry_run=dry_run,
        )
        if not dry_run:
            update_user_budget(
                user_id=row.user_id,
                kelly_bankroll_jpy=kelly,
                max_bet_per_race_jpy=race,
                max_bet_per_day_jpy=day,
            )
        updated += 1

    if clear_override and not dry_run:
        _clear_runtime_override()

    logger.info("移行完了", updated=updated, total_active=len(users), dry_run=dry_run)
    return updated


def main() -> None:
    """エントリーポイント."""
    parser = argparse.ArgumentParser(description="グローバル予算を per-user 予算へ取り込む")
    parser.add_argument("--dry-run", action="store_true", help="変更を書き込まず内容のみ表示する")
    parser.add_argument(
        "--only-default",
        action="store_true",
        help="承認テンプレ既定値のままのユーザーのみ対象とする (個別設定済みを保護)",
    )
    parser.add_argument(
        "--clear-override",
        action="store_true",
        help="取り込み後にグローバル runtime override ファイルを削除する",
    )
    args = parser.parse_args()
    migrate(dry_run=args.dry_run, only_default=args.only_default, clear_override=args.clear_override)


if __name__ == "__main__":
    main()
