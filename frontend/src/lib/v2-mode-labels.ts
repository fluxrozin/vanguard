import type { V2Vessel } from "@/lib/v2-session";

/** サイトヘッダー用の UI モード */
export type VanguardUiMode = V2Vessel | "dev";

/** トップヘッダーバッジの表示名 */
export function vanguardHeaderModeLabel(mode: VanguardUiMode): string {
  switch (mode) {
    case "pro":
      return "運用モード";
    case "play":
      return "遊びモード";
    case "dev":
      return "開発モード";
  }
}

/** 画面表示用のモード名（内部 vessel キーとは分離） */
export function v2ModeLabel(vessel: V2Vessel): string {
  return vessel === "pro" ? "本格運用" : "遊びモード";
}

export function v2ModeShortLabel(vessel: V2Vessel): string {
  return vessel === "pro" ? "本格" : "遊び";
}
