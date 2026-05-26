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

export function PlayRaceStanceField({
  value,
  onChange,
  disabled = false,
  remainingJpy,
}: PlayRaceStanceFieldProps) {
  const selected = PLAY_RACE_STANCE_UI_CHOICES.find(
    (choice) => choice.value === value,
  );
  const normalCap =
    remainingJpy != null && remainingJpy > 0
      ? Math.min(remainingJpy, Math.max(Math.floor(remainingJpy * 0.3), 100))
      : null;
  const allInCap = remainingJpy;

  return (
    <div className="space-y-2" data-testid="play-race-stance-field">
      <p className="text-xs font-medium">買い方</p>
      <div className="flex flex-wrap gap-2">
        {PLAY_RACE_STANCE_UI_CHOICES.map((choice) => {
          const isSelected = value === choice.value;
          return (
            <Button
              key={choice.value}
              type="button"
              // Stage 3b §5.3: 選択中は PLAY コーラルで強調
              variant={isSelected ? "play" : "outline"}
              size="sm"
              disabled={disabled}
              className="h-8"
              onClick={() => onChange(choice.value)}
            >
              {choice.label}
            </Button>
          );
        })}
      </div>
      {selected && remainingJpy != null && (
        <p className={cn("text-muted-foreground text-xs")}>
          {value === "all_in" ? (
            <>
              このレース上限目安:{" "}
              <span className="text-foreground font-numeric font-medium tabular-nums">
                {allInCap?.toLocaleString("ja-JP")} 円
              </span>
              （残額フル）
            </>
          ) : (
            <>
              このレース上限目安:{" "}
              <span className="text-foreground font-numeric font-medium tabular-nums">
                {normalCap?.toLocaleString("ja-JP")} 円
              </span>
              （残額の 30%）
            </>
          )}
        </p>
      )}
    </div>
  );
}
