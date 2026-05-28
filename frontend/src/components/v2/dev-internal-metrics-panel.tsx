"use client";

import { LabeledJsonBlock } from "@/components/v2/labeled-json-view";
import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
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

interface DevInternalMetricsPanelProps {
  prediction?: LatestPredictionResponse | null;
  portfolioBudget?: PortfolioBudgetSnapshot | null;
  monitoringLatest?: Record<string, unknown> | null;
}

/** Dev UI のみ: §9.11.6 内部数値をラベル付きで開示する。 */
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

  const predictionCore = prediction
    ? {
        decision: prediction.decision,
        no_bet_reason_code: prediction.no_bet_reason_code,
        no_bet_reason_label: prediction.no_bet_reason_label,
        no_bet_reason_code_by_bet_type:
          prediction.no_bet_reason_code_by_bet_type,
        no_bet_status_by_bet_type: prediction.no_bet_status_by_bet_type,
        bet_recommendation_score: prediction.bet_recommendation_score,
        strategy_summary: prediction.strategy_summary,
        fallback_used: prediction.fallback_used,
        pro_race_tactic: prediction.pro_race_tactic,
        mark_basis: prediction.mark_basis,
      }
    : null;

  const predictionTickets = prediction
    ? {
        tickets: prediction.tickets,
        reference_tickets: prediction.reference_tickets,
      }
    : null;

  return (
    <Card variant="edge" className="border-neutral-300">
      <CardHeader>
        <CardTitle className="text-base">
          {DASHBOARD_COPY.internalMetricsTitle}
        </CardTitle>
        <CardDescription>
          {DASHBOARD_COPY.internalMetricsDescription}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <Accordion type="multiple" className="w-full">
          {predictionDevDebug ? (
            <AccordionItem value="prediction-dev-debug">
              <AccordionTrigger className="text-sm">
                サーバー付与の詳細データ（予測）
              </AccordionTrigger>
              <AccordionContent>
                <LabeledJsonBlock value={predictionDevDebug} />
              </AccordionContent>
            </AccordionItem>
          ) : null}
          {budgetDevDebug ? (
            <AccordionItem value="portfolio-dev-debug">
              <AccordionTrigger className="text-sm">
                サーバー付与の詳細データ（予算）
              </AccordionTrigger>
              <AccordionContent>
                <LabeledJsonBlock value={budgetDevDebug} />
              </AccordionContent>
            </AccordionItem>
          ) : null}
          {prediction ? (
            <>
              <AccordionItem value="prediction-core">
                <AccordionTrigger className="text-sm">
                  予測コア（判定・見送り・戦略）
                </AccordionTrigger>
                <AccordionContent>
                  <LabeledJsonBlock value={predictionCore} />
                </AccordionContent>
              </AccordionItem>
              {predictionTickets ? (
                <AccordionItem value="prediction-tickets">
                  <AccordionTrigger className="text-sm">
                    券種別推奨（期待値・推奨額）
                  </AccordionTrigger>
                  <AccordionContent>
                    <LabeledJsonBlock value={predictionTickets} />
                  </AccordionContent>
                </AccordionItem>
              ) : null}
              <AccordionItem value="prediction-diagnostics">
                <AccordionTrigger className="text-sm">
                  ML 診断情報
                </AccordionTrigger>
                <AccordionContent>
                  <LabeledJsonBlock
                    value={prediction.realtime_ml_diagnostics ?? null}
                  />
                </AccordionContent>
              </AccordionItem>
              <AccordionItem value="prediction-raw">
                <AccordionTrigger className="text-sm">
                  予測レスポンス全文
                </AccordionTrigger>
                <AccordionContent>
                  <LabeledJsonBlock value={prediction} />
                </AccordionContent>
              </AccordionItem>
            </>
          ) : null}
          {portfolioBudget ? (
            <AccordionItem value="portfolio-budget">
              <AccordionTrigger className="text-sm">
                予算スナップショット
              </AccordionTrigger>
              <AccordionContent>
                <LabeledJsonBlock value={portfolioBudget} />
              </AccordionContent>
            </AccordionItem>
          ) : null}
          {monitoringLatest ? (
            <AccordionItem value="monitoring-latest">
              <AccordionTrigger className="text-sm">
                週次監視データ（最新）
              </AccordionTrigger>
              <AccordionContent>
                <LabeledJsonBlock value={monitoringLatest} />
              </AccordionContent>
            </AccordionItem>
          ) : null}
        </Accordion>
      </CardContent>
    </Card>
  );
}
