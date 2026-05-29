/** PRO 1 レース戦術プリセット（API 正本） */

export const PRO_RACE_TACTIC_KEYS = [
  "conservative",
  "standard",
  "diversify",
  "aggressive",
  "gamble",
] as const;

export type ProRaceTacticKey = (typeof PRO_RACE_TACTIC_KEYS)[number];

/** v2 UI で選択可能な戦術（`null` = 正本どおり・戦術なし） */
export const PRO_RACE_TACTIC_UI_KEYS = [
  "conservative",
  "diversify",
  "aggressive",
] as const;

export type ProRaceTacticUiKey = (typeof PRO_RACE_TACTIC_UI_KEYS)[number];

export const PRO_RACE_TACTIC_LABELS: Record<ProRaceTacticKey, string> = {
  conservative: "保守",
  standard: "標準",
  diversify: "分散",
  aggressive: "積極",
  gamble: "勝負",
};

export const PRO_RACE_TACTIC_UI_CHOICES: ReadonlyArray<{
  value: ProRaceTacticUiKey | null;
  label: string;
}> = [
  { value: null, label: "標準" },
  { value: "conservative", label: "保守" },
  { value: "diversify", label: "分散" },
  { value: "aggressive", label: "積極" },
];

/** v3 PRO 戦術ボタン用の短い説明（v2 TacticProfile 同期） */
export const PRO_RACE_TACTIC_HINTS: Record<
  ProRaceTacticUiKey | "standard",
  string
> = {
  standard: "週次 MILP 正本。1 レース予算はポートフォリオ設定どおり。",
  conservative: "複勝・ワイド中心。予算 60%・1 点大きめ・点数少なめ。",
  diversify:
    "多点数・小額・券種 cap。ワイド/馬連/三連複で面的に広げる（カバー通過なし）。",
  aggressive: "単勝・馬単中心。EV 最大化・MILP 選抜。",
};

export function isProRaceTacticKey(value: string): value is ProRaceTacticKey {
  return (PRO_RACE_TACTIC_KEYS as readonly string[]).includes(value);
}

export function isProRaceTacticUiKey(
  value: string | null | undefined,
): value is ProRaceTacticUiKey {
  return (
    value != null &&
    (PRO_RACE_TACTIC_UI_KEYS as readonly string[]).includes(value)
  );
}

/** UI ボタン用に正規化する（legacy `standard` / `gamble` は未選択扱い） */
export function normalizeProRaceTacticForUi(
  value: ProRaceTacticKey | null | undefined,
): ProRaceTacticUiKey | null {
  if (!isProRaceTacticUiKey(value)) {
    return null;
  }
  return value;
}
