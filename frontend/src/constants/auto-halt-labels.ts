/** P7 auto-halt トリガ名 → 表示ラベル（正本: `src/vanguard/analysis/auto_halt.py`） */
export const AUTO_HALT_TRIGGER_LABELS: Record<string, string> = {
  consecutive_losses_20: "連敗 20 回（手動レビューまで停止）",
  rolling_50_roi_below_0_85: "直近 50 bets ROI < 0.85（停止）",
  rolling_100_drawdown_25pct: "直近 100 bets DD -25%（停止）",
  weekly_roi_below_0_7: "週次 ROI < 0.7（警告）",
};

export const AUTO_HALT_STATUS_LABELS: Record<string, string> = {
  active: "稼働中",
  warn: "警告",
  halt: "停止",
};

/** operations-guide §4.3.4 — 復帰は合議のみ */
export const AUTO_HALT_RECOVERY_NOTICE =
  "復帰は四半期合議（運用・モデル・思想の三者）のみ。個人判断での staking_mode 復帰は禁止する。";

export function resolveAutoHaltTriggerLabel(trigger: string): string {
  return AUTO_HALT_TRIGGER_LABELS[trigger] ?? trigger;
}
