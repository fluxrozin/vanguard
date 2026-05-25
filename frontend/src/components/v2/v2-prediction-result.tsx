"use client";

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ReasonLabelBadge } from "@/components/v2/reason-label-badge";
import { PredictionSourceAudit } from "@/components/v2/prediction-source-audit";
import { getBetTypeLabel } from "@/lib/bet-types";
import {
  formatTicketSelectionCompact,
  formatYen,
  getNoBetStatusClass,
  getNoBetStatusLabel,
  type NoBetStatus,
} from "@/lib/format-utils";
import type { LatestPredictionResponse } from "@/lib/types";

interface V2PredictionResultProps {
  prediction: LatestPredictionResponse;
}

export function V2PredictionResult({ prediction }: V2PredictionResultProps) {
  const isBet = prediction.decision === "BET";
  const betTypeEntries = Object.entries(
    prediction.no_bet_reason_label_by_bet_type ?? {},
  );

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex flex-wrap items-center gap-2 text-base">
          予測結果
          <Badge variant={isBet ? "default" : "secondary"}>
            {isBet ? "BET" : "NO_BET"}
          </Badge>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4 text-sm">
        <PredictionSourceAudit prediction={prediction} />

        {!isBet && (
          <div className="space-y-2">
            <p className="text-muted-foreground text-xs font-medium">
              見送り理由
            </p>
            <ReasonLabelBadge
              label={prediction.no_bet_reason_label ?? ""}
              code={prediction.no_bet_reason_code}
              hint={prediction.no_bet_next_action}
              variant="outline"
            />
            {prediction.no_bet_next_action && (
              <p className="text-muted-foreground text-xs">
                次のアクション: {prediction.no_bet_next_action}
              </p>
            )}
          </div>
        )}

        {betTypeEntries.length > 0 && (
          <Accordion
            type="single"
            collapsible
            className="rounded-md border px-3"
          >
            <AccordionItem value="bet-type-reasons" className="border-none">
              <AccordionTrigger className="hover:no-underline">
                券種別 NO_BET 理由
              </AccordionTrigger>
              <AccordionContent className="space-y-2">
                {betTypeEntries.map(([betType, label]) => {
                  const code =
                    prediction.no_bet_reason_code_by_bet_type?.[betType];
                  const status = prediction.no_bet_status_by_bet_type?.[
                    betType
                  ] as NoBetStatus | undefined;
                  const nextAction =
                    prediction.no_bet_next_action_by_bet_type?.[betType];
                  return (
                    <div
                      key={betType}
                      className="flex flex-wrap items-center gap-2"
                    >
                      <span className="text-muted-foreground text-xs">
                        {getBetTypeLabel(betType)}
                      </span>
                      {status && (
                        <Badge
                          variant="outline"
                          className={getNoBetStatusClass(status)}
                        >
                          {getNoBetStatusLabel(status)}
                        </Badge>
                      )}
                      <ReasonLabelBadge
                        label={label}
                        code={code}
                        hint={nextAction}
                        variant="secondary"
                      />
                    </div>
                  );
                })}
              </AccordionContent>
            </AccordionItem>
          </Accordion>
        )}

        {isBet && prediction.tickets.length > 0 && (
          <div className="space-y-2">
            <p className="text-muted-foreground text-xs font-medium">
              推奨馬券（{prediction.tickets.length} 点）
            </p>
            <ul className="divide-y rounded-md border">
              {prediction.tickets.map((ticket, index) => (
                <li
                  key={`${ticket.bet_type}-${index}`}
                  className="flex flex-wrap items-center justify-between gap-2 px-3 py-2"
                >
                  <span>
                    {getBetTypeLabel(ticket.bet_type)}{" "}
                    {formatTicketSelectionCompact(ticket)}
                  </span>
                  <span className="tabular-nums">
                    {formatYen(ticket.recommended_bet_unit)}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {prediction.realtime_ml_diagnostics?.attempted &&
          !prediction.realtime_ml_diagnostics.success && (
            <div className="rounded-md border border-amber-300 bg-amber-50 p-3 text-amber-900 dark:bg-amber-950/40 dark:text-amber-100">
              <p className="font-medium">リアルタイム ML 失敗</p>
              {prediction.realtime_ml_diagnostics.failure_message && (
                <p className="mt-1 text-xs">
                  {prediction.realtime_ml_diagnostics.failure_message}
                </p>
              )}
              {prediction.realtime_ml_diagnostics.failure_detail_message && (
                <p className="mt-1 text-xs whitespace-pre-wrap">
                  {prediction.realtime_ml_diagnostics.failure_detail_message}
                </p>
              )}
            </div>
          )}

        {prediction.fallback_used && (
          <p className="text-muted-foreground text-xs">
            フォールバック経路で生成した予測である（採用経路ブロックを参照）
          </p>
        )}
      </CardContent>
    </Card>
  );
}
