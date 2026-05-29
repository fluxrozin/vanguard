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

/** v3 PRO 戦術ボタン用ツールチップ（一般ユーザー向けの平易な説明） */
export const PRO_RACE_TACTIC_HINTS: Record<
  ProRaceTacticUiKey | "standard",
  string
> = {
  standard:
    "いつもどおりの運用です。設定画面の 1 レース上限をそのまま使います。",
  conservative:
    "複勝・ワイドなど当たりやすい券種中心。1 レースの予算は控えめで、買い目は少なめです。",
  diversify:
    "複数の馬・券種に小さく分けて買います。ワイドや馬連などで、当たりの幅を広げます。",
  aggressive:
    "単勝・馬単など高配当券種中心。配当が見込める買い目を優先します。",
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
