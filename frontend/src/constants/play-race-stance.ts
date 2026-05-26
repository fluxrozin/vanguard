export type PlayRaceStanceUiKey = "normal" | "all_in";

export const PLAY_RACE_STANCE_UI_CHOICES: ReadonlyArray<{
  value: PlayRaceStanceUiKey;
  label: string;
  description: string;
}> = [
  {
    value: "normal",
    label: "通常",
    description: "残額の 30% までをこのレースの上限とする",
  },
  {
    value: "all_in",
    label: "勝負",
    description: "残額を上限に勝負買い（点数・集中度を上げる）",
  },
];

export function playRaceStanceLabel(
  stance: PlayRaceStanceUiKey | null | undefined,
): string {
  if (stance === "all_in") {
    return "勝負";
  }
  return "通常";
}
