"""ポートフォリオ mutation preview / commit (P17 Stage 1 / Vol.VI §04)."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from vanguard.models.dev_debug import PortfolioBudgetDevDebug

MutationKind = Literal["parameter_change", "bankroll_adjustment", "temporary_guardrail"]


class PortfolioMutationPreviewRequest(BaseModel):
    """影響プレビュー入力."""

    mutation_kind: MutationKind
    max_bet_per_race: int | None = Field(default=None, ge=100)
    max_bet_per_day: int | None = Field(default=None, ge=100)
    kelly_bankroll: int | None = Field(default=None, ge=1)
    bankroll_delta_jpy: int | None = Field(default=None, description="入金 (+) / 出金 (-)")
    bet_size_scale: float | None = Field(default=None, ge=0.0, le=1.0, description="一時調整乗数")
    temporary_until: date | None = Field(default=None, description="一時調整の期限 (必須: temporary_guardrail)")

    @model_validator(mode="after")
    def _validate_temporary_guardrail(self) -> PortfolioMutationPreviewRequest:
        if self.mutation_kind == "temporary_guardrail" and self.temporary_until is None:
            msg = "temporary_guardrail では temporary_until が必須である"
            raise ValueError(msg)
        if self.mutation_kind == "temporary_guardrail" and self.bet_size_scale is None:
            msg = "temporary_guardrail では bet_size_scale が必須である"
            raise ValueError(msg)
        return self


class AdoptionGateRelation(BaseModel):
    """採用ゲート閾値との関係."""

    roi_proxy_corrected_min: float = 1.0
    max_drawdown_min: float = -0.20
    max_drawdown_composite_min: float = -0.30
    n_bets_min: int = 150
    current_max_drawdown: float | None = Field(default=None, description="直近週次の max_drawdown (参考)")
    dd_headroom_jpy: float | None = Field(
        default=None,
        description="1 レース上限増加が DD 余地を圧迫しないかの参考指標",
    )
    within_adoption_gate: bool | None = Field(default=None, description="直近週次が採用ゲート PASS か")


class PortfolioBudgetSnapshot(BaseModel):
    """PRO 設定 UI 向けの有効予算スナップショット (budget_profile + runtime override)."""

    kelly_bankroll_jpy: int = Field(ge=1, description="有効な総資金 (Kelly 母数)")
    max_bet_per_race_jpy: int = Field(ge=100, description="有効な 1 レース上限")
    max_bet_per_day_jpy: int = Field(ge=100, description="有効な 1 日上限")
    kelly_fraction: float | None = Field(default=None, description="Kelly 分数 (参考)")
    staking_mode: str | None = Field(default=None, description="staking_mode (参考)")
    has_runtime_override: bool = Field(description="runtime override が適用されているか")
    temporary_guardrail_until: str | None = Field(default=None, description="一時調整の期限 (ISO date)")
    temporary_bet_size_scale: float | None = Field(default=None, description="一時調整乗数 (参考)")
    budget_profile_path: str
    runtime_override_path: str | None = Field(default=None, description="override ファイルパス")
    pro_race_tactic_budget_caps: dict[str, int] = Field(
        default_factory=dict,
        description="v3 PRO 戦術ごとの 1 レース予算上限 (standard / conservative / diversify / aggressive / gamble)",
    )
    dev_debug: PortfolioBudgetDevDebug | None = Field(
        default=None,
        description="Dev UI 有効時のみ付与する内部数値 (§9.11.8 Dev-4)。通常クライアントには null",
    )


class PortfolioMutationPreviewResponse(BaseModel):
    """影響プレビュー応答 (必須開示 3 項目)."""

    preview_hash: str
    mutation_kind: MutationKind
    max_bet_per_race_before_jpy: int
    max_bet_per_race_after_jpy: int
    max_bet_per_race_delta_jpy: int
    max_bet_per_race_delta_pct: float
    kelly_bankroll_before_jpy: int
    kelly_bankroll_after_jpy: int
    past_4_week_avg_stake_before_jpy: float | None
    past_4_week_avg_stake_after_jpy: float | None
    adoption_gate: AdoptionGateRelation
    expires_at: str


class PortfolioMutationCommitRequest(BaseModel):
    """mutation 確定リクエスト."""

    preview_hash: str = Field(min_length=16)
    mutation_kind: MutationKind


class PortfolioMutationCommitResponse(BaseModel):
    """mutation 確定応答."""

    preview_hash: str
    mutation_kind: MutationKind
    applied_at: str
    runtime_override_path: str
