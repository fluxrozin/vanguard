"""PLAY mode セッション API (P17 Stage 1)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from vanguard.models.prediction import LatestPredictionResponse, PredictionSnapshotListItem
from vanguard.models.session import PlaySessionRecord
from vanguard.services.play_session_service import (
    PlaySessionServiceError,
    commit_play_race_purchase,
    create_play_session,
    get_latest_play_prediction,
    get_play_prediction_by_version,
    list_play_prediction_snapshots,
    load_play_session,
    pass_play_race_purchase,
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
    elif exc.code == "PLAY_RACE_ALREADY_RESOLVED":
        status_code = status.HTTP_409_CONFLICT
    return HTTPException(
        status_code=status_code,
        detail={
            "code": exc.code,
            "message": exc.message,
        },
    )


@router.post("/play/sessions", response_model=PlaySessionRecord, status_code=status.HTTP_201_CREATED)
def start_play_session(body: PlaySessionStartRequest) -> PlaySessionRecord:
    """PLAY セッションを開始する."""
    return create_play_session(initial_budget_jpy=body.initial_budget_jpy)


@router.get("/play/sessions/{session_id}", response_model=PlaySessionRecord)
def fetch_play_session(session_id: str) -> PlaySessionRecord:
    """PLAY セッション状態を取得する."""
    record = load_play_session(session_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PLAY_SESSION_NOT_FOUND",
                "message": "PLAY セッションが存在しない",
                "details": {"session_id": session_id},
            },
        )
    return record


@router.get(
    "/play/sessions/{session_id}/races/{race_id}/prediction/snapshots",
    response_model=list[PredictionSnapshotListItem],
)
def fetch_play_prediction_snapshots(session_id: str, race_id: str) -> list[PredictionSnapshotListItem]:
    """PLAY セッション内の保存済み予測スナップショット一覧を返す (新しい順)."""
    if load_play_session(session_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PLAY_SESSION_NOT_FOUND",
                "message": "PLAY セッションが存在しない",
                "details": {"session_id": session_id},
            },
        )
    return list_play_prediction_snapshots(session_id=session_id, race_id=race_id)


@router.get(
    "/play/sessions/{session_id}/races/{race_id}/prediction/latest",
    response_model=LatestPredictionResponse,
)
def fetch_latest_play_prediction(session_id: str, race_id: str) -> LatestPredictionResponse:
    """PLAY セッション内の直近予測結果を取得する."""
    if load_play_session(session_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PLAY_SESSION_NOT_FOUND",
                "message": "PLAY セッションが存在しない",
                "details": {"session_id": session_id},
            },
        )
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
) -> LatestPredictionResponse:
    """PLAY セッション内の指定バージョン予測結果を取得する."""
    if load_play_session(session_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PLAY_SESSION_NOT_FOUND",
                "message": "PLAY セッションが存在しない",
                "details": {"session_id": session_id},
            },
        )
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


@router.post("/play/sessions/{session_id}/purchase", response_model=PlaySessionRecord)
def purchase_play_race(session_id: str, body: PlayRaceDecisionRequest) -> PlaySessionRecord:
    """BET 予測に対する購入を確定し、推奨額分を残額から控除する."""
    try:
        return commit_play_race_purchase(
            session_id=session_id,
            race_id=body.race_id,
            prediction_version=body.prediction_version,
        )
    except PlaySessionServiceError as exc:
        raise _play_service_http_error(exc) from exc


@router.post("/play/sessions/{session_id}/pass", response_model=PlaySessionRecord)
def pass_play_race(session_id: str, body: PlayRaceDecisionRequest) -> PlaySessionRecord:
    """BET 予測を見送り確定する. 残額は控除しない."""
    try:
        return pass_play_race_purchase(
            session_id=session_id,
            race_id=body.race_id,
            prediction_version=body.prediction_version,
        )
    except PlaySessionServiceError as exc:
        raise _play_service_http_error(exc) from exc
