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
  PRO_RACE_TACTIC_UI_CHOICES,
  type ProRaceTacticUiKey,
} from "@/constants/pro-race-tactic";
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
  Record<ProRaceTacticUiKey | "standard", number>
>;

interface ProRaceTacticFieldProps {
  value: ProRaceTacticUiKey | null;
  onChange: (value: ProRaceTacticUiKey | null) => void;
  disabled?: boolean;
  tacticBudgetCaps?: ProRaceTacticBudgetCaps | null;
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
  return caps[key];
}

export function ProRaceTacticField({
  value,
  onChange,
  disabled = false,
  tacticBudgetCaps = null,
}: ProRaceTacticFieldProps) {
  const selectedLabel =
    PRO_RACE_TACTIC_UI_CHOICES.find((choice) => choice.value === value)
      ?.label ?? "標準";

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
            onChange(fromProRaceTacticSegmentValue(next));
          }}
          disabled={disabled}
        >
          {PRO_RACE_TACTIC_UI_CHOICES.map((choice) => {
            const segmentValue = toProRaceTacticSegmentValue(choice.value);
            const hintKey = choice.value ?? "standard";
            const budgetLabel = formatTacticBudget(
              resolveTacticBudgetCap(choice.value, tacticBudgetCaps),
            );
            return (
              <SegmentedControlItem
                key={segmentValue}
                value={segmentValue}
                aria-label={choice.label}
              >
                <Tooltip>
                  <TooltipTrigger asChild>
                    <span className="flex w-full flex-col items-center justify-center gap-0.5">
                      <span>{choice.label}</span>
                      {budgetLabel && (
                        <span
                          className={cn(
                            "text-muted-foreground/60 text-[10px] font-normal tabular-nums",
                            "group-data-[state=on]:text-primary-foreground/80",
                          )}
                        >
                          上限 {budgetLabel}
                        </span>
                      )}
                    </span>
                  </TooltipTrigger>
                  <TooltipContent side="bottom" className="max-w-xs text-xs">
                    {PRO_RACE_TACTIC_HINTS[hintKey]}
                  </TooltipContent>
                </Tooltip>
              </SegmentedControlItem>
            );
          })}
        </SegmentedControl>
      </TooltipProvider>
    </div>
  );
}
