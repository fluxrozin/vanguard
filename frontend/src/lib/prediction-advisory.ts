import { UNANALYZABLE_NO_BET_REASON_CODES } from "@/constants/unanalyzable-prediction-ui";
import {
  isStakingExecutionHalted,
  resolveEffectiveNoBetReasonCode,
} from "@/lib/resolve-effective-no-bet-reason";
import type {
  LatestPredictionResponse,
  PortfolioBudgetSnapshot,
} from "@/lib/types";

type BudgetHint = Pick<
  PortfolioBudgetSnapshot,
  "effective_staking_mode" | "guardrail_multiplier" | "staking_mode"
>;

export function isUnanalyzablePrediction(
  prediction: Pick<LatestPredictionResponse, "no_bet_reason_code" | "decision">,
  portfolioBudget?: BudgetHint | null,
): boolean {
  if (isStakingExecutionHalted(portfolioBudget)) {
    return true;
  }
  const code = resolveEffectiveNoBetReasonCode(
    prediction.no_bet_reason_code,
    portfolioBudget,
  );
  return code != null && UNANALYZABLE_NO_BET_REASON_CODES.has(code);
}

export function advisoryTickets(
  prediction: LatestPredictionResponse,
  portfolioBudget?: BudgetHint | null,
): LatestPredictionResponse["tickets"] {
  if (prediction.decision === "BET") {
    return prediction.tickets;
  }
  if (isUnanalyzablePrediction(prediction, portfolioBudget)) {
    return [];
  }
  return prediction.reference_tickets ?? [];
}

export function advisoryRecommendedTotal(
  prediction: LatestPredictionResponse,
  portfolioBudget?: BudgetHint | null,
): number {
  if (prediction.decision === "BET") {
    return prediction.strategy_summary.total_recommended_bet;
  }
  const tickets = advisoryTickets(prediction, portfolioBudget);
  return tickets.reduce((sum, ticket) => sum + ticket.recommended_bet_unit, 0);
}
