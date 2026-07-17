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
  fromTrialPresetSegmentValue,
  getTrialPresetUiChoices,
  trialPresetSegmentValue,
  TRIAL_PRESET_UI_DISABLED_REASON,
  type ProRaceTacticFieldValue,
} from "@/constants/preset-trial-ui";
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

function toSegmentValue(value: ProRaceTacticFieldValue): string {
  if (value === "steady" || value === "l4_participation") {
    return trialPresetSegmentValue(value);
  }
  return value ?? PRO_RACE_TACTIC_SEGMENT_VALUE.standard;
}

function fromSegmentValue(value: string): ProRaceTacticFieldValue {
  const trialKey = fromTrialPresetSegmentValue(value);
  if (trialKey) {
    return trialKey;
  }
  if (value === PRO_RACE_TACTIC_SEGMENT_VALUE.standard) {
    return null;
  }
  return value as ProRaceTacticUiKey;
}

export type ProRaceTacticBudgetCaps = Partial<
  Record<ProRaceTacticUiKey | "standard" | "gamble", number>
>;

interface ProRaceTacticFieldProps {
  value: ProRaceTacticFieldValue;
  onChange: (value: ProRaceTacticFieldValue) => void;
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

function resolveDisplayUiKey(
  value: ProRaceTacticFieldValue,
): ProRaceTacticUiKey | null {
  if (value === "steady" || value === "l4_participation") {
    return null;
  }
  return value;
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
  const trialChoices = getTrialPresetUiChoices();
  const displayUiKey = resolveDisplayUiKey(value);
  const selectedLabel =
    value === "steady" || value === "l4_participation"
      ? resolveProRaceTacticDisplayLabel(value, null, { tacticProfileVersion })
      : resolveProRaceTacticDisplayLabel(rawProRaceTactic, displayUiKey, {
          tacticProfileVersion,
        });
  const streakTacticKey = displayUiKey ?? "standard";
  const streakSummary = formatProRaceTacticStreakSummary(
    resolveProRaceTacticStreakRow(tacticStreakReference, streakTacticKey),
  );
  const streakHint =
    streakSummary ??
    (tacticStreakReference?.available
      ? PRO_RACE_TACTIC_STREAK_COPY.missingTactic
      : null);

  return (
    <div className="space-y-2" data-testid="pro-race-tactic-field">
      <div className="flex items-baseline gap-2 text-xs">
        <span className="font-medium">戦術</span>
        <span className="text-foreground font-semibold">{selectedLabel}</span>
      </div>
      <TooltipProvider delayDuration={300}>
        <SegmentedControl
          type="single"
          value={toSegmentValue(value)}
          onValueChange={(next) => {
            if (!next) {
              return;
            }
            const fieldValue = fromSegmentValue(next);
            if (
              fieldValue !== "steady" &&
              fieldValue !== "l4_participation" &&
              isProRaceTacticSealedForUi(fieldValue, sealedTactics)
            ) {
              return;
            }
            onChange(fieldValue);
          }}
          disabled={disabled}
          className="h-auto flex-wrap gap-1"
        >
          {choices.map((choice) => {
            const segmentValue = toSegmentValue(choice.value);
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
          {trialChoices.map((trial) => (
            <SegmentedControlItem
              key={trial.segmentKey}
              value={trialPresetSegmentValue(trial.segmentKey)}
              aria-label={`${trial.label}（試験）`}
              disabled={!trial.apiWired || disabled}
              className={cn(
                "min-w-[4.5rem] flex-1 px-2 py-1.5 text-xs",
                !trial.apiWired && "opacity-70",
              )}
            >
              <Tooltip>
                <TooltipTrigger asChild>
                  <span className="flex w-full flex-col items-center justify-center gap-0.5">
                    <span>{trial.label}</span>
                    <span className="text-muted-foreground/60 text-[10px] font-normal">
                      試験
                    </span>
                  </span>
                </TooltipTrigger>
                <TooltipContent side="bottom" className="max-w-xs text-xs">
                  {!trial.apiWired ? (
                    <>
                      {TRIAL_PRESET_UI_DISABLED_REASON}
                      <br />
                    </>
                  ) : null}
                  {trial.hint}
                </TooltipContent>
              </Tooltip>
            </SegmentedControlItem>
          ))}
        </SegmentedControl>
      </TooltipProvider>
      {streakHint ? (
        <p
          className="text-muted-foreground text-[11px] leading-snug"
          data-testid="pro-race-tactic-streak-hint"
        >
          {PRO_RACE_TACTIC_STREAK_COPY.hintTitle}: {streakHint}
        </p>
      ) : null}
    </div>
  );
}

export type { ProRaceTacticFieldValue };
