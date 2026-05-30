import { getBetTypeLabel } from "@/lib/bet-types";
import { formatPayoutMultipleLabel, formatYen } from "@/lib/format-utils";
import { buildPatInstructionLines } from "@/lib/pat-instruction-lines";
import type {
  LatestPredictionResponse,
  PredictionEvaluationResponse,
  RaceDetail,
} from "@/lib/types";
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

/** 確定払戻との突合せ結果（投資・損益・的中券の払戻）を表示する。 */
export function PredictionEvaluationPanel({
  prediction,
  evaluation,
  evaluating,
  evaluationError,
  race,
}: {
  prediction: LatestPredictionResponse;
  evaluation: PredictionEvaluationResponse | null;
  evaluating: boolean;
  evaluationError: string | null;
  race?: RaceDetail | null;
}) {
  if (prediction.decision !== "BET") {
    return null;
  }
  if (!evaluating && evaluation == null && evaluationError == null) {
    return null;
  }
  return (
    <div className="rounded-md border border-slate-300 bg-slate-50/90 p-3 dark:border-slate-600 dark:bg-slate-900/40">
      <p className="mb-2 text-sm font-semibold">
        評価結果（確定払戻との突合せ）
      </p>
      {evaluating ? (
        <p className="text-muted-foreground text-xs">算出中である…</p>
      ) : null}
      {evaluationError ? (
        <p className="text-destructive text-sm">{evaluationError}</p>
      ) : null}
      {evaluation != null && !evaluating ? (
        <>
          <div className="mb-3 flex flex-wrap gap-x-4 gap-y-1 text-xs">
            <span>
              投資計{" "}
              <span className="font-numeric font-semibold tabular-nums">
                {formatYen(evaluation.total_stake_jpy)}
              </span>
            </span>
            <span>
              損益{" "}
              <span
                className={cn(
                  "font-numeric font-semibold tabular-nums",
                  evaluation.total_profit_jpy >= 0
                    ? "text-emerald-700 dark:text-emerald-400"
                    : "text-rose-700 dark:text-rose-400",
                )}
              >
                {evaluation.total_profit_jpy >= 0 ? "+" : ""}
                {formatYen(evaluation.total_profit_jpy)}
              </span>
            </span>
            <span>
              回収率{" "}
              <span className="font-numeric font-semibold tabular-nums">
                {(evaluation.recovery_rate * 100).toFixed(1)}%
              </span>
            </span>
          </div>
          {(evaluation.result_places ?? []).length > 0 ? (
            <p className="text-muted-foreground mb-2 text-xs leading-relaxed">
              <span className="text-foreground font-medium">着順</span>{" "}
              {(evaluation.result_places ?? [])
                .map((p) => formatEvaluationResultPlaceSegment(p, race))
                .join(" ― ")}
            </p>
          ) : null}
          {evaluation.tickets.some((t) => t.is_hit) ? (
            <>
              <div className="font-numeric space-y-2">
                {[...evaluation.tickets]
                  .filter((row) => row.is_hit)
                  .sort((a, b) => a.ticket_index - b.ticket_index)
                  .map((row) => {
                    const ticket = prediction.tickets[row.ticket_index];
                    const compact = (() => {
                      if (!ticket) return `(#${row.ticket_index})`;
                      const patLines = buildPatInstructionLines([ticket]);
                      const c = patLines[0]?.compact?.trim();
                      return c && c.length > 0
                        ? c
                        : String(ticket.horse_number);
                    })();
                    return (
                      <div
                        key={row.ticket_index}
                        className="flex flex-wrap items-baseline gap-2 rounded border bg-white/70 px-2 py-1.5 dark:bg-slate-950/40"
                      >
                        <span className="text-foreground text-lg font-bold tracking-wide tabular-nums">
                          {compact}
                        </span>
                        <span className="text-muted-foreground ml-auto inline-flex flex-wrap items-baseline justify-end gap-x-2 gap-y-0.5 text-right text-xs">
                          <span>{getBetTypeLabel(row.bet_type)}</span>
                          <span className="inline-flex shrink-0 items-baseline tabular-nums">
                            <span>
                              {formatPayoutMultipleLabel(
                                row.payout_amount_per_100,
                              )}
                            </span>
                            <span className="ml-4 text-sm font-semibold text-emerald-800 tabular-nums dark:text-emerald-400">
                              {formatYen(row.return_jpy)}
                            </span>
                          </span>
                        </span>
                      </div>
                    );
                  })}
              </div>
              <div className="mt-2 flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                <span className="text-muted-foreground text-xs font-medium">
                  合計払戻金額
                </span>
                <span className="text-foreground font-numeric text-sm font-semibold tabular-nums">
                  {formatYen(evaluation.total_return_jpy)}
                </span>
              </div>
            </>
          ) : (
            <p className="text-muted-foreground text-xs">的中なし</p>
          )}
        </>
      ) : null}
    </div>
  );
}
