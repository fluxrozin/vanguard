"""FastAPI 認証 dependency."""

from __future__ import annotations

from fastapi import HTTPException, Request, status

from vanguard.auth.context import UserContext


def get_current_user(request: Request) -> UserContext:
    """``request.state.user`` を返す."""
    user = getattr(request.state, "user", None)
    if not isinstance(user, UserContext):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTH_REQUIRED", "message": "認証が必要"},
        )
    return user


def require_active_admin(request: Request) -> UserContext:
    """active かつ admin のユーザーのみ許可する."""
    user = get_current_user(request)
    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "USER_PENDING", "message": "承認待ちのため利用不可"},
        )
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "ADMIN_REQUIRED", "message": "管理者権限が必要"},
        )
    return user
