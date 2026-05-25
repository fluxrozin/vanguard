"""PRO / PLAY セッションコンテキスト (P17 Stage 1)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SessionMode = Literal["pro", "play"]

PLAY_RACE_BUDGET_RATIO = 0.30


class SessionContext(BaseModel):
    """予測・集計の vessel コンテキスト."""

    session_mode: SessionMode = Field(default="pro", description="本格モード (pro) または遊びモード (play)")
    play_session_id: str | None = Field(
        default=None,
        description="session_mode=play 時に必須。PLAY セッション ID",
    )


class PlaySessionRecord(BaseModel):
    """PLAY mode セッション状態."""

    session_id: str
    initial_budget_jpy: int = Field(ge=100)
    remaining_budget_jpy: int = Field(ge=0)
    created_at: str
    updated_at: str
    session_mode: Literal["play"] = "play"
