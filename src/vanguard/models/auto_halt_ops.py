"""auto-halt 運用 API モデル (監視・手動解除記録)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AutoHaltReleaseRequest(BaseModel):
    """halt 解除の手動記録 (I7 合議完了後の運用証跡)."""

    review_note: str = Field(min_length=1, description="レビュー・合議の要約")
    triggered_names: list[str] = Field(
        default_factory=list,
        description="解除対象トリガ名。空なら直近 precheck の triggered を採用",
    )


class AutoHaltReleaseResponse(BaseModel):
    """記録済み halt 解除."""

    released_at: str
    released_by: str
    triggered_names: list[str]
    review_note: str


class AutoHaltMonitoringSnapshot(BaseModel):
    """監視専用 auto-halt の最新状態 (自動停止は行わない)."""

    monitoring_only: bool = True
    latest_precheck: dict[str, object] | None = None
    latest_release: AutoHaltReleaseResponse | None = None
