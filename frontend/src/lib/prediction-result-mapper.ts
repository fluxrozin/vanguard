import type {
  LatestPredictionResponse,
  PredictionResultPayload,
} from "@/lib/types";

const DEFAULT_REALTIME_ML_DIAGNOSTICS: NonNullable<
  LatestPredictionResponse["realtime_ml_diagnostics"]
> = {
  attempted: false,
  inference_success: false,
  ticket_candidates_built: false,
  success: false,
};

/** 予測ジョブ完了時の result を LatestPredictionResponse に正規化する */
export function mapPredictionResultToLatestResponse(
  result: PredictionResultPayload,
): LatestPredictionResponse {
  return {
    ...result,
    realtime_ml_diagnostics:
      result.realtime_ml_diagnostics ?? DEFAULT_REALTIME_ML_DIAGNOSTICS,
    single_race_preset: result.single_race_preset ?? null,
    single_race_applied_options: result.single_race_applied_options ?? null,
    session_mode: result.session_mode ?? "pro",
    play_session_id: result.play_session_id ?? null,
    pro_race_tactic: result.pro_race_tactic ?? null,
    play_race_stance: result.play_race_stance ?? null,
  };
}
