"""users テーブル操作."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import cast

from vanguard.app_db.connection import dict_cursor, get_app_connection
from vanguard.auth.context import UserContext, UserRole, UserStatus
from vanguard.config import settings_user_budget_defaults
from vanguard.exceptions import VanguardError


class UserDisabledError(VanguardError):
    """disabled ユーザーのログイン試行."""


class UserNotFoundError(VanguardError):
    """指定 user_id が存在しない."""


class UserStateError(VanguardError):
    """操作対象の status が不正."""


@dataclass(frozen=True, slots=True)
class AdminUserRow:
    """管理者 UI 向け users 行."""

    user_id: str
    email: str
    display_name: str
    role: UserRole
    status: UserStatus
    kelly_bankroll_jpy: int
    max_bet_per_race_jpy: int
    max_bet_per_day_jpy: int
    created_at: datetime
    last_login_at: datetime | None


@dataclass(frozen=True, slots=True)
class UserRecord:
    """users 行."""

    user_id: str
    email: str
    display_name: str
    role: UserRole
    status: UserStatus


def get_user_by_id(user_id: str) -> UserRecord | None:
    """user_id でユーザーを取得する."""
    with get_app_connection() as conn, dict_cursor(conn) as cur:
        cur.execute(
            """
            SELECT user_id::text, email, display_name, role, status
            FROM users
            WHERE user_id = %s::uuid
            """,
            (user_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return UserRecord(
        user_id=str(row["user_id"]),
        email=str(row["email"]),
        display_name=str(row["display_name"]),
        role=row["role"],
        status=row["status"],
    )


def upsert_user_on_login(*, email: str, display_name: str) -> UserRecord:
    """Google ログイン時の upsert — 初回は pending 作成.

    Args:
        email: Google アカウント email.
        display_name: 表示名.

    Returns:
        更新後の UserRecord.

    Raises:
        UserDisabledError: status=disabled の場合.
    """
    normalized_email = email.strip().lower()
    if not normalized_email:
        msg = "email が空"
        raise ValueError(msg)

    defaults = settings_user_budget_defaults
    display_name_clean = display_name.strip()
    if not display_name_clean:
        display_name_clean = normalized_email.split("@", 1)[0]
    with get_app_connection() as conn, dict_cursor(conn) as cur:
        cur.execute(
            """
            SELECT user_id::text, email, display_name, role, status
            FROM users
            WHERE email = %s
            """,
            (normalized_email,),
        )
        existing = cur.fetchone()

        if existing is None:
            cur.execute(
                """
                INSERT INTO users (
                  email,
                  display_name,
                  status,
                  kelly_bankroll_jpy,
                  max_bet_per_race_jpy,
                  max_bet_per_day_jpy,
                  last_login_at
                )
                VALUES (%s, %s, 'pending', %s, %s, %s, now())
                RETURNING user_id::text, email, display_name, role, status
                """,
                (
                    normalized_email,
                    display_name_clean,
                    defaults.kelly_bankroll_jpy,
                    defaults.max_bet_per_race_jpy,
                    defaults.max_bet_per_day_jpy,
                ),
            )
        else:
            if existing["status"] == "disabled":
                raise UserDisabledError("ユーザーは無効化されている")
            display_name_clean = display_name.strip()
            if display_name_clean:
                cur.execute(
                    """
                    UPDATE users
                    SET last_login_at = now(),
                        display_name = %s,
                        updated_at = now()
                    WHERE email = %s
                    RETURNING user_id::text, email, display_name, role, status
                    """,
                    (display_name_clean, normalized_email),
                )
            else:
                cur.execute(
                    """
                    UPDATE users
                    SET last_login_at = now(),
                        updated_at = now()
                    WHERE email = %s
                    RETURNING user_id::text, email, display_name, role, status
                    """,
                    (normalized_email,),
                )

        row = cur.fetchone()
        if row is None:
            msg = "upsert 後に行が取得できない"
            raise RuntimeError(msg)
        conn.commit()

    return UserRecord(
        user_id=str(row["user_id"]),
        email=str(row["email"]),
        display_name=str(row["display_name"]),
        role=row["role"],
        status=row["status"],
    )


def refresh_user_status(user: UserContext) -> UserRecord:
    """DB から最新 status を再読込する (middleware 用)."""
    record = get_user_by_id(user.user_id)
    if record is None:
        msg = f"ユーザーが存在しない: {user.user_id}"
        raise VanguardError(msg)
    return record


def _row_to_admin_user(row: dict[str, object]) -> AdminUserRow:
    last_login = row.get("last_login_at")
    created_at = row["created_at"]
    if not isinstance(created_at, datetime):
        msg = "created_at が datetime ではない"
        raise TypeError(msg)
    return AdminUserRow(
        user_id=str(row["user_id"]),
        email=str(row["email"]),
        display_name=str(row["display_name"]),
        role=cast(UserRole, row["role"]),
        status=cast(UserStatus, row["status"]),
        kelly_bankroll_jpy=int(cast(int, row["kelly_bankroll_jpy"])),
        max_bet_per_race_jpy=int(cast(int, row["max_bet_per_race_jpy"])),
        max_bet_per_day_jpy=int(cast(int, row["max_bet_per_day_jpy"])),
        created_at=created_at,
        last_login_at=last_login if isinstance(last_login, datetime) else None,
    )


_ADMIN_USER_SELECT = """
    SELECT
      user_id::text,
      email,
      display_name,
      role,
      status,
      kelly_bankroll_jpy,
      max_bet_per_race_jpy,
      max_bet_per_day_jpy,
      created_at,
      last_login_at
    FROM users
"""


def list_active_users() -> list[AdminUserRow]:
    """active ユーザー一覧 (自動予測対象)."""
    return list_admin_users(status="active")


def list_admin_users(*, status: UserStatus | None = None) -> list[AdminUserRow]:
    """ユーザー一覧を取得する (管理者向け)."""
    query = _ADMIN_USER_SELECT
    params: tuple[object, ...] = ()
    if status is not None:
        query += " WHERE status = %s"
        params = (status,)
    query += " ORDER BY created_at DESC"

    with get_app_connection() as conn, dict_cursor(conn) as cur:
        cur.execute(query, params)
        rows = cur.fetchall()
    return [_row_to_admin_user(row) for row in rows]


def get_admin_user_by_id(user_id: str) -> AdminUserRow | None:
    """user_id で管理者向けユーザー行を取得する."""
    with get_app_connection() as conn, dict_cursor(conn) as cur:
        cur.execute(
            f"{_ADMIN_USER_SELECT} WHERE user_id = %s::uuid",
            (user_id,),
        )
        row = cur.fetchone()
    if row is None:
        return None
    return _row_to_admin_user(row)


def approve_user(
    *,
    user_id: str,
    kelly_bankroll_jpy: int,
    max_bet_per_race_jpy: int,
    max_bet_per_day_jpy: int,
    role: UserRole | None = None,
) -> AdminUserRow:
    """pending ユーザーを active にする."""
    with get_app_connection() as conn, dict_cursor(conn) as cur:
        cur.execute(
            "SELECT status, role FROM users WHERE user_id = %s::uuid",
            (user_id,),
        )
        existing = cur.fetchone()
        if existing is None:
            raise UserNotFoundError(f"ユーザーが存在しない: {user_id}")
        if existing["status"] != "pending":
            raise UserStateError("承認できるのは pending ユーザーのみ")

        next_role: UserRole = role if role is not None else existing["role"]
        cur.execute(
            """
            UPDATE users
            SET status = 'active',
                role = %s,
                kelly_bankroll_jpy = %s,
                max_bet_per_race_jpy = %s,
                max_bet_per_day_jpy = %s,
                updated_at = now()
            WHERE user_id = %s::uuid
            RETURNING
              user_id::text,
              email,
              display_name,
              role,
              status,
              kelly_bankroll_jpy,
              max_bet_per_race_jpy,
              max_bet_per_day_jpy,
              created_at,
              last_login_at
            """,
            (
                next_role,
                kelly_bankroll_jpy,
                max_bet_per_race_jpy,
                max_bet_per_day_jpy,
                user_id,
            ),
        )
        row = cur.fetchone()
        if row is None:
            msg = "承認後に行が取得できない"
            raise RuntimeError(msg)
        conn.commit()
    return _row_to_admin_user(row)


def reject_user(*, user_id: str) -> AdminUserRow:
    """pending ユーザーを disabled にする."""
    with get_app_connection() as conn, dict_cursor(conn) as cur:
        cur.execute(
            "SELECT status FROM users WHERE user_id = %s::uuid",
            (user_id,),
        )
        existing = cur.fetchone()
        if existing is None:
            raise UserNotFoundError(f"ユーザーが存在しない: {user_id}")
        if existing["status"] != "pending":
            raise UserStateError("拒否できるのは pending ユーザーのみ")

        cur.execute(
            """
            UPDATE users
            SET status = 'disabled', updated_at = now()
            WHERE user_id = %s::uuid
            RETURNING
              user_id::text,
              email,
              display_name,
              role,
              status,
              kelly_bankroll_jpy,
              max_bet_per_race_jpy,
              max_bet_per_day_jpy,
              created_at,
              last_login_at
            """,
            (user_id,),
        )
        row = cur.fetchone()
        if row is None:
            msg = "拒否後に行が取得できない"
            raise RuntimeError(msg)
        conn.commit()
    return _row_to_admin_user(row)


def update_user_budget(
    *,
    user_id: str,
    kelly_bankroll_jpy: int,
    max_bet_per_race_jpy: int,
    max_bet_per_day_jpy: int,
) -> AdminUserRow:
    """auth user 自身の予算 3 項目を更新する (self 編集).

    承認時の初期予算とは別に、active ユーザーが `/pro/settings` で
    自分の予算を変更する経路で用いる。

    Args:
        user_id: 対象ユーザー ID.
        kelly_bankroll_jpy: 総資金 (Kelly 母数).
        max_bet_per_race_jpy: 1 レース上限.
        max_bet_per_day_jpy: 1 日上限.

    Returns:
        更新後の AdminUserRow.

    Raises:
        UserNotFoundError: 指定 user_id が存在しない場合.
    """
    with get_app_connection() as conn, dict_cursor(conn) as cur:
        cur.execute(
            """
            UPDATE users
            SET kelly_bankroll_jpy = %s,
                max_bet_per_race_jpy = %s,
                max_bet_per_day_jpy = %s,
                updated_at = now()
            WHERE user_id = %s::uuid
            RETURNING
              user_id::text,
              email,
              display_name,
              role,
              status,
              kelly_bankroll_jpy,
              max_bet_per_race_jpy,
              max_bet_per_day_jpy,
              created_at,
              last_login_at
            """,
            (
                kelly_bankroll_jpy,
                max_bet_per_race_jpy,
                max_bet_per_day_jpy,
                user_id,
            ),
        )
        row = cur.fetchone()
        if row is None:
            raise UserNotFoundError(f"ユーザーが存在しない: {user_id}")
        conn.commit()
    return _row_to_admin_user(row)


def patch_user_admin(
    *,
    user_id: str,
    display_name: str | None = None,
    disable: bool = False,
) -> AdminUserRow:
    """active ユーザーの表示名更新または無効化."""
    with get_app_connection() as conn, dict_cursor(conn) as cur:
        cur.execute(
            "SELECT status FROM users WHERE user_id = %s::uuid",
            (user_id,),
        )
        existing = cur.fetchone()
        if existing is None:
            raise UserNotFoundError(f"ユーザーが存在しない: {user_id}")

        if disable:
            if existing["status"] == "disabled":
                raise UserStateError("既に無効化されている")
            cur.execute(
                """
                UPDATE users
                SET status = 'disabled', updated_at = now()
                WHERE user_id = %s::uuid
                RETURNING
                  user_id::text,
                  email,
                  display_name,
                  role,
                  status,
                  kelly_bankroll_jpy,
                  max_bet_per_race_jpy,
                  max_bet_per_day_jpy,
                  created_at,
                  last_login_at
                """,
                (user_id,),
            )
        elif display_name is not None:
            name = display_name.strip()
            if not name:
                msg = "display_name が空"
                raise ValueError(msg)
            cur.execute(
                """
                UPDATE users
                SET display_name = %s, updated_at = now()
                WHERE user_id = %s::uuid
                RETURNING
                  user_id::text,
                  email,
                  display_name,
                  role,
                  status,
                  kelly_bankroll_jpy,
                  max_bet_per_race_jpy,
                  max_bet_per_day_jpy,
                  created_at,
                  last_login_at
                """,
                (name, user_id),
            )
        else:
            msg = "更新項目がない"
            raise ValueError(msg)

        row = cur.fetchone()
        if row is None:
            msg = "更新後に行が取得できない"
            raise RuntimeError(msg)
        conn.commit()
    return _row_to_admin_user(row)
