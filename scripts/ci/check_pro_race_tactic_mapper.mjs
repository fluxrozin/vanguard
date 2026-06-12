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

const cases = [
  { value: "aggressive", version: "v2", want: "focus" },
  { value: "aggressive", version: "v3", want: "aggressive" },
  { value: "gamble", version: "v3", want: "focus" },
  { value: "standard", version: "v3", want: null },
];

for (const { value, version, want } of cases) {
  const got = normalizeProRaceTacticForUi(value, version);
  if (got !== want) {
    console.error(`mapper mismatch: ${value}@${version} => ${got}, want ${want}`);
    process.exit(1);
  }
}

console.log("pro-race-tactic mapper contract OK");
