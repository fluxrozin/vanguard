"""サーキットブレーカー monitor_only API モデル."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

BreakerStateName = Literal["NORMAL", "WATCH", "DEFENSIVE", "DEEP", "RECOVERY_PENDING"]
BreakerSeverity = Literal["info", "watch", "defensive", "deep", "recovery"]
MeasuredOn = Literal[
    "shadow_standard",
    "shadow_standard_equity",
    "actual_fallback_stream",
    "model_input_stream",
    "registered_trigger_streams",
]
FallbackMode = Literal["defensive", "deep", "stop", "none"]
ManualOverrideScope = Literal["today_only", "meeting_only", "until_next_evaluation"]
ChecklistStatus = Literal["met", "not_met", "insufficient_observation", "not_available"]
GaugeEligibilityStatus = Literal[
    "met",
    "insufficient_observation",
    "missing_required_inputs",
    "cooldown_active",
    "not_applicable",
    "no_tickets_in_window",
    "not_available",
]
BreakerAuditEventType = Literal[
    "transition",
    "heartbeat",
    "manual_override",
    "flapping",
    "config_change",
    "debug_snapshot",
]


class RegisteredTriggerSpec(BaseModel):
    """登録済みトリガー閾値 (v2)."""

    trigger_id: str
    metric: str
    window: int | None = None
    watch_threshold: float
    fire_threshold: float
    recovery_threshold: float
    minimum_observation_count: int
    cooldown: int
    cooldown_unit: str
    rationale: str
    registered_before_evaluation: bool = True


class PostRecoveryCooldownSpec(BaseModel):
    """復帰直後クールダウン仕様."""

    enabled: bool = True
    unit: Literal["tickets"] = "tickets"
    duration: int = 10
    blocks_same_ticket_refire: bool = True
    blocks_same_race_refire: bool = True
    counts_as_flapping_if_refire_attempted: bool = True


class TriggerDistanceGauge(BaseModel):
    """WATCH 距離ゲージ."""

    trigger_id: str
    metric: str
    value: float | None = None
    watch_threshold: float | None = None
    fire_threshold: float
    recovery_threshold: float | None = None
    distance_pct: float | None = Field(
        default=None,
        description="1=余裕、0=発火",
    )
    eligible: bool
    reason_if_ineligible: str | None = None
    status: GaugeEligibilityStatus = "not_available"
    display_label: str = "計測中"
    minimum_observation_count: int
    current_observation_count: int
    valid_input_count: int | None = None
    required_input_fields: list[str] = Field(default_factory=list)
    missing_input_fields: list[str] = Field(default_factory=list)
    baseline_hit_rate: float | None = None
    uses_predicted_probability: bool | None = None
    cooldown_remaining: int | None = None


class RecoveryChecklistItem(BaseModel):
    """復帰チェックリスト項目."""

    id: str
    label: str
    measured_on: MeasuredOn
    threshold: float | bool | None = None
    current: float | int | bool | None = None
    required: float | int | bool | None = None
    eligible: bool = True
    met: bool
    status: ChecklistStatus = "not_met"
    display_label: str = "未充足"


class ShadowComparisonCandidate(BaseModel):
    """退避候補ごとのシャドウ損益."""

    policy_key: str
    profit_jpy: int | None = None
    available: bool
    reason: str | None = None


class ShadowStreamDiagnostic(BaseModel):
    """標準ストリーム診断."""

    available: bool = True
    n_tickets: int = 0
    n_by_ticket_type: dict[str, int] = Field(default_factory=dict)
    unknown_ticket_type_count: int = 0
    missing_ticket_type_count: int = 0
    stake_jpy: int = 0
    profit_jpy: int | None = None
    accounting_basis: str | None = "scaled_fractional"
    unavailable_reason: str | None = None


class ShadowFilterStreamDiagnostic(BaseModel):
    """フィルタ適用候補の診断."""

    available: bool = True
    n_tickets_before_filter: int = 0
    n_tickets_after_filter: int = 0
    filter_pass_rate: float | None = None
    stake_before_filter_jpy: int = 0
    stake_after_filter_jpy: int = 0
    profit_jpy: int | None = None
    excluded_by_ticket_type: int = 0
    excluded_by_ev_threshold: int = 0
    excluded_by_other: int = 0
    eligible_for_ticket_type_exclusion: int = 0
    eligible_for_ev_exclusion: int = 0
    filter_applied: bool = False
    budget_cap_applied: bool | None = None
    n_races_before: int | None = None
    n_races_after: int | None = None
    stake_ratio_after_filter: float | None = None
    filter_action_verified_by_synthetic_test: bool | None = None
    unavailable_reason: str | None = None


class ShadowFilterDiagnostics(BaseModel):
    """シャドウ候補のフィルタ適用診断."""

    standard: ShadowStreamDiagnostic = Field(default_factory=ShadowStreamDiagnostic)
    def_s2_wide_exclude: ShadowFilterStreamDiagnostic = Field(default_factory=ShadowFilterStreamDiagnostic)
    def_c1_half_budget: ShadowFilterStreamDiagnostic = Field(default_factory=ShadowFilterStreamDiagnostic)


class ShadowAccountingBasis(BaseModel):
    """シャドウ比較の会計基盤."""

    mode: Literal["scaled_fractional", "production_ticket_ledger"]
    is_production_stake_ledger_equivalent: bool
    jra_ticket_unit_compliant: bool
    rounding: str
    note: str | None = None


class ShadowComparisonSummary(BaseModel):
    """シャドウ比較サマリ."""

    actual_jpy: int | None = None
    standard_continue_jpy: int | None = None
    delta_vs_standard_jpy: int | None = None
    s2_continue_jpy: int | None = None
    c1_deep_jpy: int | None = None
    focus_cap_jpy: int | None = None
    candidates: list[ShadowComparisonCandidate] = Field(default_factory=list)
    shadow_filter_diagnostics: ShadowFilterDiagnostics | None = None
    shadow_accounting_basis: ShadowAccountingBasis | None = None


class ShadowResults(BaseModel):
    """breaker_state 内シャドウ損益."""

    actual_jpy: int | None = None
    standard_continue_jpy: int | None = None
    delta_vs_standard_jpy: int | None = None
    s2_continue_jpy: int | None = None
    c1_deep_jpy: int | None = None
    focus_cap_jpy: int | None = None


class ManualOverrideStatus(BaseModel):
    """手動解除状態 (土台)."""

    active: bool = False
    scope: ManualOverrideScope | None = None
    reason_required: Literal[True] = True
    reason: str | None = None
    audit_log_id: str | None = None


class DailyLossScaleNote(BaseModel):
    """daily_loss_jpy スケール根拠."""

    fire_threshold_jpy: int
    assumed_daily_exposure_jpy: int
    holdout_note: str
    production_rationale: str


class BreakerStatePayload(BaseModel):
    """breaker_state JSON 正本."""

    status: Literal["design_adopted_monitor_only_auto_switch_deferred"] = (
        "design_adopted_monitor_only_auto_switch_deferred"
    )
    recommended_implementation_mode: Literal["monitor_only"] = "monitor_only"
    auto_switch_enabled: Literal[False] = False
    current_state: BreakerStateName
    previous_state: BreakerStateName | None = None
    transition_reason: str | None = None
    trigger_id: str | None = None
    trigger_values: dict[str, float | None] = Field(default_factory=dict)
    thresholds: dict[str, RegisteredTriggerSpec] = Field(default_factory=dict)
    cause_type: str | None = None
    selected_fallback: str | None = None
    fallback_candidates: list[str] = Field(default_factory=list)
    original_requested_preset: str | None = None
    effective_preset: str | None = None
    suppressed_presets: list[str] = Field(default_factory=list)
    applied_caps: dict[str, object] = Field(default_factory=dict)
    post_recovery_cooldown: PostRecoveryCooldownSpec
    recovery_conditions: list[RecoveryChecklistItem] = Field(default_factory=list)
    recovery_condition_status: list[RecoveryChecklistItem] = Field(default_factory=list)
    manual_override: ManualOverrideStatus | None = None
    manual_override_reason: str | None = None
    shadow_results: ShadowResults = Field(default_factory=ShadowResults)
    audit_log_id: str | None = None
    registered_threshold_version: Literal["u4_cb_thresholds_v2"] = "u4_cb_thresholds_v2"
    daily_loss_jpy_scale_note: DailyLossScaleNote
    config_hash: str
    flapping_count: int = 0
    post_recovery_flapping_count: int = 0
    monitor_only_note: str | None = Field(
        default=None,
        description="monitor_only では effective_preset を自動変更しない旨",
    )


class BreakerStateResponse(BaseModel):
    """GET /api/v2/dashboard/breaker-state レスポンス."""

    breaker_state: BreakerStatePayload
    state_label_ja: str
    severity: BreakerSeverity
    reason_summary: str
    trigger_distance_gauges: list[TriggerDistanceGauge]
    original_requested_preset: str | None = None
    effective_preset: str | None = None
    fallback_mode: FallbackMode
    recovery_checklist: list[RecoveryChecklistItem]
    shadow_comparison_summary: ShadowComparisonSummary
    manual_override_status: ManualOverrideStatus | None = None
    auto_switch_enabled: Literal[False] = False
    recommended_implementation_mode: Literal["monitor_only"] = "monitor_only"
    registered_threshold_version: Literal["u4_cb_thresholds_v2"] = "u4_cb_thresholds_v2"
    post_recovery_cooldown: PostRecoveryCooldownSpec
