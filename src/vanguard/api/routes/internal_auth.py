"""内部認証 API — Next.js Auth.js からのみ呼ばれる."""

from __future__ import annotations

import hmac

from fastapi import APIRouter, Header, HTTPException, status

from vanguard.api.schemas.auth import AuthErrorResponse, UpsertOnLoginRequest, UpsertOnLoginResponse
from vanguard.app_db.users import UserDisabledError, upsert_user_on_login
from vanguard.auth.context import INTERNAL_SECRET_HEADER
from vanguard.config import settings_app_auth

router = APIRouter(prefix="/internal/auth", tags=["internal-auth"])


def _verify_internal_secret(header: str | None) -> None:
    secret = settings_app_auth.internal_auth_secret.strip()
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "AUTH_NOT_CONFIGURED", "detail": "内部認証 secret 未設定"},
        )
    if not header or not header.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTH_REQUIRED", "detail": "内部 secret が必要"},
        )
    if not hmac.compare_digest(header.strip(), secret):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTH_INVALID", "detail": "内部 secret が不正"},
        )


@router.post(
    "/upsert-on-login",
    response_model=UpsertOnLoginResponse,
    responses={
        403: {"model": AuthErrorResponse},
        401: {"model": AuthErrorResponse},
    },
)
def upsert_on_login(
    body: UpsertOnLoginRequest,
    x_vanguard_internal_secret: str | None = Header(default=None, alias=INTERNAL_SECRET_HEADER),
) -> UpsertOnLoginResponse:
    """Google OAuth 成功後にユーザーを upsert する."""
    _verify_internal_secret(x_vanguard_internal_secret)
    try:
        user = upsert_user_on_login(email=body.email, display_name=body.display_name)
    except UserDisabledError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "USER_DISABLED", "detail": str(e.message or e)},
        ) from e

    return UpsertOnLoginResponse(
        user_id=user.user_id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        status=user.status,
    )
