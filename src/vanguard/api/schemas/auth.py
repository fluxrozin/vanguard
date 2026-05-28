"""認証 API スキーマ."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class UpsertOnLoginRequest(BaseModel):
    """内部 upsert-on-login リクエスト."""

    email: str = Field(min_length=3)
    display_name: str = ""


class UpsertOnLoginResponse(BaseModel):
    """内部 upsert-on-login レスポンス."""

    user_id: str
    email: str
    display_name: str
    role: Literal["admin", "member"]
    status: Literal["pending", "active", "disabled"]


class AuthErrorResponse(BaseModel):
    """認証エラー."""

    code: str
    detail: str
