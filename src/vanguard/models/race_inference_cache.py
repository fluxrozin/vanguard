"""レース単位推論キャッシュ — ML/候補生成結果 (執行層は per-user)."""

from __future__ import annotations

import datetime

from pydantic import BaseModel, Field

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.odds_observation import OddsObservation
from vanguard.models.prediction import BetType, PredictionTicket, RealtimeMlDiagnostics
from vanguard.models.race import RaceDetail, RaceEntry


class RaceInferenceCache(BaseModel):
    """レース単位で共有する推論結果 (執行・Kelly は含めない)."""

    race_id: str
    race_date: datetime.date | None
    data_version: str
    snapshot_at: str
    detail: RaceDetail
    entry_snapshot: list[RaceEntry]
    odds_observations: list[OddsObservation] = Field(default_factory=list)
    candidate_tickets: list[PredictionTicket]
    source_path: str | None = None
    bet_rating_win_probs: dict[int, float] | None = None
    feature_missing_rate: float | None = None
    fallback_used: bool = False
    realtime_ml_diagnostics: RealtimeMlDiagnostics = Field(default_factory=RealtimeMlDiagnostics)
    computed_minutes_before: int | None = None
    applied_minutes_before: int | None = None
    base_params: PortfolioParams
    show_wide_enabled: bool = True
    grade_special_target: bool = False
    limited_release_mode: bool = False
    ev_thresholds: dict[BetType, float]
    runtime_odds_factor: float = 1.0
    runtime_slippage_rate: float | None = None
    runtime_minute_bucket: str = "default"
    runtime_correction_profile: dict[str, float] | None = None
    budget_override: int | None = None
    max_tickets_override: dict[BetType, int] | None = None
    circuit_open: bool = False
    circuit_no_bet_reason_code: str | None = None
    circuit_no_bet_reason: str | None = None
    allow_fallback_at_build: bool = True
