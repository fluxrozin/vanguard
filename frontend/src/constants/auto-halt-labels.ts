/** P7 停止シグナル(監視) — トリガ名 → 表示ラベル（正本: `src/vanguard/analysis/auto_halt.py`） */
export const AUTO_HALT_TRIGGER_LABELS: Record<string, string> = {
  consecutive_losses_20: "20回連続で外れた（停止シグナル・参考）",
  rolling_50_roi_below_0_85:
    "直近50件の回収率(ROI)が85%未満（停止シグナル・参考）",
  rolling_100_drawdown_25pct:
    "直近100件で資金が25%以上減った（停止シグナル・参考）",
  weekly_roi_below_0_7: "今週の回収率(ROI)が70%未満（警告シグナル）",
};

export const AUTO_HALT_STATUS_LABELS: Record<string, string> = {
  active: "参考シグナルは出ていない",
  warn: "警告シグナルが出ている",
  halt: "停止シグナルが出ている",
};

/** operations-guide §4.2 — 監視専用。運用正本は operation_recommendation */
export const AUTO_HALT_RECOVERY_NOTICE =
  "この表示だけでは購入は止まらない。シグナルが続く場合は四半期合議の材料とし、実際の判断は「運用の指示」に従う。";

export function resolveAutoHaltTriggerLabel(trigger: string): string {
  const trimmed = trigger.trim();
  if (!trimmed) {
    return "理由未設定";
  }
  return AUTO_HALT_TRIGGER_LABELS[trimmed] ?? "シグナル理由を特定できない";
}
