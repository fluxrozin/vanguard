#!/usr/bin/env node
/** pro-race-tactic 封印 UI 契約チェック (PR-P2-7). TS 正本と同期すること。 */

function isProRaceTacticSealedForUi(uiKey, sealedTactics) {
  if (uiKey == null || !sealedTactics?.length) {
    return false;
  }
  return sealedTactics.includes(uiKey);
}

const cases = [
  { uiKey: "diversify", sealed: ["diversify"], want: true },
  { uiKey: "focus", sealed: ["focus"], want: true },
  { uiKey: "conservative", sealed: ["diversify"], want: false },
  { uiKey: null, sealed: ["diversify"], want: false },
  { uiKey: "aggressive", sealed: [], want: false },
];

for (const { uiKey, sealed, want } of cases) {
  const got = isProRaceTacticSealedForUi(uiKey, sealed);
  if (got !== want) {
    console.error(`sealed-ui mismatch: ${uiKey} / ${JSON.stringify(sealed)} => ${got}, want ${want}`);
    process.exit(1);
  }
}

console.log("pro-race-tactic sealed UI contract OK");
