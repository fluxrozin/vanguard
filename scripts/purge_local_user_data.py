"""マルチユーザー化前後のローカルユーザーデータ (var/predictions, var/play_mode) を削除する."""

from __future__ import annotations

import argparse
import sys

import structlog

from vanguard.services.local_user_data_purge import (
    LocalUserDataPurgeScope,
    execute_local_user_data_purge,
    plan_local_user_data_purge,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "var/predictions と var/play_mode のユーザーデータを削除する。"
            " legacy: マルチユーザー化前のグローバル PRO 予測と owner 未設定 PLAY のみ。"
            " all: 上記に加え per-user PRO 予測・全 PLAY セッションも削除。"
        ),
    )
    parser.add_argument(
        "--scope",
        choices=[scope.value for scope in LocalUserDataPurgeScope],
        default=LocalUserDataPurgeScope.LEGACY.value,
        help="削除スコープ (default: legacy)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="削除せず対象パスのみ表示する",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="確認プロンプトを省略して削除する",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    scope = args.scope
    plan = plan_local_user_data_purge(scope=scope)

    if plan.total_count == 0:
        logger.info("削除対象のローカルユーザーデータはない", scope=scope)
        return 0

    print(f"scope={scope} 削除対象: PRO {len(plan.pro_prediction_dirs)} 件, PLAY {len(plan.play_session_dirs)} 件")
    for path in plan.pro_prediction_dirs:
        print(f"  PRO  {path}")
    for path in plan.play_session_dirs:
        print(f"  PLAY {path}")

    if args.dry_run:
        logger.info("dry-run のため削除は行わない", scope=scope)
        return 0

    if not args.yes:
        answer = input("上記を削除する。よろしいか? [y/N]: ").strip().lower()
        if answer not in {"y", "yes"}:
            print("中止した。")
            return 1

    result = execute_local_user_data_purge(scope=scope, dry_run=False)
    print(
        f"削除完了: PRO {len(result.deleted_pro_prediction_dirs)} 件, "
        f"PLAY {len(result.deleted_play_session_dirs)} 件",
    )
    if result.failed_paths:
        print("削除失敗 (権限不足の可能性。Docker 由来 root 所有なら sudo またはコンテナ内で再実行):")
        for path in result.failed_paths:
            print(f"  FAILED {path}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
