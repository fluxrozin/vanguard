"use client";

import {
  SegmentedControl,
  SegmentedControlItem,
} from "@/components/ui/segmented-control";
import {
  PLAY_RACE_STANCE_UI_CHOICES,
  type PlayRaceStanceUiKey,
} from "@/constants/play-race-stance";
import { cn } from "@/lib/utils";

interface PlayRaceStanceFieldProps {
  value: PlayRaceStanceUiKey;
  onChange: (value: PlayRaceStanceUiKey) => void;
  disabled?: boolean;
  remainingJpy: number | null;
}

function formatStanceBudget(value: number | null | undefined): string | null {
  if (value == null || !Number.isFinite(value)) {
    return null;
  }
  return `${value.toLocaleString("ja-JP")} 円`;
}

function resolvePlayStanceBudgetCap(
  choiceValue: PlayRaceStanceUiKey,
  remainingJpy: number | null,
): number | null {
  if (remainingJpy == null || remainingJpy <= 0) {
    return null;
  }
  if (choiceValue === "all_in") {
    return remainingJpy;
  }
  return Math.min(remainingJpy, Math.max(Math.floor(remainingJpy * 0.3), 100));
}

export function PlayRaceStanceField({
  value,
  onChange,
  disabled = false,
  remainingJpy,
}: PlayRaceStanceFieldProps) {
  const selectedLabel =
    PLAY_RACE_STANCE_UI_CHOICES.find((choice) => choice.value === value)
      ?.label ?? "通常";

  return (
    <div className="space-y-2" data-testid="play-race-stance-field">
      <div className="flex items-baseline gap-2 text-xs">
        <span className="font-medium">買い方</span>
        <span className="text-foreground font-semibold">{selectedLabel}</span>
      </div>
      <SegmentedControl
        type="single"
        value={value}
        onValueChange={(next) => {
          if (!next) {
            return;
          }
          onChange(next as PlayRaceStanceUiKey);
        }}
        disabled={disabled}
      >
        {PLAY_RACE_STANCE_UI_CHOICES.map((choice) => {
          const budgetLabel = formatStanceBudget(
            resolvePlayStanceBudgetCap(choice.value, remainingJpy),
          );
          return (
            <SegmentedControlItem
              key={choice.value}
              value={choice.value}
              aria-label={choice.label}
            >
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
            </SegmentedControlItem>
          );
        })}
      </SegmentedControl>
    </div>
  );
}
