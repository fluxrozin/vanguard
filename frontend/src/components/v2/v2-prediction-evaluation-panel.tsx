"use client";

import { Badge } from "@/components/ui/badge";
import {
  PatInstructionListFooter,
  PatInstructionListRow,
} from "@/components/pat-instruction-panel";
import { formatPayoutHitAuxLabel, formatYen } from "@/lib/format-utils";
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
            <div className="space-y-2">
              <p className="text-muted-foreground text-xs font-medium">
                的中馬券
              </p>
              <div className="list-edge divide-border font-numeric divide-y overflow-hidden">
                {[...evaluation.tickets]
                  .filter((row) => row.is_hit)
                  .sort((a, b) => a.ticket_index - b.ticket_index)
                  .map((row) => {
                    const ticket = prediction.tickets[row.ticket_index];
                    const patLine = ticket
                      ? buildPatInstructionLines([ticket])[0]
                      : null;
                    const line = patLine ?? {
                      compact: `#${row.ticket_index}`,
                      label: "",
                      betType: row.bet_type,
                    };

                    return (
                      <PatInstructionListRow
                        key={row.ticket_index}
                        line={line}
                        selectionPresentation="compact"
                        trailingAuxText={formatPayoutHitAuxLabel(
                          row.payout_amount_per_100,
                          row.payout_popularity,
                        )}
                        trailingText={formatYen(row.return_jpy)}
                      />
                    );
                  })}
                <PatInstructionListFooter
                  label="合計払戻金額"
                  amountText={formatYen(evaluation.total_return_jpy)}
                />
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
