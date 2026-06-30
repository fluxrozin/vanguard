/** PRO 1 レース戦術プリセット（API 正本） */

import type { TrialPresetSegmentKey } from "@/constants/preset-trial-ui";

export const PRO_RACE_TACTIC_KEYS = [
  "conservative",
  "standard",
  "diversify",
  "aggressive",
  "gamble",
  "focus",
  "defensive",
  "steady",
  "l4_participation",
] as const;

export type ProRaceTacticKey = (typeof PRO_RACE_TACTIC_KEYS)[number];

export type TacticProfileVersion = "v2" | "v3";

/** v3 PRO UI で選択可能な戦術（Phase T U4: 利益最大・別券種のみ。`null` = 標準） */
export const PRO_RACE_TACTIC_UI_KEYS = ["focus", "defensive"] as const;

export type ProRaceTacticUiKey = (typeof PRO_RACE_TACTIC_UI_KEYS)[number];

export type ProRaceTacticUiSelection =
  | ProRaceTacticUiKey
  | TrialPresetSegmentKey
  | null;

export const PRO_RACE_TACTIC_LABELS: Record<ProRaceTacticKey, string> = {
  conservative: "保守",
  standard: "標準",
  diversify: "分散",
  aggressive: "積極",
  gamble: "勝負",
  focus: "利益最大",
  defensive: "別券種",
  steady: "堅実",
  l4_participation: "機会最大",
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
  standard: "標準（堅実 · 参戦 6〜8% 帯 · psych v1）",
  focus: "利益最大（期待利益の最大化）",
  defensive: "別券種（他枠と違う券種 · 買い目の被りを抑える）",
};

export const LEGACY_V2_AGGRESSIVE_LABEL = "勝負（旧:積極）";
export const LEGACY_GAMBLE_LABEL = "利益最大（旧: 勝負）";

/** Pattern B 本番3枠（PATB-5 以降）: 標準 / 機会最大 / 別券種 — API キー `l4_participation` は維持 */
export const PATTERN_B_PRO_RACE_TACTIC_UI_CHOICES: ReadonlyArray<{
  value: ProRaceTacticUiKey | "l4_participation" | null;
  label: string;
}> = [
  { value: null, label: "標準" },
  { value: "l4_participation", label: "機会最大" },
  { value: "defensive", label: "別券種" },
] as const;

export const PRO_RACE_TACTIC_UI_CHOICES: ReadonlyArray<{
  value: ProRaceTacticUiKey | null;
  label: string;
}> = [
  { value: null, label: "標準" },
  { value: "focus", label: "利益最大" },
  { value: "defensive", label: "別券種" },
];

export const PRO_RACE_TACTIC_HINTS: Record<
  ProRaceTacticUiKey | "standard",
  string
> = {
  standard:
    "試験堅実を本番標準に採用。購入率 6〜8% 帯 · PG-8 参戦レバー + psych v1（greedy）",
  focus:
    "期待利益が高い買い目を優先。参戦レースが多め（gamble · MILP 利益最大化）",
  defensive: "標準・利益最大と違う券種の組み合わせで買う。買い目の被りを抑える",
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
): ProRaceTacticUiSelection {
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
  if (value === "steady" || value === "l4_participation") {
    return value;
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
  uiValue: ProRaceTacticUiSelection,
  options?: { tacticProfileVersion?: TacticProfileVersion | null },
): string {
  if (rawValue === "steady" || uiValue === "steady") {
    return "堅実（試験 · 標準と同一正本 · BT 凍結再現用）";
  }
  if (rawValue === "l4_participation" || uiValue === "l4_participation") {
    return "機会最大（10〜14% 帯 · 標準と買い目を分ける · shadow）";
  }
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
