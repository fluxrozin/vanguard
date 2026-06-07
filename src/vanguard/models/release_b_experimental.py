"""Release B experimental API モデル."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ReleaseBUiLabelsResponse(BaseModel):
    title: str
    subtitle: str
    disclaimer: str
    budget_note: str
    signal_labels_allowed: list[str]
    signal_labels_forbidden: list[str]


class ReleaseBStatusResponse(BaseModel):
    enabled: bool
    release_scope: str
    candidate_id: str
    policy_id: str
    activation_mode: str | None = None
    admin_only_experimental_runtime: str = "inactive"
    manual_purchase_logging: bool = False
    production_activation: bool
    rollback_active: bool
    halted_reason: str | None
    equity_jpy: int
    drawdown_ratio: float
    consecutive_loss_races: int
    ui_labels: ReleaseBUiLabelsResponse


class ReleaseBHorseCandidateRequest(BaseModel):
    horse_number: int
    detection_score_raw: float
    calibrated_score: float
    pre_race_odds_t6: float = Field(ge=1.0)
    pre_race_popularity_t6: int | None = None
    residual_lift: float | None = None


class ReleaseBEvaluateRequest(BaseModel):
    race_id: str
    race_date: str
    horses: list[ReleaseBHorseCandidateRequest]
    dry_run: bool = True


class ReleaseBHorseDecisionResponse(BaseModel):
    horse_number: int
    action: str
    skip_rule_id: str | None
    skip_reason: str | None
    bet_amount_jpy: int
    detection_score_raw: float
    calibrated_score: float
    pre_race_odds_t6: float


class ReleaseBEvaluateResponse(BaseModel):
    race_id: str
    race_date: str
    policy_id: str
    rollback_active: bool
    halted: bool
    halt_reason: str | None
    race_action: str
    horses: list[ReleaseBHorseDecisionResponse]
    total_bet_jpy: int
    daily_stake_after_jpy: int
    equity_jpy: int
    drawdown_ratio: float
    dry_run: bool = True


class ReleaseBRollbackRequest(BaseModel):
    active: bool


class ReleaseBRollbackResponse(BaseModel):
    rollback_active: bool
    halted_reason: str | None


class ReleaseBLogEventResponse(BaseModel):
    events: list[dict[str, object]]


class ReleaseBManualPurchaseRequest(BaseModel):
    race_id: str
    race_date: str
    horse_number: int = Field(ge=1, le=18)
    bet_amount_jpy: int = Field(default=100, ge=100, le=100)
    bet_type: str = "win"
    detection_score_raw: float
    calibrated_score: float
    pre_race_odds_t6: float = Field(ge=1.0)
    pre_race_popularity_t6: int | None = None
    phase: str = Field(default="submitted", pattern="^(submitted|result)$")
    payout_jpy: int | None = Field(default=None, ge=0)
    is_hit: bool | None = None


class ReleaseBManualPurchaseResponse(BaseModel):
    race_id: str
    race_date: str
    horse_number: int
    phase: str
    bet_amount_jpy: int
    daily_stake_after_jpy: int
    equity_jpy: int
    drawdown_ratio: float
    halted: bool
    halt_reason: str | None


class ReleaseBLiveMicroActivationResponse(BaseModel):
    active: bool
    activation_mode: str
    manual_purchase_logging: bool
    real_betting: bool
    production_activation: bool
    admin_only_experimental_runtime: str
    activated_at: str
