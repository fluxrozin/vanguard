/** サーキットブレーカー API レスポンス型 (monitor_only). */

export type BreakerSeverity =
  | "info"
  | "watch"
  | "defensive"
  | "deep"
  | "recovery";

export type ChecklistStatus =
  | "met"
  | "not_met"
  | "insufficient_observation"
  | "not_available";

export type GaugeEligibilityStatus =
  | "met"
  | "insufficient_observation"
  | "missing_required_inputs"
  | "cooldown_active"
  | "not_applicable"
  | "no_tickets_in_window"
  | "not_available";

export interface TriggerDistanceGauge {
  trigger_id: string;
  metric: string;
  value: number | null;
  watch_threshold: number | null;
  fire_threshold: number;
  recovery_threshold: number | null;
  distance_pct: number | null;
  eligible: boolean;
  reason_if_ineligible?: string | null;
  status?: GaugeEligibilityStatus;
  display_label?: string;
  minimum_observation_count: number;
  current_observation_count: number;
  valid_input_count?: number | null;
  required_input_fields?: string[];
  missing_input_fields?: string[];
  baseline_hit_rate?: number | null;
  uses_predicted_probability?: boolean | null;
  cooldown_remaining?: number | null;
}

export interface RecoveryChecklistItem {
  id: string;
  label: string;
  measured_on: string;
  threshold?: number | boolean | null;
  current?: number | boolean | null;
  required?: number | boolean | null;
  eligible?: boolean;
  met: boolean;
  status?: ChecklistStatus;
  display_label?: string;
}

export interface ShadowComparisonCandidate {
  policy_key: string;
  profit_jpy: number | null;
  available: boolean;
  reason?: string | null;
}

export interface ShadowStreamDiagnostic {
  available?: boolean;
  n_tickets: number;
  n_by_ticket_type?: Record<string, number>;
  unknown_ticket_type_count?: number;
  missing_ticket_type_count?: number;
  stake_jpy: number;
  profit_jpy: number | null;
  accounting_basis?: string | null;
  unavailable_reason?: string | null;
}

export interface ShadowFilterStreamDiagnostic {
  available?: boolean;
  n_tickets_before_filter: number;
  n_tickets_after_filter: number;
  filter_pass_rate: number | null;
  stake_before_filter_jpy: number;
  stake_after_filter_jpy: number;
  profit_jpy: number | null;
  excluded_by_ticket_type: number;
  excluded_by_ev_threshold: number;
  excluded_by_other?: number;
  eligible_for_ticket_type_exclusion?: number;
  eligible_for_ev_exclusion?: number;
  filter_applied: boolean;
  budget_cap_applied?: boolean | null;
  n_races_before?: number | null;
  n_races_after?: number | null;
  stake_ratio_after_filter?: number | null;
  filter_action_verified_by_synthetic_test?: boolean | null;
  unavailable_reason?: string | null;
}

export interface ShadowFilterDiagnostics {
  standard: ShadowStreamDiagnostic;
  def_s2_wide_exclude: ShadowFilterStreamDiagnostic;
  def_c1_half_budget: ShadowFilterStreamDiagnostic;
}

export interface ShadowAccountingBasis {
  mode: "scaled_fractional" | "production_ticket_ledger";
  is_production_stake_ledger_equivalent: boolean;
  jra_ticket_unit_compliant: boolean;
  rounding: string;
  note?: string | null;
}

export interface ShadowComparisonSummary {
  actual_jpy: number | null;
  standard_continue_jpy: number | null;
  delta_vs_standard_jpy: number | null;
  s2_continue_jpy: number | null;
  c1_deep_jpy: number | null;
  focus_cap_jpy: number | null;
  candidates?: ShadowComparisonCandidate[];
  shadow_filter_diagnostics?: ShadowFilterDiagnostics | null;
  shadow_accounting_basis?: ShadowAccountingBasis | null;
}

export interface PostRecoveryCooldownSpec {
  enabled: boolean;
  unit: "tickets";
  duration: number;
  blocks_same_ticket_refire: boolean;
  blocks_same_race_refire: boolean;
  counts_as_flapping_if_refire_attempted: boolean;
}

export interface BreakerStatePayload {
  status: string;
  recommended_implementation_mode: "monitor_only";
  auto_switch_enabled: false;
  current_state: string;
  previous_state: string | null;
  monitor_only_note?: string | null;
  flapping_count?: number;
}

export interface ManualOverrideStatus {
  active: boolean;
  scope: "today_only" | "meeting_only" | "until_next_evaluation" | null;
  reason_required: true;
  reason?: string | null;
  audit_log_id?: string | null;
}

export interface BreakerStateResponse {
  breaker_state: BreakerStatePayload;
  state_label_ja: string;
  severity: BreakerSeverity;
  reason_summary: string;
  trigger_distance_gauges: TriggerDistanceGauge[];
  original_requested_preset: string | null;
  effective_preset: string | null;
  fallback_mode: string;
  recovery_checklist: RecoveryChecklistItem[];
  shadow_comparison_summary: ShadowComparisonSummary;
  manual_override_status?: ManualOverrideStatus | null;
  auto_switch_enabled: false;
  recommended_implementation_mode: "monitor_only";
  registered_threshold_version: string;
  post_recovery_cooldown: PostRecoveryCooldownSpec;
}

const POST_RECOVERY_COOLDOWN: PostRecoveryCooldownSpec = {
  enabled: true,
  unit: "tickets",
  duration: 10,
  blocks_same_ticket_refire: true,
  blocks_same_race_refire: true,
  counts_as_flapping_if_refire_attempted: true,
};

/** API 未取得時もバナーを常時表示するための monitor_only プレースホルダ. */
export function monitorOnlyBreakerPlaceholder(
  reason = "ブレーカー状態を取得中です",
): BreakerStateResponse {
  return {
    breaker_state: {
      status: "design_adopted_monitor_only_auto_switch_deferred",
      recommended_implementation_mode: "monitor_only",
      auto_switch_enabled: false,
      current_state: "NORMAL",
      previous_state: null,
      monitor_only_note: "実効プリセットは自動変更していません",
    },
    state_label_ja: "通常運用",
    severity: "info",
    reason_summary: reason,
    trigger_distance_gauges: [],
    original_requested_preset: null,
    effective_preset: null,
    fallback_mode: "none",
    recovery_checklist: [],
    shadow_comparison_summary: {
      actual_jpy: null,
      standard_continue_jpy: null,
      delta_vs_standard_jpy: null,
      s2_continue_jpy: null,
      c1_deep_jpy: null,
      focus_cap_jpy: null,
    },
    manual_override_status: {
      active: false,
      scope: null,
      reason_required: true,
    },
    auto_switch_enabled: false,
    recommended_implementation_mode: "monitor_only",
    registered_threshold_version: "u4_cb_thresholds_v2",
    post_recovery_cooldown: POST_RECOVERY_COOLDOWN,
  };
}

export function formatJpy(value: number | null | undefined): string {
  if (value == null) {
    return "—";
  }
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toLocaleString("ja-JP")}円`;
}

export function formatGaugeLine(gauge: TriggerDistanceGauge): string {
  if (!gauge.eligible) {
    const label = gauge.display_label ?? "計測中";
    return `${gauge.trigger_id}: ${label}`;
  }
  const valueText = gauge.value != null ? String(gauge.value) : "—";
  const pct =
    gauge.distance_pct != null
      ? `${Math.round(gauge.distance_pct * 100)}%`
      : "—";
  return `${gauge.trigger_id}: ${valueText} / 発火線 ${gauge.fire_threshold}  ${pct}`;
}

export function formatChecklistLine(item: RecoveryChecklistItem): string {
  const mark = item.met ? "✅" : "⬜";
  const statusLabel = item.display_label ?? (item.met ? "充足" : "未充足");
  const currentText =
    item.current != null && item.eligible !== false
      ? `（現在 ${String(item.current)}）`
      : item.eligible === false
        ? `（${statusLabel}）`
        : "";
  return `${mark} ${item.label}${currentText}`;
}
