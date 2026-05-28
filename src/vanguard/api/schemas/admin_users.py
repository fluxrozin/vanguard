"""管理者向けユーザー API スキーマ."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class AdminUserItem(BaseModel):
    """ユーザー台帳の1行."""

    user_id: str
    email: str
    display_name: str
    role: Literal["admin", "member"]
    status: Literal["pending", "active", "disabled"]
    kelly_bankroll_jpy: int = Field(ge=1)
    max_bet_per_race_jpy: int = Field(ge=100)
    max_bet_per_day_jpy: int = Field(ge=100)
    created_at: datetime
    last_login_at: datetime | None = None


class AdminUserListResponse(BaseModel):
    """ユーザー一覧."""

    users: list[AdminUserItem]


class AdminUserApproveRequest(BaseModel):
    """承認リクエスト — 初期予算と任意の role."""

    kelly_bankroll_jpy: int = Field(ge=1)
    max_bet_per_race_jpy: int = Field(ge=100)
    max_bet_per_day_jpy: int = Field(ge=100)
    role: Literal["admin", "member"] | None = None


class AdminUserPatchRequest(BaseModel):
    """表示名更新または無効化."""

    display_name: str | None = Field(default=None, min_length=1, max_length=200)
    disable: bool = False
