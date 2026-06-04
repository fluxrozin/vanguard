/** サイトヘッダー用の UI モード */
export type VanguardUiMode = "pro" | "dev";

/** トップヘッダーバッジの表示名 */
export function vanguardHeaderModeLabel(mode: VanguardUiMode): string {
  switch (mode) {
    case "pro":
      return "運用モード";
    case "dev":
      return "開発モード";
  }
}

/** 画面表示用のモード名 */
export function v2ModeLabel(): string {
  return "本格運用";
}

export function v2ModeShortLabel(): string {
  return "本格";
}
