"""認証コンテキストと定数.

ログイン権限 ``UserRole`` は **admin** / **member** の 2 種類のみである。

- ``member``: 一般ユーザー — 自分の予算・予測・設定のみ
- ``admin``: 管理者 — ユーザー承認、Dev UI、実験機能、週次 CLI、コード変更を兼ねる

運用者・開発者は別ロールではなく、管理者が担う作業区分である。
正本: ``docs/spec/system-design.md`` §7.4.1 · ``docs/spec/webui-guide.md`` §7.9.1
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

UserRole = Literal["admin", "member"]
UserStatus = Literal["pending", "active", "disabled"]

AUTH_HEADER = "X-Vanguard-Auth"
INTERNAL_SECRET_HEADER = "X-Vanguard-Internal-Secret"
AUTH_SKEW_SECONDS = 60


@dataclass(frozen=True, slots=True)
class UserContext:
    """FastAPI request.state.user に載せる認証済みユーザー."""

    user_id: str
    email: str
    role: UserRole
    status: UserStatus


@dataclass(frozen=True, slots=True)
class DevBypassUser:
    """開発用 auth bypass 固定ユーザー."""

    user_id: str = "00000000-0000-4000-8000-000000000001"
    email: str = "dev@vanguard.local"
    role: UserRole = "admin"
    status: UserStatus = "active"

    def to_context(self) -> UserContext:
        return UserContext(
            user_id=self.user_id,
            email=self.email,
            role=self.role,
            status=self.status,
        )
