"""自分のプロフィール API."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from vanguard.api.schemas.me import MePatchRequest, MeResponse
from vanguard.app_db.users import (
    AdminUserRow,
    UserNotFoundError,
    get_admin_user_by_id,
    patch_user_admin,
)
from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user

router = APIRouter(prefix="/me", tags=["me"])


def _to_me_response(row: AdminUserRow) -> MeResponse:
    return MeResponse(
        user_id=row.user_id,
        email=row.email,
        display_name=row.display_name,
        role=row.role,
        status=row.status,
        kelly_bankroll_jpy=row.kelly_bankroll_jpy,
        max_bet_per_race_jpy=row.max_bet_per_race_jpy,
        max_bet_per_day_jpy=row.max_bet_per_day_jpy,
    )


def _load_me(user: UserContext) -> MeResponse:
    row = get_admin_user_by_id(user.user_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": "ユーザーが存在しない"},
        )
    return _to_me_response(row)


@router.get("", response_model=MeResponse)
def get_me(user: Annotated[UserContext, Depends(get_current_user)]) -> MeResponse:
    """自分のプロフィールを返す. pending も可."""
    return _load_me(user)


@router.patch("", response_model=MeResponse)
def patch_me(
    body: MePatchRequest,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> MeResponse:
    """自分の表示名を更新する. pending / active 向け."""
    try:
        row = patch_user_admin(
            user_id=user.user_id,
            display_name=body.display_name,
            disable=False,
        )
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": str(e.message or e)},
        ) from e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "VALIDATION_ERROR", "message": str(e)},
        ) from e
    return _to_me_response(row)
