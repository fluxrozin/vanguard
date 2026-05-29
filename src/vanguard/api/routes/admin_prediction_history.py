"""管理者向け予測履歴一括削除 API."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from vanguard.api.schemas.admin_prediction_history import AdminPredictionHistoryPurgeResponse
from vanguard.auth.context import UserContext
from vanguard.auth.deps import require_active_admin
from vanguard.services.admin_prediction_history_purge import (
    AdminPredictionHistoryPurgeResult,
    purge_prediction_history_all_users,
)

router = APIRouter(prefix="/admin/prediction-history", tags=["admin-prediction-history"])


def admin_prediction_history_purge_response(
    result: AdminPredictionHistoryPurgeResult,
) -> AdminPredictionHistoryPurgeResponse:
    if result.failed_paths:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "PREDICTION_HISTORY_PURGE_FAILED",
                "message": "一部の予測履歴を削除できなかった",
                "details": {"failed_paths": result.failed_paths},
            },
        )
    return AdminPredictionHistoryPurgeResponse(
        user_id=result.user_id,
        pro_race_dirs_removed=result.pro_race_dirs_removed,
        pro_snapshots_removed=result.pro_snapshots_removed,
        legacy_pro_race_dirs_removed=result.legacy_pro_race_dirs_removed,
        legacy_pro_snapshots_removed=result.legacy_pro_snapshots_removed,
        play_sessions_cleared=result.play_sessions_cleared,
        play_snapshots_removed=result.play_snapshots_removed,
        total_snapshots_removed=result.total_snapshots_removed,
        failed_paths=result.failed_paths,
    )


@router.delete("", response_model=AdminPredictionHistoryPurgeResponse)
def delete_all_users_prediction_history(
    _admin: Annotated[UserContext, Depends(require_active_admin)],
) -> AdminPredictionHistoryPurgeResponse:
    """全ユーザーの PRO / PLAY 予測履歴を削除する (legacy PRO 含む)."""
    return admin_prediction_history_purge_response(purge_prediction_history_all_users())


@router.post("/delete", response_model=AdminPredictionHistoryPurgeResponse)
def post_delete_all_users_prediction_history(
    _admin: Annotated[UserContext, Depends(require_active_admin)],
) -> AdminPredictionHistoryPurgeResponse:
    """全ユーザーの予測履歴を削除する (DELETE 非対応プロキシ向け)."""
    return admin_prediction_history_purge_response(purge_prediction_history_all_users())
