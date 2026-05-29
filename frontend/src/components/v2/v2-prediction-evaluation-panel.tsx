"use client";

import { Badge } from "@/components/ui/badge";
import { getBetTypeLabel } from "@/lib/bet-types";
import { formatYen } from "@/lib/format-utils";
import { buildPatInstructionLines } from "@/lib/pat-instruction-lines";
import type {
  LatestPredictionResponse,
  PredictionEvaluationResponse,
  RaceDetail,
} from "@/lib/types";
import { VG_STATE_BADGE } from "@/lib/vg-state-badge";
import { cn } from "@/lib/utils";

function formatEvaluationResultPlaceSegment(
  place: NonNullable<PredictionEvaluationResponse["result_places"]>[number],
  race: RaceDetail | null | undefined,
): string {
  const popularity = race?.entries.find(
    (e) => e.horse_number === place.horse_number,
  )?.popularity;
  const popSuffix =
    typeof popularity === "number" &&
    Number.isFinite(popularity) &&
    popularity > 0
      ? ` (${popularity}人気)`
      : "";
  return `${place.finish_position}着 ${place.horse_number}${popSuffix}`;
}

interface V2PredictionEvaluationPanelProps {
  prediction: LatestPredictionResponse;
  evaluation: PredictionEvaluationResponse | null;
  evaluating: boolean;
  evaluationError: string | null;
  race?: RaceDetail | null;
}

/** v2 レース詳細: 確定払戻との突合せ結果。 */
export function V2PredictionEvaluationPanel({
  prediction,
  evaluation,
  evaluating,
  evaluationError,
  race = null,
}: V2PredictionEvaluationPanelProps) {
  if (prediction.decision !== "BET") {
    return null;
  }
  if (!evaluating && evaluation == null && evaluationError == null) {
    return null;
  }

  const hasHit =
    evaluation != null && evaluation.tickets.some((row) => row.is_hit);
  const outcomeBadge =
    evaluation != null && !evaluating
      ? hasHit
        ? { label: "的中", className: VG_STATE_BADGE.success }
        : { label: "外れ", className: VG_STATE_BADGE.destructive }
      : null;

  return (
    <div
      className="space-y-3 border-t pt-4"
      data-testid="v2-prediction-evaluation"
    >
      <div className="flex flex-wrap items-center gap-2">
        <p className="text-muted-foreground text-xs font-medium">評価結果</p>
        {outcomeBadge ? (
          <Badge variant="outline" className={outcomeBadge.className}>
            {outcomeBadge.label}
          </Badge>
        ) : null}
      </div>

      {evaluating ? (
        <p className="text-muted-foreground text-xs">評価を読込中…</p>
      ) : null}

      {evaluationError ? (
        <p className="text-destructive text-xs">{evaluationError}</p>
      ) : null}

      {evaluation != null && !evaluating ? (
        <div className="space-y-3">
          <div className="rounded-md border px-3 py-2 text-xs">
            <dl className="font-numeric grid grid-cols-3 gap-x-3 gap-y-2 tabular-nums">
              <div>
                <dt className="text-muted-foreground font-medium">投資計</dt>
                <dd className="text-foreground mt-0.5 font-semibold">
                  {formatYen(evaluation.total_stake_jpy)}
                </dd>
              </div>
              <div>
                <dt className="text-muted-foreground font-medium">損益</dt>
                <dd
                  className={cn(
                    "mt-0.5 font-semibold",
                    evaluation.total_profit_jpy >= 0
                      ? "text-vg-success-fg"
                      : "text-vg-destructive-fg",
                  )}
                >
                  {evaluation.total_profit_jpy >= 0 ? "+" : ""}
                  {formatYen(evaluation.total_profit_jpy)}
                </dd>
              </div>
              <div>
                <dt className="text-muted-foreground font-medium">回収率</dt>
                <dd className="text-foreground mt-0.5 font-semibold">
                  {(evaluation.recovery_rate * 100).toFixed(1)}%
                </dd>
              </div>
            </dl>
            {(evaluation.result_places ?? []).length > 0 ? (
              <p className="text-muted-foreground mt-2 leading-relaxed">
                <span className="text-foreground font-medium">着順</span>{" "}
                {(evaluation.result_places ?? [])
                  .map((place) =>
                    formatEvaluationResultPlaceSegment(place, race),
                  )
                  .join(" ― ")}
              </p>
            ) : null}
          </div>

          {hasHit ? (
            <div className="list-edge divide-border font-numeric divide-y overflow-hidden rounded-md border">
              {[...evaluation.tickets]
                .filter((row) => row.is_hit)
                .sort((a, b) => a.ticket_index - b.ticket_index)
                .map((row) => {
                  const ticket = prediction.tickets[row.ticket_index];
                  const patLines = ticket
                    ? buildPatInstructionLines([ticket])
                    : [];
                  const compact =
                    patLines[0]?.compact?.trim() ||
                    (ticket
                      ? String(ticket.horse_number)
                      : `#${row.ticket_index}`);
                  const payoutMultipleText = (
                    row.payout_amount_per_100 / 100
                  ).toFixed(1);

                  return (
                    <div
                      key={row.ticket_index}
                      className="flex items-center gap-3 px-3 py-2 sm:items-baseline sm:gap-2 sm:py-1.5"
                    >
                      <Badge
                        variant="secondary"
                        className="shrink-0 px-2 py-0.5 text-[11px] font-medium tracking-normal sm:hidden"
                      >
                        {getBetTypeLabel(row.bet_type)}
                      </Badge>
                      <span className="text-foreground font-mono text-lg leading-none font-semibold tracking-wide tabular-nums">
                        {compact}
                      </span>
                      <span className="text-muted-foreground hidden text-xs sm:inline">
                        {getBetTypeLabel(row.bet_type)} · 払戻倍率
                        {payoutMultipleText}倍
                      </span>
                      <span className="text-foreground ml-auto text-right text-sm font-semibold tabular-nums sm:hidden">
                        {formatYen(row.return_jpy)}
                      </span>
                      <span className="text-foreground ml-auto hidden text-sm font-semibold tabular-nums sm:inline">
                        {formatYen(row.return_jpy)}
                      </span>
                    </div>
                  );
                })}
              <div className="bg-muted/30 flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1 px-3 py-2">
                <span className="text-muted-foreground text-xs font-medium">
                  合計払戻金額(的中馬券)
                </span>
                <span className="text-foreground text-sm font-semibold tabular-nums">
                  {formatYen(evaluation.total_return_jpy)}
                </span>
              </div>
            </div>
          ) : (
            <p className="text-muted-foreground text-xs">的中馬券なし</p>
          )}
        </div>
      ) : null}
    </div>
  );
}
