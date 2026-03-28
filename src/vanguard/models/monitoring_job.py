"""週次運用ジョブ API 向けモデル."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class WeeklyPipelineJobRequest(BaseModel):
    """週次パイプライン起動リクエスト."""

    week_label: str = Field(
        ...,
        description="週識別子 (例: 2026w12)",
        pattern=r"^\d{4}w\d{2}$",
    )
    run_config_path: str = Field(
        ...,
        description="meta_model_runner 用 TOML (リポジトリ相対、configs/backtest/ 配下)",
    )
    confirmed_odds_source: str = Field(
        ...,
        description="確定オッズ CSV (リポジトリ相対、artifacts/confirmed_odds/ 配下)",
    )
    count_for_cg1: bool = Field(default=True, description="指定時のみ CG-1 累積へ加算する")


class WeeklyPipelineJobAccepted(BaseModel):
    """週次パイプライン受理レスポンス."""

    job_id: str


class WeeklyPipelineJobStatusResponse(BaseModel):
    """週次パイプラインジョブ状態."""

    job_id: str
    job_kind: Literal["weekly_pipeline"]
    status: Literal["running", "succeeded", "failed"]
    week_label: str
    started_at: str
    finished_at: str | None = None
    exit_code: int | None = None
    command: list[str] = Field(default_factory=list)
    log_tail: str | None = Field(default=None, description="標準出力・標準エラー末尾 (最大約 8KiB)")
