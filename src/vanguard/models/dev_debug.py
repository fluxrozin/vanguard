"""Dev UI 専用 debug フィールド (§9.11.8 Dev-4)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from vanguard.models.dev_inspection import (
    BetRecommendationDecomposition,
    GateWaterfallItem,
    InferencePathStep,
    PredictionDataQualityDebug,
    PredictionModelHealthDebug,
)

EntryCandidateTier = Literal["executable", "reference", "none"]
EntryProbabilitySource = Literal["ml", "pipeline", "odds_implied"]


class EntryHorseDevMetrics(BaseModel):
    """出馬表 Dev 列向け: 1 頭分の予測時点メトリクス."""

    horse_number: int
    win_probability: float | None = Field(
        default=None,
        description="レース内正規化周辺勝率 (ML / パイプライン / オッズ近似)",
    )
    implied_probability: float | None = Field(default=None, description="単勝オッズ暗示確率 (1/odds)")
    model_edge: float | None = Field(default=None, description="win_probability - implied_probability")
    win_eri: float | None = Field(default=None, description="単勝 ERI = win_probability x 調整後オッズ")
    ev: float | None = Field(default=None, description="win_eri - 1")
    meets_ev_threshold: bool | None = Field(default=None, description="win_eri >= ev_threshold_win + 1.0")
    candidate_tier: EntryCandidateTier = Field(default="none", description="EV 閾値前候補の区分")
    win_probability_rank: int | None = Field(default=None, description="レース内 P(勝) 降順ランク")
    win_eri_rank: int | None = Field(default=None, description="レース内 ERI 降順ランク")
    probability_source: EntryProbabilitySource = Field(
        default="odds_implied",
        description="win_probability の算出経路",
    )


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
    entry_metrics_by_horse: dict[int, EntryHorseDevMetrics] = Field(
        default_factory=dict,
        description="全出走馬の Dev 出馬表メトリクス (予測時点固定)",
    )
    data_quality: PredictionDataQualityDebug | None = None
    model_health: PredictionModelHealthDebug | None = None
    gate_waterfall: list[GateWaterfallItem] = Field(default_factory=list)
    batch_sim_gates: list[GateWaterfallItem] = Field(default_factory=list)
    inference_path: list[InferencePathStep] = Field(default_factory=list)
    bet_rating_decomposition: BetRecommendationDecomposition | None = None


class PortfolioBudgetDevDebug(BaseModel):
    """GET /api/portfolio/budget の Dev 向け追加内訳."""

    budget_profile_raw: dict[str, Any] = Field(default_factory=dict)
    runtime_override_raw: dict[str, Any] = Field(default_factory=dict)
    portfolio_params_snapshot: dict[str, Any] = Field(
        default_factory=dict,
        description="PortfolioParams の主要フィールドスナップショット",
    )
