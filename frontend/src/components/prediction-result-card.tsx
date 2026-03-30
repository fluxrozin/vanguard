import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { getBetTypeLabel } from "@/lib/bet-types";
import {
  buildTicketKey,
  formatDataVersionTimestamp,
  formatJstTimestamp,
  formatPatInstruction,
  formatTicketSelection,
  formatYen,
  getNoBetStatusClass,
  getNoBetStatusLabel,
  type NoBetStatus,
} from "@/lib/format-utils";
import type { LatestPredictionResponse } from "@/lib/types";

type ExtendedStrategySummary = LatestPredictionResponse["strategy_summary"] & {
  budget_per_race?: number;
  budget_per_day?: number;
};

function PatInstructionPanel({
  tickets,
  isReference,
}: {
  tickets: LatestPredictionResponse["tickets"];
  isReference: boolean;
}) {
  if (tickets.length === 0) return null;
  return (
    <div
      className={
        isReference
          ? "rounded-md border border-amber-200 bg-amber-50/60 p-3"
          : "rounded-md border-2 border-emerald-200 bg-emerald-50/80 p-3"
      }
    >
      <p className="text-muted-foreground mb-2 text-xs font-semibold tracking-wide uppercase">
        {isReference
          ? "PAT買い方（参考・購入非推奨）"
          : "PAT買い方指示 ― 場外でそのまま入力"}
      </p>
      <div className="space-y-2 font-mono">
        {tickets.map((ticket) => {
          const { compact, label } = formatPatInstruction(ticket);
          return (
            <div
              key={`pat-${buildTicketKey(ticket)}`}
              className="flex flex-wrap items-baseline gap-2 rounded border bg-white/70 px-2 py-1.5"
            >
              <span className="text-foreground text-lg font-bold tracking-wide tabular-nums">
                {compact}
              </span>
              <span className="text-muted-foreground text-xs">{label}</span>
              <span className="ml-auto text-xs">
                {ticket.recommended_bet_unit}円
              </span>
            </div>
          );
        })}
      </div>
      <p className="text-muted-foreground mt-1.5 text-[10px]">
        軸馬→相手馬の形式。場外 PAT で馬番をそのまま入力できる。
      </p>
    </div>
  );
}

function NoBetSection({
  prediction,
}: {
  prediction: LatestPredictionResponse;
}) {
  return (
    <div className="space-y-3 rounded-md border border-amber-300 bg-amber-50 p-3 text-amber-900">
      <div>
        見送り理由: {prediction.no_bet_reason ?? "理由未設定"}
        {prediction.no_bet_reason_code && (
          <span className="ml-2 text-xs opacity-80">
            ({prediction.no_bet_reason_label ?? prediction.no_bet_reason_code})
          </span>
        )}
      </div>
      {prediction.no_bet_reason_code_by_bet_type && (
        <div className="space-y-1 rounded border border-amber-200 bg-amber-100/60 p-2 text-xs">
          <p className="font-medium">券種別見送り理由</p>
          {Object.entries(prediction.no_bet_reason_code_by_bet_type).map(
            ([betType, code]) => {
              const statusMap = prediction.no_bet_status_by_bet_type ?? {};
              const labelMap = prediction.no_bet_reason_label_by_bet_type ?? {};
              const nextActionMap =
                prediction.no_bet_next_action_by_bet_type ?? {};
              const status =
                (statusMap[betType as keyof typeof statusMap] as NoBetStatus) ??
                "warn";
              const nextAction =
                (nextActionMap[
                  betType as keyof typeof nextActionMap
                ] as string) ?? "再予測条件を確認すること";
              return (
                <div
                  key={betType}
                  className="space-y-1 rounded border border-amber-200 bg-white/70 px-2 py-1"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium">
                      {getBetTypeLabel(betType)}
                    </span>
                    <span className="text-right">
                      {(labelMap[betType as keyof typeof labelMap] as string) ??
                        code}
                    </span>
                    <span
                      className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${getNoBetStatusClass(status)}`}
                    >
                      {getNoBetStatusLabel(status)}
                    </span>
                  </div>
                  <p className="text-[11px] text-amber-800">
                    次アクション: {nextAction}
                  </p>
                </div>
              );
            },
          )}
        </div>
      )}
      {prediction.no_bet_next_action && (
        <p className="text-xs">
          全体アクション: {prediction.no_bet_next_action}
        </p>
      )}
      {prediction.reference_tickets &&
        prediction.reference_tickets.length > 0 && (
          <div className="space-y-2 rounded border border-amber-300 bg-white/70 p-2">
            <div className="flex items-center gap-2">
              <p className="text-xs font-semibold">参考候補（見送り中）</p>
              <Badge variant="destructive" className="text-[10px]">
                購入非推奨
              </Badge>
            </div>
            {prediction.reference_tickets.map((ticket) => (
              <div
                key={`ref-${buildTicketKey(ticket)}`}
                className="rounded border border-amber-200 bg-amber-50/40 p-2"
              >
                <p className="flex items-center gap-2 font-medium">
                  <span>{formatTicketSelection(ticket)}</span>
                  <Badge variant="secondary">
                    {getBetTypeLabel(ticket.bet_type)}
                  </Badge>
                </p>
                <p className="text-xs text-amber-900">
                  参考指標: 信頼度 {(ticket.confidence * 100).toFixed(1)}% /
                  期待値指数 {ticket.expected_return_index.toFixed(2)} /
                  想定投資 {ticket.recommended_bet_unit}円
                </p>
              </div>
            ))}
          </div>
        )}
    </div>
  );
}

function StrategySummarySection({
  summary,
}: {
  summary: LatestPredictionResponse["strategy_summary"];
}) {
  const extended = summary as ExtendedStrategySummary;
  return (
    <div className="bg-muted/40 rounded-md border p-3">
      <p className="font-medium">{summary.strategy_name}</p>
      {summary.source_path && (
        <p className="text-muted-foreground break-all">
          参照元: {summary.source_path}
        </p>
      )}
      {(extended.budget_per_race !== undefined ||
        extended.budget_per_day !== undefined) && (
        <p className="text-muted-foreground">
          予算上限: レース {formatYen(extended.budget_per_race)} / 日次{" "}
          {formatYen(extended.budget_per_day)}
        </p>
      )}
      <p className="text-muted-foreground">
        点数: {summary.n_tickets} / 合計投資:{" "}
        {formatYen(summary.total_recommended_bet)}
      </p>
      <p className="text-muted-foreground">{summary.caution_message}</p>
    </div>
  );
}

export function PredictionResultCard({
  prediction,
}: {
  prediction: LatestPredictionResponse;
}) {
  const ticketsToShow =
    prediction.decision === "BET"
      ? prediction.tickets
      : (prediction.reference_tickets ?? []);

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="flex items-center gap-2 text-base">
          {prediction.decision === "NO_BET" ? "レース見送り" : "購入候補馬券"}
          {prediction.fallback_used && (
            <Badge variant="secondary">フォールバック実行</Badge>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <PatInstructionPanel
          tickets={ticketsToShow}
          isReference={prediction.decision === "NO_BET"}
        />
        <div className="text-muted-foreground hidden space-y-1 sm:block">
          <p>
            データ世代: {formatDataVersionTimestamp(prediction.data_version)}
          </p>
          <p>スナップショット: {formatJstTimestamp(prediction.snapshot_at)}</p>
        </div>
        <div className="space-y-2">
          {prediction.decision === "NO_BET" ? (
            <NoBetSection prediction={prediction} />
          ) : (
            prediction.tickets.map((ticket) => (
              <div
                key={buildTicketKey(ticket)}
                className="rounded-md border p-3"
              >
                <p className="flex items-center gap-2 font-medium">
                  <span>{formatTicketSelection(ticket)}</span>
                  <Badge variant="secondary">
                    {getBetTypeLabel(ticket.bet_type)}
                  </Badge>
                </p>
                <p className="text-muted-foreground">
                  推奨投資: {ticket.recommended_bet_unit}円 / 信頼度:{" "}
                  {(ticket.confidence * 100).toFixed(1)}% / 期待値指数:{" "}
                  {ticket.expected_return_index.toFixed(2)}
                </p>
              </div>
            ))
          )}
        </div>
        <StrategySummarySection summary={prediction.strategy_summary} />
      </CardContent>
    </Card>
  );
}
