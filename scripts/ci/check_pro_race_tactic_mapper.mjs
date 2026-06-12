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
  if (value === "gamble") {
    return "focus";
  }
  const uiKeys = ["conservative", "diversify", "aggressive", "focus", "defensive"];
  if (uiKeys.includes(value)) {
    return value;
  }
  return null;
}

function resolveProRaceTacticDisplayLabel(rawValue, uiValue, tacticProfileVersion) {
  if (uiValue == null) {
    return "標準（システム推奨の戦術）";
  }
  if (uiValue === "focus" && isLegacyV2AggressiveSnapshot(rawValue, tacticProfileVersion ?? null)) {
    return "勝負（旧:積極）";
  }
  if (uiValue === "focus" && rawValue === "gamble") {
    return "集中（旧: 勝負）";
  }
  const labels = {
    conservative: "保守（下落抑制・低オッズワイド除外）",
    diversify: "分散（中オッズ以上の候補選択型）",
    aggressive: "積極（参戦機会の最大化）",
    focus: "集中（回収期待幅の最大化）",
    defensive: "守備（4.0倍未満ワイド除外・期待値厳格化）",
  };
  return labels[uiValue] ?? uiValue;
}

const normalizeCases = [
  { value: "aggressive", version: "v2", want: "focus" },
  { value: "aggressive", version: null, want: "focus" },
  { value: "aggressive", version: "v3", want: "aggressive" },
  { value: "gamble", version: "v3", want: "focus" },
  { value: "standard", version: "v3", want: null },
  { value: "conservative", version: "v2", want: "conservative" },
  { value: "diversify", version: "v3", want: "diversify" },
  { value: "defensive", version: "v3", want: "defensive" },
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
  { raw: "aggressive", ui: "aggressive", version: "v3", want: "積極（参戦機会の最大化）" },
  { raw: null, ui: null, version: "v3", want: "標準（システム推奨の戦術）" },
];

for (const { raw, ui, version, want } of labelCases) {
  const got = resolveProRaceTacticDisplayLabel(raw, ui, version);
  if (got !== want) {
    console.error(`label mismatch: raw=${raw} ui=${ui}@${version} => ${got}, want ${want}`);
    process.exit(1);
  }
}

console.log("pro-race-tactic mapper contract OK");
