"use client";

import type { ReactNode } from "react";

import { Badge } from "@/components/ui/badge";
import { getBetTypeLabel } from "@/lib/bet-types";
import { formatYen } from "@/lib/format-utils";
import {
  buildPatInstructionLines,
  type PatInstructionLine,
} from "@/lib/pat-instruction-lines";
import type { LatestPredictionResponse, RaceDetail } from "@/lib/types";
import { cn } from "@/lib/utils";

/** PAT 行 label 先頭の券種表記を除き、馬番・式の説明部分のみ返す。 */
function stripBetTypePrefixFromPatLabel(
  label: string,
  betType: PatInstructionLine["betType"],
): string {
  const prefix = getBetTypeLabel(betType);
  if (label.startsWith(`${prefix} `)) {
    return label.slice(prefix.length + 1).trim();
  }
  if (label.startsWith(prefix)) {
    return label.slice(prefix.length).trim();
  }
  return label.trim();
}

function resolvePatSelectionTexts(
  line: Pick<PatInstructionLine, "compact" | "label" | "betType">,
): { compactText: string; descriptiveText: string } {
  const stripped = stripBetTypePrefixFromPatLabel(line.label, line.betType);
  const descriptiveText = stripped.length > 0 ? stripped : line.compact;
  return { compactText: line.compact, descriptiveText };
}

/** 推奨馬券・的中馬券リストの1行（モバイル/デスクトップの表示を統一）。 */
function PatInstructionTrailing({
  trailingAuxText,
  trailingText,
  isReference,
  className,
}: {
  trailingAuxText?: string;
  trailingText: string;
  isReference: boolean;
  className?: string;
}) {
  const hasAux = trailingAuxText != null && trailingAuxText.trim().length > 0;

  return (
    <span
      className={cn(
        "font-numeric ml-auto inline-flex shrink-0 items-baseline justify-end",
        className,
      )}
    >
      {hasAux ? (
        <span
          className={cn(
            "text-xs font-normal",
            isReference ? "text-muted-foreground/70" : "text-muted-foreground",
          )}
        >
          {trailingAuxText}
        </span>
      ) : null}
      <span
        className={cn(
          "text-sm font-semibold",
          hasAux && "ml-4",
          isReference
            ? "text-muted-foreground/75 font-normal"
            : "text-foreground",
        )}
      >
        {trailingText}
      </span>
    </span>
  );
}

export function PatInstructionListRow({
  line,
  trailingText,
  trailingAuxText,
  isReference = false,
  /**
   * compact: 全幅で compact 表記（的中馬券など）。
   * responsive: モバイルは compact、PC は label から券種を除いた馬番説明。
   */
  selectionPresentation = "responsive",
}: {
  line: Pick<PatInstructionLine, "compact" | "label" | "betType">;
  trailingText: string;
  /** 金額の直前に表示する補助文言（例: 払戻倍率1.2倍）。 */
  trailingAuxText?: string;
  isReference?: boolean;
  selectionPresentation?: "compact" | "responsive";
}) {
  const { compactText, descriptiveText } = resolvePatSelectionTexts(line);
  const selectionClassName = cn(
    "font-numeric leading-snug",
    selectionPresentation === "compact"
      ? "text-lg leading-none tracking-wide"
      : "text-lg leading-none tracking-wide sm:text-xs sm:font-normal sm:tracking-normal",
    isReference
      ? "text-muted-foreground/75 font-normal"
      : selectionPresentation === "compact"
        ? "text-foreground font-semibold"
        : "text-foreground font-semibold sm:text-muted-foreground",
  );

  return (
    <div className="flex items-center gap-3 px-3 py-2 sm:items-baseline sm:gap-2 sm:py-1.5">
      <Badge
        variant="secondary"
        className={cn(
          "shrink-0 px-2 py-0.5 text-[11px] font-medium tracking-normal",
          isReference && "text-muted-foreground/80 bg-muted/50",
        )}
      >
        {getBetTypeLabel(line.betType)}
      </Badge>
      {selectionPresentation === "compact" ? (
        <span className={selectionClassName}>{compactText}</span>
      ) : (
        <>
          <span className={cn(selectionClassName, "sm:hidden")}>
            {compactText}
          </span>
          <span className={cn(selectionClassName, "hidden sm:inline")}>
            {descriptiveText}
          </span>
        </>
      )}
      <PatInstructionTrailing
        trailingAuxText={trailingAuxText}
        trailingText={trailingText}
        isReference={isReference}
        className="text-right sm:hidden"
      />
      <PatInstructionTrailing
        trailingAuxText={trailingAuxText}
        trailingText={trailingText}
        isReference={isReference}
        className="hidden sm:inline"
      />
    </div>
  );
}

export function PatInstructionListFooter({
  label,
  amountText,
  isReference = false,
}: {
  label: string;
  amountText: string;
  isReference?: boolean;
}) {
  return (
    <div
      className={cn(
        "flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1 px-3 py-2",
        isReference ? "bg-muted/15" : "bg-muted/30",
      )}
    >
      <span
        className={cn(
          "text-xs font-medium",
          isReference ? "text-muted-foreground/70" : "text-muted-foreground",
        )}
      >
        {label}
      </span>
      <span
        className={cn(
          "font-numeric text-sm",
          isReference
            ? "text-muted-foreground/75 font-normal"
            : "text-foreground font-semibold",
        )}
      >
        {amountText}
      </span>
    </div>
  );
}

function resolvePatSectionHeading(
  isReference: boolean,
  race: RaceDetail | null | undefined,
): { title: string; subtitle: string | null } {
  if (race != null) {
    return {
      title: isReference ? "参考候補" : "推奨馬券",
      subtitle: isReference ? "購入非推奨" : null,
    };
  }
  return {
    title: isReference ? "PAT買い方（参考・購入非推奨）" : "PAT買い方指示",
    subtitle: null,
  };
}

export function PatInstructionPanel({
  tickets,
  isReference,
  race,
  headingTrailing,
}: {
  tickets: LatestPredictionResponse["tickets"];
  isReference: boolean;
  race?: RaceDetail | null;
  /** 見出し行の右端（例: 勝負度） */
  headingTrailing?: ReactNode;
}) {
  if (tickets.length === 0) return null;
  const lines = buildPatInstructionLines(tickets);
  const totalRecommendedJpy = tickets.reduce(
    (sum, t) => sum + t.recommended_bet_unit,
    0,
  );
  const { title, subtitle } = resolvePatSectionHeading(isReference, race);

  return (
    <div className="space-y-2">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
        <div className="space-y-0.5">
          <p
            className={cn(
              "text-xs font-medium",
              isReference
                ? "text-muted-foreground/80"
                : "text-muted-foreground",
            )}
          >
            {title}
          </p>
          {subtitle ? (
            <p className="text-muted-foreground/70 text-[10px] font-medium">
              {subtitle}
            </p>
          ) : null}
        </div>
        {headingTrailing}
      </div>

      <div
        className={cn(
          "list-edge divide-border font-numeric divide-y overflow-hidden",
          isReference &&
            "border-muted-foreground/25 divide-muted-foreground/15 rounded-md border border-dashed opacity-60",
        )}
      >
        {lines.map((line) => (
          <PatInstructionListRow
            key={line.key}
            line={line}
            trailingText={line.amountText}
            isReference={isReference}
          />
        ))}
        <PatInstructionListFooter
          label="合計購入金額"
          amountText={formatYen(totalRecommendedJpy)}
          isReference={isReference}
        />
      </div>
    </div>
  );
}
