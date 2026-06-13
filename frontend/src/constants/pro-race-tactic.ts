/** PRO 1 レース戦術プリセット（API 正本） */

export const PRO_RACE_TACTIC_KEYS = [
  "conservative",
  "standard",
  "diversify",
  "aggressive",
  "gamble",
  "focus",
  "defensive",
] as const;

export type ProRaceTacticKey = (typeof PRO_RACE_TACTIC_KEYS)[number];

export type TacticProfileVersion = "v2" | "v3";

/** v3 PRO UI で選択可能な戦術（Phase T U4: 集中・守備のみ。`null` = 標準） */
export const PRO_RACE_TACTIC_UI_KEYS = ["focus", "defensive"] as const;

export type ProRaceTacticUiKey = (typeof PRO_RACE_TACTIC_UI_KEYS)[number];

export const PRO_RACE_TACTIC_LABELS: Record<ProRaceTacticKey, string> = {
  conservative: "保守",
  standard: "標準",
  diversify: "分散",
  aggressive: "積極",
  gamble: "勝負",
  focus: "集中",
  defensive: "守備",
};

/** U4 本線外・履歴表示用の長ラベル（UI 選択肢には出さない） */
export const PRO_RACE_TACTIC_LEGACY_SELECTED_LABELS: Record<
  "conservative" | "diversify" | "aggressive",
  string
> = {
  conservative: "保守（下落抑制・低オッズワイド除外）",
  diversify: "分散（中オッズ以上の候補選択型）",
  aggressive: "積極（参戦機会の最大化）",
};

/** 戦術セグメント選択時・見出し用のラベル（U4 採用ラインアップ） */
export const PRO_RACE_TACTIC_SELECTED_LABELS: Record<
  ProRaceTacticUiKey | "standard",
  string
> = {
  standard: "標準（システム推奨の戦術）",
  focus: "集中（回収期待幅の最大化）",
  defensive: "守備（4.0倍未満ワイド除外・期待値厳格化）",
};

export const LEGACY_V2_AGGRESSIVE_LABEL = "勝負（旧:積極）";
export const LEGACY_GAMBLE_LABEL = "集中（旧: 勝負）";

/** U4 採用ラインアップ: 標準 + 集中 + 守備 */
export const PRO_RACE_TACTIC_UI_CHOICES: ReadonlyArray<{
  value: ProRaceTacticUiKey | null;
  label: string;
}> = [
  { value: null, label: "標準" },
  { value: "focus", label: "集中" },
  { value: "defensive", label: "守備" },
];

export const PRO_RACE_TACTIC_HINTS: Record<
  ProRaceTacticUiKey | "standard",
  string
> = {
  standard: "ワイド券種を使わない標準運用（U4 採用）",
  focus: "期待値が見込める買い目を優先して単勝・馬単など高配当券種中心に購入",
  defensive:
    "4.0倍未満のワイドを避け、期待値しきい値を上げた守り型（def_s2_wide_exclude）",
};

/** Q4 封印戦術の UI 無効化理由（Operator 向け） */
export const PRO_RACE_TACTIC_SEALED_REASON =
  "この戦術は四半期レビューで封印中のため、いまは選択できない";

export function isProRaceTacticSealedForUi(
  uiKey: ProRaceTacticUiKey | null,
  sealedTactics: ReadonlyArray<string> | null | undefined,
): boolean {
  if (uiKey == null || !sealedTactics?.length) {
    return false;
  }
  return sealedTactics.includes(uiKey);
}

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

/** UI ボタン用に正規化する（legacy v2 `aggressive` / `gamble` → focus · U4 本線外 → 標準） */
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
    return "focus";
  }
  if (value === "gamble" || value === "focus") {
    return "focus";
  }
  if (value === "defensive") {
    return "defensive";
  }
  return null;
}

export function getProRaceTacticHeadingSegment(
  proRaceTactic: ProRaceTacticKey | null | undefined,
  tacticProfileVersion?: TacticProfileVersion | null,
): string {
  if (proRaceTactic == null || proRaceTactic === "standard") {
    return PRO_RACE_TACTIC_LABELS.standard;
  }
  const uiKey = normalizeProRaceTacticForUi(proRaceTactic, {
    tacticProfileVersion,
  });
  if (uiKey != null) {
    return PRO_RACE_TACTIC_LABELS[uiKey];
  }
  return PRO_RACE_TACTIC_LABELS[proRaceTactic];
}

export function resolveProRaceTacticDisplayLabel(
  rawValue: ProRaceTacticKey | null | undefined,
  uiValue: ProRaceTacticUiKey | null,
  options?: { tacticProfileVersion?: TacticProfileVersion | null },
): string {
  if (uiValue == null) {
    if (rawValue === "conservative" || rawValue === "diversify") {
      return PRO_RACE_TACTIC_LEGACY_SELECTED_LABELS[rawValue];
    }
    if (rawValue === "aggressive") {
      if (
        isLegacyV2AggressiveSnapshot(
          rawValue,
          options?.tacticProfileVersion ?? null,
        )
      ) {
        return LEGACY_V2_AGGRESSIVE_LABEL;
      }
      return PRO_RACE_TACTIC_LEGACY_SELECTED_LABELS.aggressive;
    }
    if (rawValue === "gamble") {
      return LEGACY_GAMBLE_LABEL;
    }
    return PRO_RACE_TACTIC_SELECTED_LABELS.standard;
  }
  if (
    uiValue === "focus" &&
    isLegacyV2AggressiveSnapshot(
      rawValue ?? null,
      options?.tacticProfileVersion ?? null,
    )
  ) {
    return LEGACY_V2_AGGRESSIVE_LABEL;
  }
  if (uiValue === "focus" && rawValue === "gamble") {
    return LEGACY_GAMBLE_LABEL;
  }
  return PRO_RACE_TACTIC_SELECTED_LABELS[uiValue];
}
