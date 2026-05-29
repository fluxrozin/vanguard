"""PLAY mode セッション API (P17 Stage 1)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user
from vanguard.models.prediction import (
    LatestPredictionResponse,
    PredictionEvaluationResponse,
    PredictionSnapshotDeleteResponse,
    PredictionSnapshotListItem,
)
from vanguard.models.session import PlaySessionRecord
from vanguard.services.evaluation_snapshot_store import read_play_evaluation_snapshot
from vanguard.services.play_session_service import (
    PlaySessionServiceError,
    commit_play_race_purchase,
    create_play_session,
    get_latest_play_prediction,
    get_play_prediction_by_version,
    list_play_prediction_snapshots,
    pass_play_race_purchase,
    remove_all_play_prediction_snapshots,
    remove_play_prediction_snapshot,
    require_play_session_for_user,
)
from vanguard.services.prediction_evaluation_service import (
    enrich_play_prediction_snapshot_list,
    ensure_play_prediction_evaluations,
)

router = APIRouter(tags=["play-sessions"])


class PlaySessionStartRequest(BaseModel):
    """PLAY セッション開始リクエスト."""

    initial_budget_jpy: int = Field(ge=100, description="今日の遊び予算 (円)")


class PlayRaceDecisionRequest(BaseModel):
    """PLAY 1 レースの購入確定 / 見送り確定リクエスト."""

    race_id: str = Field(min_length=1, description="レース ID")
    prediction_version: str = Field(min_length=1, description="対象予測バージョン")


def _play_service_http_error(exc: PlaySessionServiceError) -> HTTPException:
    status_code = status.HTTP_400_BAD_REQUEST
    if exc.code == "PLAY_SESSION_NOT_FOUND":
        status_code = status.HTTP_404_NOT_FOUND
    elif exc.code in ("PLAY_RACE_ALREADY_RESOLVED", "PLAY_PREDICTION_HISTORY_LOCKED"):
        status_code = status.HTTP_409_CONFLICT
    return HTTPException(
        status_code=status_code,
        detail={
            "code": exc.code,
            "message": exc.message,
        },
    )


def _require_owned_play_session(*, session_id: str, user: UserContext) -> PlaySessionRecord:
    try:
        return require_play_session_for_user(session_id=session_id, user_id=user.user_id)
    except PlaySessionServiceError as exc:
        raise _play_service_http_error(exc) from exc


@router.post("/play/sessions", response_model=PlaySessionRecord, status_code=status.HTTP_201_CREATED)
def start_play_session(
    body: PlaySessionStartRequest,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PlaySessionRecord:
    """PLAY セッションを開始する."""
    return create_play_session(owner_user_id=user.user_id, initial_budget_jpy=body.initial_budget_jpy)


@router.get("/play/sessions/{session_id}", response_model=PlaySessionRecord)
def fetch_play_session(
    session_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PlaySessionRecord:
    """PLAY セッション状態を取得する."""
    return _require_owned_play_session(session_id=session_id, user=user)


@router.get(
    "/play/sessions/{session_id}/races/{race_id}/prediction/snapshots",
    response_model=list[PredictionSnapshotListItem],
)
def fetch_play_prediction_snapshots(
    session_id: str,
    race_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> list[PredictionSnapshotListItem]:
    """PLAY セッション内の保存済み予測スナップショット一覧を返す (新しい順)."""
    _require_owned_play_session(session_id=session_id, user=user)
    rows = list_play_prediction_snapshots(session_id=session_id, race_id=race_id)
    return enrich_play_prediction_snapshot_list(
        session_id=session_id,
        race_id=race_id,
        rows=rows,
    )


@router.delete(
    "/play/sessions/{session_id}/races/{race_id}/prediction/snapshots",
    response_model=PredictionSnapshotDeleteResponse,
)
def delete_all_play_prediction_snapshots_endpoint(
    session_id: str,
    race_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PredictionSnapshotDeleteResponse:
    """PLAY セッション内の当該レース予測履歴をすべて削除する."""
    return _delete_all_play_prediction_snapshots(session_id=session_id, race_id=race_id, user=user)


@router.post(
    "/play/sessions/{session_id}/races/{race_id}/prediction/snapshots/delete",
    response_model=PredictionSnapshotDeleteResponse,
)
def delete_all_play_prediction_snapshots_post_endpoint(
    session_id: str,
    race_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PredictionSnapshotDeleteResponse:
    """PLAY セッション内の当該レース予測履歴をすべて削除する (DELETE 非対応プロキシ向け)."""
    return _delete_all_play_prediction_snapshots(session_id=session_id, race_id=race_id, user=user)


def _delete_all_play_prediction_snapshots(
    *,
    session_id: str,
    race_id: str,
    user: UserContext,
) -> PredictionSnapshotDeleteResponse:
    _require_owned_play_session(session_id=session_id, user=user)
    try:
        deleted_versions = remove_all_play_prediction_snapshots(session_id=session_id, race_id=race_id)
    except PlaySessionServiceError as exc:
        raise _play_service_http_error(exc) from exc
    return PredictionSnapshotDeleteResponse(
        race_id=race_id,
        deleted_count=len(deleted_versions),
        deleted_versions=deleted_versions,
    )


@router.delete(
    "/play/sessions/{session_id}/races/{race_id}/prediction/{prediction_version}",
    response_model=PredictionSnapshotDeleteResponse,
)
def delete_play_prediction_snapshot_endpoint(
    session_id: str,
    race_id: str,
    prediction_version: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PredictionSnapshotDeleteResponse:
    """PLAY セッション内の指定版予測履歴を削除する."""
    return _delete_play_prediction_snapshot(
        session_id=session_id,
        race_id=race_id,
        prediction_version=prediction_version,
        user=user,
    )


@router.post(
    "/play/sessions/{session_id}/races/{race_id}/prediction/{prediction_version}/delete",
    response_model=PredictionSnapshotDeleteResponse,
)
def delete_play_prediction_snapshot_post_endpoint(
    session_id: str,
    race_id: str,
    prediction_version: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PredictionSnapshotDeleteResponse:
    """PLAY セッション内の指定版予測履歴を削除する (DELETE 非対応プロキシ向け)."""
    return _delete_play_prediction_snapshot(
        session_id=session_id,
        race_id=race_id,
        prediction_version=prediction_version,
        user=user,
    )


def _delete_play_prediction_snapshot(
    *,
    session_id: str,
    race_id: str,
    prediction_version: str,
    user: UserContext,
) -> PredictionSnapshotDeleteResponse:
    _require_owned_play_session(session_id=session_id, user=user)
    try:
        deleted = remove_play_prediction_snapshot(
            session_id=session_id,
            race_id=race_id,
            prediction_version=prediction_version,
        )
    except PlaySessionServiceError as exc:
        raise _play_service_http_error(exc) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_PREDICTION_VERSION",
                "message": str(exc),
                "details": {
                    "session_id": session_id,
                    "race_id": race_id,
                    "prediction_version": prediction_version,
                },
            },
        ) from exc
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PREDICTION_NOT_FOUND",
                "message": "指定予測が存在しない",
                "details": {
                    "session_id": session_id,
                    "race_id": race_id,
                    "prediction_version": prediction_version,
                },
            },
        )
    return PredictionSnapshotDeleteResponse(
        race_id=race_id,
        deleted_count=1,
        deleted_versions=[prediction_version],
    )


@router.get(
    "/play/sessions/{session_id}/races/{race_id}/prediction/latest",
    response_model=LatestPredictionResponse,
)
def fetch_latest_play_prediction(
    session_id: str,
    race_id: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> LatestPredictionResponse:
    """PLAY セッション内の直近予測結果を取得する."""
    _require_owned_play_session(session_id=session_id, user=user)
    latest = get_latest_play_prediction(session_id=session_id, race_id=race_id)
    if latest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PREDICTION_NOT_FOUND",
                "message": "直近予測が存在しない",
                "details": {"session_id": session_id, "race_id": race_id},
            },
        )
    return latest


@router.get(
    "/play/sessions/{session_id}/races/{race_id}/prediction/{prediction_version}",
    response_model=LatestPredictionResponse,
)
def fetch_play_prediction_by_version(
    session_id: str,
    race_id: str,
    prediction_version: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> LatestPredictionResponse:
    """PLAY セッション内の指定バージョン予測結果を取得する."""
    _require_owned_play_session(session_id=session_id, user=user)
    prediction = get_play_prediction_by_version(
        session_id=session_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if prediction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PREDICTION_NOT_FOUND",
                "message": "指定予測が存在しない",
                "details": {
                    "session_id": session_id,
                    "race_id": race_id,
                    "prediction_version": prediction_version,
                },
            },
        )
    return prediction


@router.get(
    "/play/sessions/{session_id}/races/{race_id}/prediction/{prediction_version}/evaluation",
    response_model=PredictionEvaluationResponse,
)
def fetch_play_stored_prediction_evaluation(
    session_id: str,
    race_id: str,
    prediction_version: str,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PredictionEvaluationResponse:
    """PLAY セッション内の保存済み評価結果を返す (未保存時は 404)."""
    _require_owned_play_session(session_id=session_id, user=user)
    ensure_play_prediction_evaluations(session_id=session_id, race_id=race_id)
    stored = read_play_evaluation_snapshot(
        session_id=session_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if stored is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "EVALUATION_NOT_FOUND",
                "message": "保存済み評価が存在しない",
                "details": {
                    "session_id": session_id,
                    "race_id": race_id,
                    "prediction_version": prediction_version,
                },
            },
        )
    return stored


@router.post("/play/sessions/{session_id}/purchase", response_model=PlaySessionRecord)
def purchase_play_race(
    session_id: str,
    body: PlayRaceDecisionRequest,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PlaySessionRecord:
    """BET 予測に対する購入を確定し、推奨額分を残額から控除する."""
    _require_owned_play_session(session_id=session_id, user=user)
    try:
        return commit_play_race_purchase(
            session_id=session_id,
            race_id=body.race_id,
            prediction_version=body.prediction_version,
        )
    except PlaySessionServiceError as exc:
        raise _play_service_http_error(exc) from exc


@router.post("/play/sessions/{session_id}/pass", response_model=PlaySessionRecord)
def pass_play_race(
    session_id: str,
    body: PlayRaceDecisionRequest,
    user: Annotated[UserContext, Depends(get_current_user)],
) -> PlaySessionRecord:
    """BET 予測を見送り確定する. 残額は控除しない."""
    _require_owned_play_session(session_id=session_id, user=user)
    try:
        return pass_play_race_purchase(
            session_id=session_id,
            race_id=body.race_id,
            prediction_version=body.prediction_version,
        )
    except PlaySessionServiceError as exc:
        raise _play_service_http_error(exc) from exc
