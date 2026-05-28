/** P7 自動停止トリガ名 → 表示ラベル（正本: `src/vanguard/analysis/auto_halt.py`） */
export const AUTO_HALT_TRIGGER_LABELS: Record<string, string> = {
  consecutive_losses_20: "20回連続で外れた（手動で確認するまで購入を止める）",
  rolling_50_roi_below_0_85: "直近50件の回収率(ROI)が85%未満（購入を止める）",
  rolling_100_drawdown_25pct: "直近100件で資金が25%以上減った（購入を止める）",
  weekly_roi_below_0_7: "今週の回収率(ROI)が70%未満（警告）",
};

export const AUTO_HALT_STATUS_LABELS: Record<string, string> = {
  active: "通常どおり動いている",
  warn: "警告が出ている",
  halt: "停止している",
};

/** operations-guide §4.3.4 — 復帰は合議のみ */
export const AUTO_HALT_RECOVERY_NOTICE =
  "自動停止を解除して購入を再開するのは、四半期ごとの合議（運用・モデル・方針の担当）だけ。個人の判断で賭け金設定を戻すことはできない。";

export function resolveAutoHaltTriggerLabel(trigger: string): string {
  const trimmed = trigger.trim();
  if (!trimmed) {
    return "理由未設定";
  }
  return AUTO_HALT_TRIGGER_LABELS[trimmed] ?? "停止理由を特定できない";
}
