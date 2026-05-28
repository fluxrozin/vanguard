"use client";

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type {
  LatestPredictionResponse,
  PortfolioBudgetSnapshot,
} from "@/lib/types";

function JsonBlock({ value }: { value: unknown }) {
  return (
    <pre className="bg-muted/40 max-h-96 overflow-auto rounded-md border p-3 text-xs break-all whitespace-pre-wrap">
      {JSON.stringify(value, null, 2)}
    </pre>
  );
}

interface DevInternalMetricsPanelProps {
  prediction?: LatestPredictionResponse | null;
  portfolioBudget?: PortfolioBudgetSnapshot | null;
  monitoringLatest?: Record<string, unknown> | null;
}

/** Dev UI のみ: §9.11.6 内部数値を生 JSON で開示する。 */
export function DevInternalMetricsPanel({
  prediction = null,
  portfolioBudget = null,
  monitoringLatest = null,
}: DevInternalMetricsPanelProps) {
  const predictionDevDebug =
    prediction && "dev_debug" in prediction
      ? (prediction as LatestPredictionResponse & { dev_debug?: unknown })
          .dev_debug
      : null;
  const budgetDevDebug =
    portfolioBudget && "dev_debug" in portfolioBudget
      ? (portfolioBudget as PortfolioBudgetSnapshot & { dev_debug?: unknown })
          .dev_debug
      : null;

  const hasContent =
    prediction != null ||
    portfolioBudget != null ||
    monitoringLatest != null ||
    predictionDevDebug != null ||
    budgetDevDebug != null;

  if (!hasContent) {
    return null;
  }

  return (
    <Card variant="edge" className="border-neutral-300">
      <CardHeader>
        <CardTitle className="text-base">内部数値（Dev のみ）</CardTitle>
        <CardDescription>
          Operator UX では非表示の生値・JSON。閲覧専用である。
        </CardDescription>
      </CardHeader>
      <CardContent>
        <Accordion type="multiple" className="w-full">
          {predictionDevDebug ? (
            <AccordionItem value="prediction-dev-debug">
              <AccordionTrigger className="text-sm">
                API dev_debug（Dev-4・サーバー付与）
              </AccordionTrigger>
              <AccordionContent>
                <JsonBlock value={predictionDevDebug} />
              </AccordionContent>
            </AccordionItem>
          ) : null}
          {budgetDevDebug ? (
            <AccordionItem value="portfolio-dev-debug">
              <AccordionTrigger className="text-sm">
                予算 dev_debug（Dev-4・サーバー付与）
              </AccordionTrigger>
              <AccordionContent>
                <JsonBlock value={budgetDevDebug} />
              </AccordionContent>
            </AccordionItem>
          ) : null}
          {prediction ? (
            <>
              <AccordionItem value="prediction-core">
                <AccordionTrigger className="text-sm">
                  予測コア（decision / NO_BET / strategy）
                </AccordionTrigger>
                <AccordionContent>
                  <JsonBlock
                    value={{
                      decision: prediction.decision,
                      no_bet_reason_code: prediction.no_bet_reason_code,
                      no_bet_reason_label: prediction.no_bet_reason_label,
                      no_bet_reason_code_by_bet_type:
                        prediction.no_bet_reason_code_by_bet_type,
                      no_bet_status_by_bet_type:
                        prediction.no_bet_status_by_bet_type,
                      bet_recommendation_score:
                        prediction.bet_recommendation_score,
                      strategy_summary: prediction.strategy_summary,
                      fallback_used: prediction.fallback_used,
                      pro_race_tactic: prediction.pro_race_tactic,
                      mark_basis: prediction.mark_basis,
                    }}
                  />
                </AccordionContent>
              </AccordionItem>
              <AccordionItem value="prediction-tickets">
                <AccordionTrigger className="text-sm">
                  券種別 EV / 推奨額（tickets）
                </AccordionTrigger>
                <AccordionContent>
                  <JsonBlock
                    value={{
                      tickets: prediction.tickets,
                      reference_tickets: prediction.reference_tickets,
                    }}
                  />
                </AccordionContent>
              </AccordionItem>
              <AccordionItem value="prediction-diagnostics">
                <AccordionTrigger className="text-sm">
                  ML 診断（realtime_ml_diagnostics）
                </AccordionTrigger>
                <AccordionContent>
                  <JsonBlock
                    value={prediction.realtime_ml_diagnostics ?? null}
                  />
                </AccordionContent>
              </AccordionItem>
              <AccordionItem value="prediction-raw">
                <AccordionTrigger className="text-sm">
                  予測レスポンス全文
                </AccordionTrigger>
                <AccordionContent>
                  <JsonBlock value={prediction} />
                </AccordionContent>
              </AccordionItem>
            </>
          ) : null}
          {portfolioBudget ? (
            <AccordionItem value="portfolio-budget">
              <AccordionTrigger className="text-sm">
                予算スナップショット（GET /api/portfolio/budget）
              </AccordionTrigger>
              <AccordionContent>
                <JsonBlock value={portfolioBudget} />
              </AccordionContent>
            </AccordionItem>
          ) : null}
          {monitoringLatest ? (
            <AccordionItem value="monitoring-latest">
              <AccordionTrigger className="text-sm">
                週次監視 JSON（latest）
              </AccordionTrigger>
              <AccordionContent>
                <JsonBlock value={monitoringLatest} />
              </AccordionContent>
            </AccordionItem>
          ) : null}
        </Accordion>
      </CardContent>
    </Card>
  );
}
