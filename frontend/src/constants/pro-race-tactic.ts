/** PRO 1 レース戦術プリセット（API 正本） */

export const PRO_RACE_TACTIC_KEYS = [
  "conservative",
  "standard",
  "diversify",
  "aggressive",
  "gamble",
] as const;

export type ProRaceTacticKey = (typeof PRO_RACE_TACTIC_KEYS)[number];

export type TacticProfileVersion = "v2" | "v3";

/** v3 PRO UI で選択可能な戦術（`null` = 正本どおり・戦術なし） */
export const PRO_RACE_TACTIC_UI_KEYS = [
  "conservative",
  "diversify",
  "aggressive",
  "gamble",
] as const;

export type ProRaceTacticUiKey = (typeof PRO_RACE_TACTIC_UI_KEYS)[number];

export const PRO_RACE_TACTIC_LABELS: Record<ProRaceTacticKey, string> = {
  conservative: "保守",
  standard: "標準",
  diversify: "分散",
  aggressive: "積極",
  gamble: "勝負",
};

/** 戦術セグメント選択時・見出し用のラベル（短い `PRO_RACE_TACTIC_LABELS` とは別） */
export const PRO_RACE_TACTIC_SELECTED_LABELS: Record<
  ProRaceTacticUiKey | "standard",
  string
> = {
  standard: "標準（システム推奨の戦術）",
  conservative: "保守（下落抑制・低オッズワイド除外）",
  diversify: "分散（中オッズ以上の候補選択型）",
  aggressive: "積極（参戦機会の最大化）",
  gamble: "勝負（回収期待幅の最大化）",
};

export const LEGACY_V2_AGGRESSIVE_LABEL = "勝負（旧:積極）";

export const PRO_RACE_TACTIC_UI_CHOICES: ReadonlyArray<{
  value: ProRaceTacticUiKey | null;
  label: string;
}> = [
  { value: null, label: "標準" },
  { value: "conservative", label: "保守" },
  { value: "diversify", label: "分散" },
  { value: "aggressive", label: "積極" },
  { value: "gamble", label: "勝負" },
];

/** v3 PRO 戦術ボタン用ツールチップ（一般ユーザー向けの平易な説明） */
export const PRO_RACE_TACTIC_HINTS: Record<
  ProRaceTacticUiKey | "standard",
  string
> = {
  standard: "いつもどおりの標準的な運用",
  conservative:
    "購入頻度を抑え、期待値の低い低オッズワイド（3.0倍未満）を避ける慎重型",
  diversify:
    "2.5倍未満の低オッズワイドを避け、期待値の高い候補に絞って複数券種に分散購入",
  aggressive: "参戦機会を広げる。単勝・馬連・ワイドなどで買い目の幅を確保する",
  gamble: "期待値が見込める買い目を優先して単勝・馬単など高配当券種中心に購入",
};

export function getProRaceTacticUiChoices(): typeof PRO_RACE_TACTIC_UI_CHOICES {
  return PRO_RACE_TACTIC_UI_CHOICES;
}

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

export function isLegacyV2AggressiveSnapshot(
  proRaceTactic: ProRaceTacticKey | null | undefined,
  tacticProfileVersion: TacticProfileVersion | null | undefined,
): boolean {
  return (
    proRaceTactic === "aggressive" &&
    (tacticProfileVersion === "v2" || tacticProfileVersion == null)
  );
}

/** UI ボタン用に正規化する（legacy v2 `aggressive` は `gamble` 表示） */
export function normalizeProRaceTacticForUi(
  value: ProRaceTacticKey | null | undefined,
  options?: { tacticProfileVersion?: TacticProfileVersion | null },
): ProRaceTacticUiKey | null {
  if (value == null || value === "standard") {
    return null;
  }
  if (
    isLegacyV2AggressiveSnapshot(value, options?.tacticProfileVersion ?? null)
  ) {
    return "gamble";
  }
  if (isProRaceTacticUiKey(value)) {
    return value;
  }
  return null;
}

export function getProRaceTacticHeadingSegment(
  proRaceTactic: ProRaceTacticKey | null | undefined,
  tacticProfileVersion?: TacticProfileVersion | null,
): string {
  const uiKey = normalizeProRaceTacticForUi(proRaceTactic, {
    tacticProfileVersion,
  });
  if (uiKey == null) {
    return PRO_RACE_TACTIC_LABELS.standard;
  }
  return PRO_RACE_TACTIC_LABELS[uiKey];
}

export function resolveProRaceTacticDisplayLabel(
  rawValue: ProRaceTacticKey | null | undefined,
  uiValue: ProRaceTacticUiKey | null,
  options?: { tacticProfileVersion?: TacticProfileVersion | null },
): string {
  if (uiValue == null) {
    return PRO_RACE_TACTIC_SELECTED_LABELS.standard;
  }
  if (
    uiValue === "gamble" &&
    isLegacyV2AggressiveSnapshot(
      rawValue ?? null,
      options?.tacticProfileVersion ?? null,
    )
  ) {
    return LEGACY_V2_AGGRESSIVE_LABEL;
  }
  return PRO_RACE_TACTIC_SELECTED_LABELS[uiValue];
}
