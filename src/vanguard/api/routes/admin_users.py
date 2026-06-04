"""管理者向けユーザー台帳 API."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from vanguard.api.routes.admin_prediction_history import admin_prediction_history_purge_response
from vanguard.api.schemas.admin_prediction_history import AdminPredictionHistoryPurgeResponse
from vanguard.api.schemas.admin_users import (
    AdminUserApproveRequest,
    AdminUserItem,
    AdminUserListResponse,
    AdminUserPatchRequest,
)
from vanguard.app_db.users import (
    AdminUserRow,
    UserNotFoundError,
    UserStateError,
    approve_user,
    get_admin_user_by_id,
    list_admin_users,
    patch_user_admin,
    reject_user,
)
from vanguard.auth.context import UserContext, UserStatus
from vanguard.auth.deps import require_active_admin
from vanguard.services.admin_prediction_history_purge import purge_prediction_history_for_user
from vanguard.services.prediction_snapshot_store import validate_user_id

router = APIRouter(prefix="/admin/users", tags=["admin-users"])


def _to_item(row: AdminUserRow) -> AdminUserItem:
    """AdminUserRow を API モデルへ変換する."""
    return AdminUserItem(
        user_id=row.user_id,
        email=row.email,
        display_name=row.display_name,
        role=row.role,
        status=row.status,
        kelly_bankroll_jpy=row.kelly_bankroll_jpy,
        max_bet_per_race_jpy=row.max_bet_per_race_jpy,
        max_bet_per_day_jpy=row.max_bet_per_day_jpy,
        created_at=row.created_at,
        last_login_at=row.last_login_at,
    )


def _validate_user_id_path(user_id: str) -> None:
    """パスパラメータ ``user_id`` を UUID 形式で検証する (m-A7)."""
    try:
        validate_user_id(user_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "VALIDATION_ERROR", "message": str(exc)},
        ) from exc


def _ensure_user_exists_for_purge(user_id: str) -> None:
    _validate_user_id_path(user_id)
    if get_admin_user_by_id(user_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": f"ユーザーが存在しない: {user_id}"},
        )


@router.get("", response_model=AdminUserListResponse)
def get_admin_users(
    _admin: Annotated[UserContext, Depends(require_active_admin)],
    status_filter: Annotated[UserStatus | None, Query(alias="status")] = None,
) -> AdminUserListResponse:
    """ユーザー一覧を返す."""
    rows = list_admin_users(status=status_filter)
    return AdminUserListResponse(users=[_to_item(row) for row in rows])


@router.post("/{user_id}/approve", response_model=AdminUserItem)
def post_approve_user(
    user_id: str,
    body: AdminUserApproveRequest,
    _admin: Annotated[UserContext, Depends(require_active_admin)],
) -> AdminUserItem:
    """pending ユーザーを承認する."""
    _validate_user_id_path(user_id)
    try:
        row = approve_user(
            user_id=user_id,
            kelly_bankroll_jpy=body.kelly_bankroll_jpy,
            max_bet_per_race_jpy=body.max_bet_per_race_jpy,
            max_bet_per_day_jpy=body.max_bet_per_day_jpy,
            role=body.role,
        )
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": str(e.message or e)},
        ) from e
    except UserStateError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "USER_STATE_INVALID", "message": str(e.message or e)},
        ) from e
    return _to_item(row)


@router.post("/{user_id}/reject", response_model=AdminUserItem)
def post_reject_user(
    user_id: str,
    _admin: Annotated[UserContext, Depends(require_active_admin)],
) -> AdminUserItem:
    """pending ユーザーを拒否 (disabled) する."""
    _validate_user_id_path(user_id)
    try:
        row = reject_user(user_id=user_id)
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": str(e.message or e)},
        ) from e
    except UserStateError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "USER_STATE_INVALID", "message": str(e.message or e)},
        ) from e
    return _to_item(row)


@router.patch("/{user_id}", response_model=AdminUserItem)
def patch_admin_user(
    user_id: str,
    body: AdminUserPatchRequest,
    _admin: Annotated[UserContext, Depends(require_active_admin)],
) -> AdminUserItem:
    """表示名を更新するか、ユーザーを無効化する."""
    _validate_user_id_path(user_id)
    try:
        row = patch_user_admin(
            user_id=user_id,
            display_name=body.display_name,
            disable=body.disable,
        )
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "USER_NOT_FOUND", "message": str(e.message or e)},
        ) from e
    except UserStateError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "USER_STATE_INVALID", "message": str(e.message or e)},
        ) from e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "VALIDATION_ERROR", "message": str(e)},
        ) from e
    return _to_item(row)


@router.delete("/{user_id}/prediction-history", response_model=AdminPredictionHistoryPurgeResponse)
def delete_user_prediction_history(
    user_id: str,
    _admin: Annotated[UserContext, Depends(require_active_admin)],
) -> AdminPredictionHistoryPurgeResponse:
    """指定ユーザーの PRO / PLAY 予測履歴をすべて削除する."""
    _ensure_user_exists_for_purge(user_id)
    return admin_prediction_history_purge_response(purge_prediction_history_for_user(user_id=user_id))


@router.post("/{user_id}/prediction-history/delete", response_model=AdminPredictionHistoryPurgeResponse)
def post_delete_user_prediction_history(
    user_id: str,
    _admin: Annotated[UserContext, Depends(require_active_admin)],
) -> AdminPredictionHistoryPurgeResponse:
    """指定ユーザーの予測履歴を削除する (DELETE 非対応プロキシ向け)."""
    _ensure_user_exists_for_purge(user_id)
    return admin_prediction_history_purge_response(purge_prediction_history_for_user(user_id=user_id))
