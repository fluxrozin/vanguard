import type { V2Vessel } from "@/lib/v2-session";

/** 画面表示用のモード名（内部 vessel キーとは分離） */
export function v2ModeLabel(vessel: V2Vessel): string {
  return vessel === "pro" ? "本格運用" : "遊びモード";
}

export function v2ModeShortLabel(vessel: V2Vessel): string {
  return vessel === "pro" ? "本格" : "遊び";
}
