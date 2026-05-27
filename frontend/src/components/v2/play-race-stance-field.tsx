"use client";

import { Button } from "@/components/ui/button";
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
  return (
    <div className="space-y-2" data-testid="play-race-stance-field">
      <p className="text-xs font-medium">買い方</p>
      <div className="flex w-full gap-2">
        {PLAY_RACE_STANCE_UI_CHOICES.map((choice) => {
          const isSelected = value === choice.value;
          const budgetLabel = formatStanceBudget(
            resolvePlayStanceBudgetCap(choice.value, remainingJpy),
          );
          return (
            <Button
              key={choice.value}
              type="button"
              variant={isSelected ? "default" : "outline"}
              size="sm"
              disabled={disabled}
              className="h-auto min-h-8 min-w-0 flex-1 flex-col gap-0.5 py-1"
              onClick={() => onChange(choice.value)}
            >
              <span>{choice.label}</span>
              {budgetLabel && (
                <span
                  className={cn(
                    "text-[10px] font-normal tabular-nums",
                    isSelected
                      ? "text-primary-foreground/80"
                      : "text-muted-foreground",
                  )}
                >
                  上限 {budgetLabel}
                </span>
              )}
            </Button>
          );
        })}
      </div>
    </div>
  );
}
