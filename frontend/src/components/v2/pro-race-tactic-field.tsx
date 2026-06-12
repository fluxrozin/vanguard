"use client";

import {
  SegmentedControl,
  SegmentedControlItem,
} from "@/components/ui/segmented-control";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import {
  PRO_RACE_TACTIC_HINTS,
  PRO_RACE_TACTIC_SEALED_REASON,
  getProRaceTacticUiChoices,
  isProRaceTacticSealedForUi,
  resolveProRaceTacticDisplayLabel,
  type ProRaceTacticKey,
  type ProRaceTacticUiKey,
  type TacticProfileVersion,
} from "@/constants/pro-race-tactic";
import {
  formatProRaceTacticStreakSummary,
  PRO_RACE_TACTIC_STREAK_COPY,
  resolveProRaceTacticStreakRow,
  type ProRaceTacticStreakReference,
} from "@/constants/pro-race-tactic-streak";
import { cn } from "@/lib/utils";

const PRO_RACE_TACTIC_SEGMENT_VALUE = {
  standard: "standard",
} as const;

function toProRaceTacticSegmentValue(value: ProRaceTacticUiKey | null): string {
  return value ?? PRO_RACE_TACTIC_SEGMENT_VALUE.standard;
}

function fromProRaceTacticSegmentValue(
  value: string,
): ProRaceTacticUiKey | null {
  if (value === PRO_RACE_TACTIC_SEGMENT_VALUE.standard) {
    return null;
  }
  return value as ProRaceTacticUiKey;
}

export type ProRaceTacticBudgetCaps = Partial<
  Record<ProRaceTacticUiKey | "standard" | "gamble", number>
>;

interface ProRaceTacticFieldProps {
  value: ProRaceTacticUiKey | null;
  onChange: (value: ProRaceTacticUiKey | null) => void;
  disabled?: boolean;
  tacticBudgetCaps?: ProRaceTacticBudgetCaps | null;
  tacticStreakReference?: ProRaceTacticStreakReference | null;
  /** 旧 v2 snapshot の aggressive 表示用 */
  rawProRaceTactic?: ProRaceTacticKey | null;
  tacticProfileVersion?: TacticProfileVersion | null;
  /** Q4 封印中の UI キー（API 正本） */
  sealedTactics?: ReadonlyArray<string> | null;
}

function formatTacticBudget(value: number | undefined): string | null {
  if (value == null || !Number.isFinite(value)) {
    return null;
  }
  return `${value.toLocaleString("ja-JP")} 円`;
}

function resolveTacticBudgetCap(
  choiceValue: ProRaceTacticUiKey | null,
  caps: ProRaceTacticBudgetCaps | null | undefined,
): number | undefined {
  if (!caps) {
    return undefined;
  }
  const key = choiceValue ?? "standard";
  if (choiceValue === "focus") {
    return caps.focus ?? caps.gamble;
  }
  return caps[key];
}

export function ProRaceTacticField({
  value,
  onChange,
  disabled = false,
  tacticBudgetCaps = null,
  tacticStreakReference = null,
  rawProRaceTactic = null,
  tacticProfileVersion = null,
  sealedTactics = null,
}: ProRaceTacticFieldProps) {
  const choices = getProRaceTacticUiChoices();
  const selectedLabel = resolveProRaceTacticDisplayLabel(
    rawProRaceTactic,
    value,
    { tacticProfileVersion },
  );
  const streakTacticKey = value ?? "standard";
  const streakSummary = formatProRaceTacticStreakSummary(
    resolveProRaceTacticStreakRow(tacticStreakReference, streakTacticKey),
  );

  return (
    <div className="space-y-2" data-testid="pro-race-tactic-field">
      <div className="flex items-baseline gap-2 text-xs">
        <span className="font-medium">戦術</span>
        <span className="text-foreground font-semibold">{selectedLabel}</span>
      </div>
      <TooltipProvider delayDuration={300}>
        <SegmentedControl
          type="single"
          value={toProRaceTacticSegmentValue(value)}
          onValueChange={(next) => {
            if (!next) {
              return;
            }
            const uiKey = fromProRaceTacticSegmentValue(next);
            if (isProRaceTacticSealedForUi(uiKey, sealedTactics)) {
              return;
            }
            onChange(uiKey);
          }}
          disabled={disabled}
          className="h-auto flex-wrap gap-1"
        >
          {choices.map((choice) => {
            const segmentValue = toProRaceTacticSegmentValue(choice.value);
            const hintKey = choice.value ?? "standard";
            const sealed = isProRaceTacticSealedForUi(
              choice.value,
              sealedTactics,
            );
            const budgetLabel = formatTacticBudget(
              resolveTacticBudgetCap(choice.value, tacticBudgetCaps),
            );
            return (
              <SegmentedControlItem
                key={segmentValue}
                value={segmentValue}
                aria-label={choice.label}
                disabled={sealed}
                className="min-w-[4.5rem] flex-1 px-2 py-1.5 text-xs"
              >
                <Tooltip>
                  <TooltipTrigger asChild>
                    <span className="flex w-full flex-col items-center justify-center gap-0.5">
                      <span>{choice.label}</span>
                      {sealed ? (
                        <span className="text-muted-foreground/60 text-[10px] font-normal">
                          封印
                        </span>
                      ) : null}
                      {budgetLabel && !sealed ? (
                        <span
                          className={cn(
                            "text-muted-foreground/60 hidden text-[10px] font-normal tabular-nums md:block",
                            "group-data-[state=on]:text-primary-foreground/80",
                          )}
                        >
                          上限 {budgetLabel}
                        </span>
                      ) : null}
                    </span>
                  </TooltipTrigger>
                  <TooltipContent side="bottom" className="max-w-xs text-xs">
                    {sealed
                      ? PRO_RACE_TACTIC_SEALED_REASON
                      : PRO_RACE_TACTIC_HINTS[hintKey]}
                  </TooltipContent>
                </Tooltip>
              </SegmentedControlItem>
            );
          })}
        </SegmentedControl>
      </TooltipProvider>
      {streakSummary ? (
        <p
          className="text-muted-foreground text-[11px] leading-snug"
          data-testid="pro-race-tactic-streak-hint"
        >
          {PRO_RACE_TACTIC_STREAK_COPY.hintTitle}: {streakSummary}
        </p>
      ) : null}
    </div>
  );
}
