"""Dev UI 専用 debug フィールド (§9.11.8 Dev-4)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class PredictionTicketDevDebug(BaseModel):
    """券種別 EV / 推奨額の Dev 向け内訳."""

    bet_type: str
    horse_number: int
    horse_number_2: int | None = None
    horse_number_3: int | None = None
    confidence: float
    expected_return_index: float
    recommended_bet_unit: int
    ev_threshold_eri: float | None = Field(
        default=None,
        description="当該券種の ERI 閾値 (params.ev_threshold_* + 1.0)",
    )
    meets_ev_threshold: bool | None = None


class PredictionDevDebug(BaseModel):
    """予測 GET レスポンスに付与する Dev 専用内部数値."""

    decision_score_threshold: float = Field(
        description="PortfolioParams.decision_score_threshold (本番設定)",
    )
    ev_threshold_raw_by_bet_type: dict[str, float] = Field(
        default_factory=dict,
        description="PortfolioParams.ev_threshold_* (生 EV 閾値)",
    )
    ev_threshold_eri_by_bet_type: dict[str, float] = Field(
        default_factory=dict,
        description="券種別 ERI 閾値 (= raw + 1.0)",
    )
    staking_mode: str | None = None
    kelly_fraction: float | None = None
    bet_size_scale_effective: float | None = Field(
        default=None,
        description="runtime override の temporary bet_size_scale 等",
    )
    gate_reason_tokens: list[str] = Field(
        default_factory=list,
        description="NO_BET 時に推定した Portfolio 内部ゲートトークン",
    )
    portfolio_config_path: str | None = None
    runtime_override_path: str | None = None
    ticket_debug: list[PredictionTicketDevDebug] = Field(default_factory=list)
    reference_ticket_debug: list[PredictionTicketDevDebug] = Field(default_factory=list)


class PortfolioBudgetDevDebug(BaseModel):
    """GET /api/portfolio/budget の Dev 向け追加内訳."""

    budget_profile_raw: dict[str, Any] = Field(default_factory=dict)
    runtime_override_raw: dict[str, Any] = Field(default_factory=dict)
    portfolio_params_snapshot: dict[str, Any] = Field(
        default_factory=dict,
        description="PortfolioParams の主要フィールドスナップショット",
    )
