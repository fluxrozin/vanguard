"use client";

import { Badge } from "@/components/ui/badge";
import { getBetTypeLabel } from "@/lib/bet-types";
import {
  formatPatPanelRaceHeading,
  formatRaceDisplayName,
  formatYen,
} from "@/lib/format-utils";
import { buildPatInstructionLines } from "@/lib/pat-instruction-lines";
import type { LatestPredictionResponse, RaceDetail } from "@/lib/types";
import { cn } from "@/lib/utils";

export function PatInstructionPanel({
  tickets,
  isReference,
  race,
}: {
  tickets: LatestPredictionResponse["tickets"];
  isReference: boolean;
  race?: RaceDetail | null;
}) {
  if (tickets.length === 0) return null;
  const lines = buildPatInstructionLines(tickets);
  const totalRecommendedJpy = tickets.reduce(
    (sum, t) => sum + t.recommended_bet_unit,
    0,
  );
  const headingDesktop =
    race != null
      ? formatPatPanelRaceHeading(race)
      : isReference
        ? "PAT買い方（参考・購入非推奨）"
        : "PAT買い方指示";
  const headingDesktopSub =
    race != null && isReference ? "購入非推奨（参考表示）" : null;
  const headingMobile =
    race != null
      ? formatPatPanelRaceHeading(race)
      : isReference
        ? "PAT買い方（参考）"
        : "PAT買い方指示";

  return (
    <div className="space-y-2">
      {race != null ? (
        <>
          <p className="text-foreground mb-1 hidden text-sm leading-snug font-semibold sm:block">
            {formatRaceDisplayName(race)}
          </p>
          <p className="text-foreground mb-1 hidden text-xs leading-snug font-semibold sm:block">
            {headingDesktop}
          </p>
          {headingDesktopSub ? (
            <p className="text-muted-foreground mb-2 hidden text-[10px] font-medium sm:block">
              {headingDesktopSub}
            </p>
          ) : null}
        </>
      ) : (
        <p className="text-muted-foreground mb-2 hidden text-xs font-semibold tracking-wide uppercase sm:block">
          {headingDesktop}
        </p>
      )}
      <div className="mb-2 space-y-1 sm:hidden">
        {race != null ? (
          <p className="text-foreground text-base leading-snug font-semibold">
            {formatRaceDisplayName(race)}
          </p>
        ) : null}
        <p className="text-foreground text-sm leading-snug font-semibold">
          {headingMobile}
        </p>
      </div>

      <div
        className={cn(
          "divide-border font-numeric divide-y overflow-hidden rounded-md border",
          isReference ? "border-amber-200" : "border-border",
        )}
      >
        {lines.map((line) => (
          <div
            key={line.key}
            className="flex items-center gap-3 px-3 py-2 sm:items-baseline sm:gap-2 sm:py-1.5"
          >
            <Badge
              variant="secondary"
              className="shrink-0 px-2 py-0.5 text-[11px] font-medium tracking-normal sm:hidden"
            >
              {getBetTypeLabel(line.betType)}
            </Badge>
            <span className="text-foreground text-lg leading-none font-bold tracking-wide tabular-nums">
              {line.compact}
            </span>
            <span className="text-muted-foreground hidden text-xs sm:inline">
              {line.label}
            </span>
            <span className="text-foreground ml-auto text-right text-sm font-semibold tabular-nums sm:hidden">
              {line.amountText}
            </span>
            <span className="ml-auto hidden text-xs sm:inline">
              {line.amountText}
            </span>
          </div>
        ))}
        <div className="bg-muted/30 flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1 px-3 py-2">
          <span className="text-muted-foreground text-xs font-medium">
            合計購入金額（推奨投資の合計）
          </span>
          <span className="text-foreground text-sm font-semibold tabular-nums">
            {formatYen(totalRecommendedJpy)}
          </span>
        </div>
      </div>
    </div>
  );
}
