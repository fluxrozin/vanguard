"""Dev API 契約 (prediction モデル依存 — dev_debug から import しない)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from vanguard.models.dev_inspection import RaceDevInspectionResponse
from vanguard.models.prediction import LatestPredictionResponse


class DevPredictDryRunResponse(BaseModel):
    """dry-run 予測結果 (スナップショット未保存)."""

    dry_run: bool = True
    prediction: LatestPredictionResponse = Field(description="dry-run 予測 (dev_debug 付き)")
    inspection: RaceDevInspectionResponse = Field(
        description="dry-run 予測に基づく Dev 監査 (DB 未保存版)",
    )
