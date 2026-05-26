"use client";

import { getBetTypeLabel } from "@/lib/bet-types";
import {
  formatPatPanelRaceHeading,
  formatRaceDisplayName,
  formatYen,
} from "@/lib/format-utils";
import { buildPatInstructionLines } from "@/lib/pat-instruction-lines";
import type { LatestPredictionResponse, RaceDetail } from "@/lib/types";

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
    // モバイル時は画面端から端まで広げ、PC で角丸 + 強調 border をつける (Stage 3b §5.1)。
    <div
      className={
        isReference
          ? "-mx-4 border-y border-amber-200 bg-amber-50/60 p-3 md:mx-0 md:rounded-md md:border"
          : "-mx-4 border-y-2 border-emerald-200 bg-emerald-50/80 p-3 md:mx-0 md:rounded-md md:border-2"
      }
    >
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
      <div className="space-y-2 font-mono">
        {lines.map((line) => (
          <div
            key={line.key}
            className="flex flex-wrap items-baseline gap-2 rounded border bg-white/70 px-2 py-1.5"
          >
            <span className="text-foreground text-lg font-bold tracking-wide tabular-nums">
              {line.compact}
            </span>
            <span className="text-muted-foreground hidden text-xs sm:inline">
              {line.label}
            </span>
            <span className="text-muted-foreground ml-auto text-right text-xs sm:hidden">
              {getBetTypeLabel(line.betType)} {line.amountText}
            </span>
            <span className="ml-auto hidden text-xs sm:inline">
              {line.amountText}
            </span>
          </div>
        ))}
      </div>
      <div className="mt-2 flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <span className="text-muted-foreground text-xs font-medium">
          合計購入金額（推奨投資の合計）
        </span>
        <span className="text-foreground font-mono text-sm font-semibold tabular-nums">
          {formatYen(totalRecommendedJpy)}
        </span>
      </div>
    </div>
  );
}
