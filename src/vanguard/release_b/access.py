"""Release B admin-only アクセス制御."""

from __future__ import annotations

from fastapi import HTTPException, status

from vanguard.auth.context import UserContext
from vanguard.config import settings_api


def release_b_feature_enabled() -> bool:
    """Release B experimental が有効か (本番 flag とは独立)."""
    return bool(settings_api.release_b_experimental_enabled)


def assert_release_b_admin_access(user: UserContext) -> None:
    """admin active ユーザーのみ Release B を許可する."""
    if not release_b_feature_enabled():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "RELEASE_B_DISABLED", "message": "Release B experimental は無効"},
        )
    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "USER_PENDING", "message": "承認待ちのため利用不可"},
        )
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "ADMIN_REQUIRED", "message": "Release B は admin のみ"},
        )
