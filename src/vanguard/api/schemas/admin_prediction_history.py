"""管理者向け予測履歴削除 API スキーマ."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AdminPredictionHistoryPurgeResponse(BaseModel):
    """予測履歴一括削除の結果."""

    user_id: str | None = Field(
        default=None,
        description="対象 user_id。全ユーザー削除時は null",
    )
    pro_race_dirs_removed: int = 0
    pro_snapshots_removed: int = 0
    legacy_pro_race_dirs_removed: int = 0
    legacy_pro_snapshots_removed: int = 0
    play_sessions_cleared: int = 0
    play_snapshots_removed: int = 0
    total_snapshots_removed: int = 0
    failed_paths: list[str] = Field(default_factory=list)
