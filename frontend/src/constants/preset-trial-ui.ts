/** 試験用プリセット UI（開発のみ · tier=trial · API Phase 2 配線） */

export const TRIAL_PRESET_UI_ENV = "NEXT_PUBLIC_TRIAL_PRESET_UI";

export type TrialPresetSegmentKey = "steady" | "l4_participation";

export type TrialPresetUiChoice = {
  segmentKey: TrialPresetSegmentKey;
  label: string;
  referenceBandPct: readonly [number, number];
  hint: string;
  apiWired: boolean;
};

const TRIAL_PRESET_UI_CHOICES_BASE: readonly Omit<
  TrialPresetUiChoice,
  "apiWired"
>[] = [
  {
    segmentKey: "steady",
    label: "堅実",
    referenceBandPct: [6, 8],
    hint: "試験スロット（shadow 検証中）。購入率 6〜8% 帯 · ROI 約 235%（P3 R2）。開発 Shadow のみ",
  },
  {
    segmentKey: "l4_participation",
    label: "参戦(L4)",
    referenceBandPct: [10, 14],
    hint: "試験スロット（L4 hybrid · shadow 検証中）。購入率 10〜14% 帯 · ROI 約 92%（P3 R2）。開発 Shadow のみ",
  },
] as const;

export const TRIAL_PRESET_UI_DISABLED_REASON =
  "試験プリセットは shadow 検証中です。API 配線後に選択できます";

export function isTrialPresetUiEnabled(): boolean {
  return process.env[TRIAL_PRESET_UI_ENV] === "1";
}

export function isTrialPresetSegmentKey(
  value: string | null | undefined,
): value is TrialPresetSegmentKey {
  return value === "steady" || value === "l4_participation";
}

export function getTrialPresetUiChoices(): readonly TrialPresetUiChoice[] {
  if (!isTrialPresetUiEnabled()) {
    return [];
  }
  const apiWired = isTrialPresetUiEnabled();
  return TRIAL_PRESET_UI_CHOICES_BASE.map((choice) => ({
    ...choice,
    apiWired,
  }));
}

export type ProRaceTacticFieldValue =
  | import("@/constants/pro-race-tactic").ProRaceTacticUiKey
  | null
  | TrialPresetSegmentKey;

export function toProRaceTacticApiValue(
  value: ProRaceTacticFieldValue | undefined,
):
  | TrialPresetSegmentKey
  | import("@/constants/pro-race-tactic").ProRaceTacticUiKey
  | null
  | undefined {
  return value;
}

export function trialPresetSegmentValue(key: TrialPresetSegmentKey): string {
  return `trial-${key}`;
}

export function fromTrialPresetSegmentValue(
  value: string,
): TrialPresetSegmentKey | null {
  if (!value.startsWith("trial-")) {
    return null;
  }
  const key = value.slice("trial-".length);
  return isTrialPresetSegmentKey(key) ? key : null;
}
