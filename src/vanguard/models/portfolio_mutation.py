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
    apply_latest_weekly_kelly: bool = Field(
        default=False,
        description="直近 mvp_weekly JSON の kelly_bankroll_recommendation を適用する (bankroll_adjustment のみ)",
    )
    bet_size_scale: float | None = Field(default=None, ge=0.0, le=1.0, description="一時調整乗数")
    temporary_until: date | None = Field(default=None, description="一時調整の期限 (必須: temporary_guardrail)")

    @model_validator(mode="after")
    def _validate_mutation_request(self) -> PortfolioMutationPreviewRequest:
        if self.mutation_kind == "temporary_guardrail" and self.temporary_until is None:
            msg = "temporary_guardrail では temporary_until が必須である"
            raise ValueError(msg)
        if self.mutation_kind == "temporary_guardrail" and self.bet_size_scale is None:
            msg = "temporary_guardrail では bet_size_scale が必須である"
            raise ValueError(msg)
        if self.apply_latest_weekly_kelly:
            if self.mutation_kind != "bankroll_adjustment":
                msg = "apply_latest_weekly_kelly は bankroll_adjustment のみ利用可能である"
                raise ValueError(msg)
            if self.kelly_bankroll is not None or self.bankroll_delta_jpy is not None:
                msg = "apply_latest_weekly_kelly 時は kelly_bankroll / bankroll_delta_jpy を指定しないこと"
                raise ValueError(msg)
        return self


class WeeklyKellySyncInfo(BaseModel):
    """直近週次 JSON の Kelly 推奨 (mutation プレビュー開示用)."""

    available: bool
    reason: str
    week_label: str | None = None
    recommended_kelly_bankroll_jpy: int | None = None
    realized_profit_week_jpy: int | None = None
    current_kelly_bankroll_jpy: int | None = None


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


class ProRaceTacticStreakRow(BaseModel):
    """戦術別連敗指標 1 行."""

    key: str
    label: str
    max_losing_streak_bets: int | None = None
    max_losing_streak_races: int | None = None
    longest_slump_days: int | None = None


class ProRaceTacticStreakReference(BaseModel):
    """UI-19: 過去検証に基づく戦術別最大連敗・最長低迷."""

    available: bool = False
    reason: str | None = None
    note: str | None = None
    rows: list[ProRaceTacticStreakRow] = Field(default_factory=list)


class PortfolioBudgetSnapshot(BaseModel):
    """PRO 設定 UI 向けの有効予算スナップショット (budget_profile + runtime override)."""

    kelly_bankroll_jpy: int = Field(ge=1, description="有効な総資金 (Kelly 母数)")
    max_bet_per_race_jpy: int = Field(ge=100, description="有効な 1 レース上限")
    max_bet_per_day_jpy: int = Field(ge=100, description="有効な 1 日上限")
    kelly_fraction: float | None = Field(default=None, description="Kelly 分数 (参考)")
    staking_mode: str | None = Field(default=None, description="budget_profile の staking_mode (参考)")
    effective_staking_mode: str | None = Field(
        default=None,
        description="週次ガードレール適用後の staking_mode (halt 時は UI 見送り理由読み替えに使用)",
    )
    guardrail_multiplier: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="週次ガードレール適用後の購入額乗数 (0=購入停止)",
    )
    has_runtime_override: bool = Field(description="runtime override が適用されているか")
    temporary_guardrail_until: str | None = Field(default=None, description="一時調整の期限 (ISO date)")
    temporary_bet_size_scale: float | None = Field(default=None, description="一時調整乗数 (参考)")
    budget_profile_path: str
    runtime_override_path: str | None = Field(default=None, description="override ファイルパス")
    pro_race_tactic_budget_caps: dict[str, int] = Field(
        default_factory=dict,
        description="v3 PRO 戦術ごとの 1 レース予算上限 (standard / conservative / diversify / aggressive / gamble)",
    )
    pro_race_tactic_streak_reference: ProRaceTacticStreakReference | None = Field(
        default=None,
        description="UI-19: 戦術別最大連敗指標 (過去検証・参考。配分は自動変更しない)",
    )
    q4_sealed_pro_race_tactics: list[str] = Field(
        default_factory=list,
        description="Q4 封印中の PRO 戦術 UI キー (選択不可)",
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
    weekly_kelly_sync: WeeklyKellySyncInfo | None = Field(
        default=None,
        description="直近 mvp_weekly の kelly_bankroll_recommendation (bankroll_adjustment 時)",
    )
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
