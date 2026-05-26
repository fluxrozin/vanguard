"use client";

import { Button } from "@/components/ui/button";
import {
  PRO_RACE_TACTIC_UI_CHOICES,
  type ProRaceTacticUiKey,
} from "@/constants/pro-race-tactic";
import { cn } from "@/lib/utils";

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
  return (
    <div className="space-y-2" data-testid="pro-race-tactic-field">
      <p className="text-xs font-medium">戦術</p>
      <div className="flex flex-wrap gap-2">
        {PRO_RACE_TACTIC_UI_CHOICES.map((choice) => {
          const selected = value === choice.value;
          const budgetLabel = formatTacticBudget(
            resolveTacticBudgetCap(choice.value, tacticBudgetCaps),
          );
          return (
            <Button
              key={choice.label}
              type="button"
              variant={selected ? "default" : "outline"}
              size="sm"
              disabled={disabled}
              className={cn(
                "h-auto min-h-8 flex-col gap-0.5 py-1",
                choice.value === null && "shrink-0",
              )}
              onClick={() => onChange(choice.value)}
            >
              <span>{choice.label}</span>
              {budgetLabel && (
                <span
                  className={cn(
                    "text-[10px] font-normal tabular-nums",
                    selected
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
      {tacticBudgetCaps && (
        <p className="text-muted-foreground text-[11px]">
          保守は設定上限の 60% 目安。分散・積極も設定の 1 レース上限を超えない。
        </p>
      )}
    </div>
  );
}
