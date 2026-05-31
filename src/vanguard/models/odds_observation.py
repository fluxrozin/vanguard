"""予測 run 単位の pre-race 単勝オッズ観測契約 (Phase C)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

OddsObservationSource = Literal["history", "anomaly_snapshot"]


class OddsObservation(BaseModel):
    """1 出走馬・1 予測 run における採用 pre-race 単勝オッズ観測."""

    horse_number: int = Field(ge=1)
    odds_value: float = Field(gt=0)
    minutes_before_start: int = Field(ge=0, description="発走前分数 τ")
    source: OddsObservationSource
    data_kbn: str | None = Field(
        default=None,
        description="odds_win_history 由来時のみ (1=中間, 2=前日売最終)",
    )
    announcement_timestamp: datetime | None = None
