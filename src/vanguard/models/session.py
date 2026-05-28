"""PRO / PLAY セッションコンテキスト (P17 Stage 1)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SessionMode = Literal["pro", "play"]
PlayRaceDecisionStatus = Literal["pending", "committed", "passed"]
PlayRaceStance = Literal["normal", "all_in"]

PLAY_RACE_BUDGET_RATIO = 0.30


class SessionContext(BaseModel):
    """予測・集計の vessel コンテキスト."""

    session_mode: SessionMode = Field(default="pro", description="本格モード (pro) または遊びモード (play)")
    play_session_id: str | None = Field(
        default=None,
        description="session_mode=play 時に必須。PLAY セッション ID",
    )


class PlayRaceDecision(BaseModel):
    """PLAY 1 レースの分析→購入確定状態."""

    race_id: str
    prediction_version: str
    status: PlayRaceDecisionStatus
    spent_jpy: int = Field(default=0, ge=0, description="committed 時の控除額")
    updated_at: str


class PlaySessionRecord(BaseModel):
    """PLAY mode セッション状態."""

    session_id: str
    owner_user_id: str | None = Field(
        default=None,
        description="セッション所有者 (OAuth user_id)。未設定はマルチユーザー化前のレガシー",
    )
    initial_budget_jpy: int = Field(ge=100)
    remaining_budget_jpy: int = Field(ge=0)
    created_at: str
    updated_at: str
    session_mode: Literal["play"] = "play"
    race_decisions: dict[str, PlayRaceDecision] = Field(
        default_factory=dict,
        description="race_id -> 分析・購入確定状態 (pending / committed / passed)",
    )
