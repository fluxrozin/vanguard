"""自分のプロフィール API スキーマ."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class MeResponse(BaseModel):
    """認証ユーザーのプロフィール."""

    user_id: str
    email: str
    display_name: str
    role: Literal["admin", "member"]
    status: Literal["pending", "active", "disabled"]
    kelly_bankroll_jpy: int = Field(ge=1)
    max_bet_per_race_jpy: int = Field(ge=100)
    max_bet_per_day_jpy: int = Field(ge=100)


class MePatchRequest(BaseModel):
    """自分のプロフィール更新（表示名のみ）."""

    display_name: str = Field(min_length=1, max_length=200)
