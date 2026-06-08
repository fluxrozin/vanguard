/** Dev inspection API の型 (OpenAPI 同期前のローカル正本). */

export type GateWaterfallStatus = "pass" | "fail" | "skip" | "not_evaluated";

export interface GateWaterfallItem {
  gate_id: string;
  label: string;
  status: GateWaterfallStatus;
  detail?: string | null;
  source?: "live" | "batch_sim";
}

export interface InferencePathStep {
  step_id: string;
  label: string;
  status: "ok" | "failed" | "skipped" | "fallback";
  detail?: string | null;
}

export interface PredictionDataQualityDebug {
  feature_missing_rate?: number | null;
  feature_columns_total?: number;
  feature_columns_present?: number;
  feature_columns_missing?: string[];
  feature_columns_imputed_defaults?: string[];
  optional_join_entry_stats_rate?: number | null;
  optional_join_previous_races_rate?: number | null;
  optional_join_discourse_rate?: number | null;
  audit_status?: "ok" | "warn" | "critical";
  audit_message?: string | null;
}

export interface PredictionModelHealthDebug {
  models_dir: string;
  ui_prediction_mode: string;
  stage1_model_available: boolean;
  meta_model_live_available: boolean;
  pipeline_predictions_available: boolean;
  pipeline_predictions_path?: string | null;
  pipeline_race_row_available: boolean;
  ranking_aux_enabled: boolean;
}

export interface BetRecommendationDecomposition {
  ev_total_jpy?: number | null;
  std_total_jpy?: number | null;
  p_any_hit?: number | null;
  total_stake_jpy?: number | null;
  composite_0_1?: number | null;
  raw_scale_1_5?: number | null;
  fallback_penalty_applied?: boolean;
  plackett_luce_used?: boolean;
  score?: number | null;
  stars?: number | null;
}

export interface SourceDivergenceDebug {
  pipeline_available: boolean;
  realtime_attempted: boolean;
  realtime_success: boolean;
  l1_win_prob?: number | null;
  top_horse_match?: boolean | null;
  pipeline_top_horse?: number | null;
  realtime_top_horse?: number | null;
  pipeline_win_probs?: Record<string, number>;
  realtime_win_probs?: Record<string, number>;
}

export interface RaceDevInspectionResponse {
  race_id: string;
  data_quality: PredictionDataQualityDebug;
  model_health: PredictionModelHealthDebug;
  gate_waterfall: GateWaterfallItem[];
  batch_sim_gates: GateWaterfallItem[];
  inference_path: InferencePathStep[];
  bet_rating_decomposition?: BetRecommendationDecomposition | null;
  source_divergence?: SourceDivergenceDebug | null;
  investigation_bundle?: Record<string, unknown>;
  /** Cursor 向けデバッグ Markdown (予測+監査の単一ファイル) */
  investigation_markdown?: string;
}

export interface DevRaceSummaryItem {
  race_id: string;
  has_prediction: boolean;
  decision?: string | null;
  fallback_used?: boolean | null;
  strategy_name?: string | null;
  no_bet_reason_code?: string | null;
  prediction_source?: string | null;
  computed_minutes_before?: number | null;
  realtime_ml_failure_code?: string | null;
}

export interface DevRaceSummaryResponse {
  race_date: string;
  items: DevRaceSummaryItem[];
}

export interface DayDevInvestigationReportResponse {
  race_date: string;
  race_count: number;
  investigation_markdown: string;
}

export interface WeeklyNoBetRaceItem {
  race_id: string;
  race_date: string;
  decision: string;
  no_bet_reason: string;
  grade_cd?: string | null;
}

export interface WeeklyNoBetDrilldownResponse {
  week_label: string;
  race_decision_path?: string | null;
  items: WeeklyNoBetRaceItem[];
}

export interface DevPredictDryRunRequest {
  ui_prediction_mode?: "realtime_first" | "pipeline_first" | null;
  pro_race_tactic?: string | null;
  allow_fallback?: boolean;
}

export interface DevPredictDryRunResponse {
  dry_run: boolean;
  prediction: import("./types").LatestPredictionResponse;
  inspection: RaceDevInspectionResponse;
}
