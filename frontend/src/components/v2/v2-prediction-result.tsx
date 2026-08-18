"use client";

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Badge } from "@/components/ui/badge";
import { PatInstructionPanel } from "@/components/pat-instruction-panel";
import { BetStrengthStars } from "@/components/v2/bet-strength-stars";
import { NoBetReasonPanel } from "@/components/v2/no-bet-reason-panel";
import { UnanalyzablePredictionPanel } from "@/components/v2/unanalyzable-prediction-panel";
import { resolveNoBetReasonLabel } from "@/constants/no-bet-labels";
import { getBetTypeLabel } from "@/lib/bet-types";
import {
  advisoryTickets,
  isUnanalyzablePrediction,
} from "@/lib/prediction-advisory";
import {
  resolveEffectiveNoBetReasonCode,
  shouldShowRealtimeMlEmptyCandidatesNotice,
  shouldShowRealtimeMlFailureWarning,
} from "@/lib/resolve-effective-no-bet-reason";
import {
  getNoBetStatusClass,
  getNoBetStatusLabel,
  type NoBetStatus,
} from "@/lib/format-utils";
import { V2PredictionEvaluationPanel } from "@/components/v2/v2-prediction-evaluation-panel";
import type {
  LatestPredictionResponse,
  PortfolioBudgetSnapshot,
  PredictionEvaluationResponse,
  RaceDetail,
} from "@/lib/types";

interface V2PredictionResultProps {
  prediction: LatestPredictionResponse;
  race?: RaceDetail | null;
  /** portfolio/budget。見送り理由・ML 警告の読み替えに使う */
  portfolioBudget?: PortfolioBudgetSnapshot | null;
  /** Dev UI のみ: 券種別見送り理由アコーディオンを表示する */
  showDevDiagnostics?: boolean;
  predictionEvaluation?: PredictionEvaluationResponse | null;
  predictionEvaluationLoading?: boolean;
  predictionEvaluationError?: string | null;
}

export function V2PredictionResult({
  prediction,
  race = null,
  portfolioBudget = null,
  showDevDiagnostics = false,
  predictionEvaluation = null,
  predictionEvaluationLoading = false,
  predictionEvaluationError = null,
}: V2PredictionResultProps) {
  const isBet = prediction.decision === "BET";
  const unanalyzable = isUnanalyzablePrediction(prediction, portfolioBudget);
  const effectiveReason = resolveEffectiveNoBetReasonCode(
    prediction.no_bet_reason_code,
    portfolioBudget,
  );
  const betTypeEntries = Object.entries(
    prediction.no_bet_reason_code_by_bet_type ?? {},
  );
  const ticketsToShow = advisoryTickets(prediction, portfolioBudget);
  const mlDiagnostics = prediction.realtime_ml_diagnostics;

  return (
    <div className="space-y-4">
      {unanalyzable ? (
        <UnanalyzablePredictionPanel reasonCode={effectiveReason} />
      ) : null}

      {showDevDiagnostics && !isBet && (
        <NoBetReasonPanel
          prediction={prediction}
          portfolioBudget={portfolioBudget}
        />
      )}

      {showDevDiagnostics && betTypeEntries.length > 0 && (
        <Accordion type="single" collapsible className="rounded-md border px-3">
          <AccordionItem value="bet-type-reasons" className="border-none">
            <AccordionTrigger className="hover:no-underline">
              券種別の内部理由
            </AccordionTrigger>
            <AccordionContent className="space-y-2">
              {betTypeEntries.map(([betType, code]) => {
                const resolvedCode = resolveEffectiveNoBetReasonCode(
                  code,
                  portfolioBudget,
                );
                const status = prediction.no_bet_status_by_bet_type?.[
                  betType
                ] as NoBetStatus | undefined;
                const nextAction =
                  prediction.no_bet_next_action_by_bet_type?.[betType];
                const reasonText = resolveNoBetReasonLabel(resolvedCode);
                return (
                  <div key={betType} className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      {status && (
                        <Badge
                          variant="outline"
                          className={getNoBetStatusClass(status)}
                        >
                          {getNoBetStatusLabel(status)}
                        </Badge>
                      )}
                      <Badge variant="secondary">
                        {getBetTypeLabel(betType)}
                      </Badge>
                      <span className="text-foreground text-xs">
                        {reasonText}
                      </span>
                    </div>
                    {nextAction && (
                      <p className="text-muted-foreground pl-0 text-xs">
                        次にできること: {nextAction}
                      </p>
                    )}
                  </div>
                );
              })}
            </AccordionContent>
          </AccordionItem>
        </Accordion>
      )}

      {ticketsToShow.length > 0 && (
        <PatInstructionPanel
          tickets={ticketsToShow}
          isReference={false}
          race={race}
          headingTrailing={
            <BetStrengthStars
              score={prediction.bet_recommendation_score}
              stars={prediction.bet_recommendation_stars}
              compact
            />
          }
        />
      )}

      {isBet && (
        <V2PredictionEvaluationPanel
          prediction={prediction}
          evaluation={predictionEvaluation}
          evaluating={predictionEvaluationLoading}
          evaluationError={predictionEvaluationError}
          race={race}
        />
      )}

      {shouldShowRealtimeMlFailureWarning(mlDiagnostics) ? (
        <div className="rounded-md border border-amber-300 bg-amber-50 p-3 text-amber-900 dark:bg-amber-950/40 dark:text-amber-100">
          <p className="font-medium">リアルタイム推論に失敗した</p>
          {mlDiagnostics.failure_message && (
            <p className="mt-1 text-xs">{mlDiagnostics.failure_message}</p>
          )}
          {mlDiagnostics.failure_detail_message && (
            <p className="mt-1 text-xs whitespace-pre-wrap">
              {mlDiagnostics.failure_detail_message}
            </p>
          )}
        </div>
      ) : null}

      {shouldShowRealtimeMlEmptyCandidatesNotice(mlDiagnostics) &&
      ticketsToShow.length === 0 &&
      !unanalyzable ? (
        <div className="text-muted-foreground rounded-md border px-3 py-2 text-xs">
          <p className="text-foreground font-medium">
            リアルタイム推論は成功したが、買い目を作れなかった
          </p>
          {mlDiagnostics?.failure_message ? (
            <p className="mt-1">{mlDiagnostics.failure_message}</p>
          ) : (
            <p className="mt-1">
              分析信頼度の星を見て、買うかどうかを判断すること。
            </p>
          )}
        </div>
      ) : null}

      {prediction.fallback_used && (
        <p className="text-muted-foreground text-xs">
          代替経路で生成した予測である（上の予測種別を参照）
        </p>
      )}
    </div>
  );
}
