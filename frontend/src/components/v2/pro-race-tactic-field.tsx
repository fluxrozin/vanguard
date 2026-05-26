"use client";

import { Button } from "@/components/ui/button";
import {
  PRO_RACE_TACTIC_UI_CHOICES,
  type ProRaceTacticUiKey,
} from "@/constants/pro-race-tactic";
import { cn } from "@/lib/utils";

interface ProRaceTacticFieldProps {
  value: ProRaceTacticUiKey | null;
  onChange: (value: ProRaceTacticUiKey | null) => void;
  disabled?: boolean;
}

export function ProRaceTacticField({
  value,
  onChange,
  disabled = false,
}: ProRaceTacticFieldProps) {
  return (
    <div className="space-y-2" data-testid="pro-race-tactic-field">
      <p className="text-xs font-medium">戦術</p>
      <div className="flex flex-wrap gap-2">
        {PRO_RACE_TACTIC_UI_CHOICES.map((choice) => {
          const selected = value === choice.value;
          return (
            <Button
              key={choice.label}
              type="button"
              variant={selected ? "default" : "outline"}
              size="sm"
              disabled={disabled}
              className={cn("h-8", choice.value === null && "shrink-0")}
              onClick={() => onChange(choice.value)}
            >
              {choice.label}
            </Button>
          );
        })}
      </div>
    </div>
  );
}
