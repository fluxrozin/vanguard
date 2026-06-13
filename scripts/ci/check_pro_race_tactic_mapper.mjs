#!/usr/bin/env node
/** pro-race-tactic.ts v2/v3 mapper 契約チェック (M-21). TS 正本と同期すること。 */

function isLegacyV2AggressiveSnapshot(proRaceTactic, tacticProfileVersion) {
  return (
    proRaceTactic === "aggressive" &&
    (tacticProfileVersion === "v2" || tacticProfileVersion == null)
  );
}

function normalizeProRaceTacticForUi(value, tacticProfileVersion) {
  if (value == null || value === "standard") {
    return null;
  }
  if (isLegacyV2AggressiveSnapshot(value, tacticProfileVersion ?? null)) {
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

function resolveProRaceTacticDisplayLabel(rawValue, uiValue, tacticProfileVersion) {
  if (uiValue == null) {
    if (rawValue === "conservative" || rawValue === "diversify") {
      return rawValue === "conservative"
        ? "保守（下落抑制・低オッズワイド除外）"
        : "分散（中オッズ以上の候補選択型）";
    }
    if (rawValue === "aggressive") {
      if (isLegacyV2AggressiveSnapshot(rawValue, tacticProfileVersion ?? null)) {
        return "勝負（旧:積極）";
      }
      return "積極（参戦機会の最大化）";
    }
    if (rawValue === "gamble") {
      return "集中（旧: 勝負）";
    }
    return "標準（システム推奨の戦術）";
  }
  if (uiValue === "focus" && isLegacyV2AggressiveSnapshot(rawValue, tacticProfileVersion ?? null)) {
    return "勝負（旧:積極）";
  }
  if (uiValue === "focus" && rawValue === "gamble") {
    return "集中（旧: 勝負）";
  }
  const labels = {
    focus: "集中（回収期待幅の最大化）",
    defensive: "守備（4.0倍未満ワイド除外・期待値厳格化）",
  };
  return labels[uiValue] ?? uiValue;
}

const uiLineupLabels = ["標準", "集中", "守備"];

const normalizeCases = [
  { value: "aggressive", version: "v2", want: "focus" },
  { value: "aggressive", version: null, want: "focus" },
  { value: "aggressive", version: "v3", want: null },
  { value: "gamble", version: "v3", want: "focus" },
  { value: "focus", version: "v3", want: "focus" },
  { value: "defensive", version: "v3", want: "defensive" },
  { value: "standard", version: "v3", want: null },
  { value: "conservative", version: "v2", want: null },
  { value: "diversify", version: "v3", want: null },
  { value: "unknown_tactic", version: "v3", want: null },
];

for (const { value, version, want } of normalizeCases) {
  const got = normalizeProRaceTacticForUi(value, version);
  if (got !== want) {
    console.error(`normalize mismatch: ${value}@${version} => ${got}, want ${want}`);
    process.exit(1);
  }
}

const labelCases = [
  { raw: "aggressive", ui: "focus", version: "v2", want: "勝負（旧:積極）" },
  { raw: "gamble", ui: "focus", version: "v3", want: "集中（旧: 勝負）" },
  { raw: "conservative", ui: null, version: "v3", want: "保守（下落抑制・低オッズワイド除外）" },
  { raw: "aggressive", ui: null, version: "v3", want: "積極（参戦機会の最大化）" },
  { raw: null, ui: null, version: "v3", want: "標準（システム推奨の戦術）" },
];

for (const { raw, ui, version, want } of labelCases) {
  const got = resolveProRaceTacticDisplayLabel(raw, ui, version);
  if (got !== want) {
    console.error(`label mismatch: raw=${raw} ui=${ui}@${version} => ${got}, want ${want}`);
    process.exit(1);
  }
}

if (uiLineupLabels.length !== 3) {
  console.error(`UI lineup must be 3 choices, got ${uiLineupLabels.length}`);
  process.exit(1);
}

console.log("pro-race-tactic mapper contract OK");
