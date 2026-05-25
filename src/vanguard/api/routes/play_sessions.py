"""PLAY mode セッション API (P17 Stage 1)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from vanguard.models.session import PlaySessionRecord
from vanguard.services.play_session_service import create_play_session, load_play_session

router = APIRouter(tags=["play-sessions"])


class PlaySessionStartRequest(BaseModel):
    """PLAY セッション開始リクエスト."""

    initial_budget_jpy: int = Field(ge=100, description="今日の遊び予算 (円)")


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
