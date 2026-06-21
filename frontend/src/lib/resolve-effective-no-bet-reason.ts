import type {
  LatestPredictionResponse,
  PortfolioBudgetSnapshot,
} from "@/lib/types";
import { isCanonicalRealtimeStrategy } from "@/constants/prediction-source-labels";

type BudgetGuardrailHint = Pick<
  PortfolioBudgetSnapshot,
  "effective_staking_mode" | "guardrail_multiplier" | "staking_mode"
>;

/** 週次監視または手動設定で購入が停止扱いか（live では週次ガードレール非適用） */
export function isStakingExecutionHalted(
  budget?: BudgetGuardrailHint | null,
): boolean {
  if (!budget) {
    return false;
  }
  const effective = budget.effective_staking_mode?.trim();
  if (effective === "halt") {
    return true;
  }
  if (budget.guardrail_multiplier <= 0) {
    return true;
  }
  return budget.staking_mode?.trim() === "halt";
}

/** 停止扱い時に EV 見送りを STAKING_HALT へ読み替える（監視 JSON 参照用） */
export function resolveEffectiveNoBetReasonCode(
  code: string | null | undefined,
  budget?: BudgetGuardrailHint | null,
): string | null | undefined {
  const trimmed = code?.trim();
  if (!trimmed) {
    return code;
  }
  if (isStakingExecutionHalted(budget) && trimmed === "EV_BELOW_THRESHOLD") {
    return "STAKING_HALT";
  }
  return trimmed;
}

type RealtimeMlDiagnostics =
  LatestPredictionResponse["realtime_ml_diagnostics"];

type RealtimeMlDiagnosticsFields = NonNullable<RealtimeMlDiagnostics> & {
  inference_success?: boolean;
  ticket_candidates_built?: boolean;
};

/** ML 推論 (勝率算出) が成功したか */
export function isRealtimeMlInferenceSuccess(
  diagnostics: RealtimeMlDiagnostics | null | undefined,
): boolean {
  if (!diagnostics?.attempted) {
    return false;
  }
  const fields = diagnostics as RealtimeMlDiagnosticsFields;
  if (fields.inference_success === true) {
    return true;
  }
  if (diagnostics.failure_code === "empty_ticket_candidates") {
    return true;
  }
  return diagnostics.success === true;
}

/** 購入候補チケットが1件以上できたか */
export function isRealtimeMlTicketCandidatesBuilt(
  diagnostics: RealtimeMlDiagnostics | null | undefined,
): boolean {
  if (!isRealtimeMlInferenceSuccess(diagnostics)) {
    return false;
  }
  const fields = diagnostics as RealtimeMlDiagnosticsFields;
  if (fields.inference_success === true) {
    return fields.ticket_candidates_built === true;
  }
  if (diagnostics?.failure_code === "empty_ticket_candidates") {
    return false;
  }
  return diagnostics?.success === true;
}

type FailedRealtimeMlDiagnostics = NonNullable<RealtimeMlDiagnostics> & {
  attempted: true;
};

/** ML 推論そのものが失敗したときのみ警告を出す (候補0件は出さない) */
export function shouldShowRealtimeMlFailureWarning(
  diagnostics: RealtimeMlDiagnostics | null | undefined,
): diagnostics is FailedRealtimeMlDiagnostics {
  if (!diagnostics?.attempted) {
    return false;
  }
  return !isRealtimeMlInferenceSuccess(diagnostics);
}

/** 推論成功かつ買い候補0件の説明を出す */
export function shouldShowRealtimeMlEmptyCandidatesNotice(
  diagnostics: RealtimeMlDiagnostics | null | undefined,
): diagnostics is NonNullable<RealtimeMlDiagnostics> {
  return (
    isRealtimeMlInferenceSuccess(diagnostics) &&
    !isRealtimeMlTicketCandidatesBuilt(diagnostics)
  );
}

/** @deprecated isRealtimeMlInferenceSuccess を使用 */
export function isRealtimeMlEffectiveSuccess(
  diagnostics: RealtimeMlDiagnostics | null | undefined,
): boolean {
  return isRealtimeMlInferenceSuccess(diagnostics);
}

const HALT_ARTIFACT_STRATEGIES = new Set([
  "portfolio_opt_fallback",
  "portfolio_opt_limited",
]);

/** 購入停止＋ML成功時は古い strategy_name をリアルタイム予測へ読み替える */
export function resolveEffectiveStrategyName(
  strategyName: string,
  diagnostics: RealtimeMlDiagnostics | null | undefined,
  budget?: BudgetGuardrailHint | null,
): string {
  if (
    isStakingExecutionHalted(budget) &&
    isRealtimeMlInferenceSuccess(diagnostics) &&
    HALT_ARTIFACT_STRATEGIES.has(strategyName)
  ) {
    return "portfolio_opt_realtime";
  }
  return strategyName;
}

/** 簡易予測・異常経路の警告を出すべきか */
export function shouldShowDegradedSourceWarning(
  prediction: Pick<
    LatestPredictionResponse,
    "fallback_used" | "strategy_summary" | "realtime_ml_diagnostics"
  >,
  budget?: BudgetGuardrailHint | null,
): boolean {
  if (prediction.fallback_used) {
    return true;
  }
  const strategyName = resolveEffectiveStrategyName(
    prediction.strategy_summary.strategy_name,
    prediction.realtime_ml_diagnostics,
    budget,
  );
  return !isCanonicalRealtimeStrategy(strategyName);
}
