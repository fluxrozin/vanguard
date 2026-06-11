/** サーキットブレーカー UI ラベル (monitor_only). */

export const CIRCUIT_BREAKER_STATE_LABELS: Record<string, string> = {
  NORMAL: "通常運用",
  WATCH: "警戒監視中",
  DEFENSIVE: "守備運転中",
  DEEP: "深退避中",
  RECOVERY_PENDING: "復帰判定中",
};

export const CIRCUIT_BREAKER_COPY = {
  bannerTitle: "運用状態",
  monitorOnly: "monitor_only: ON",
  autoSwitchOff: "自動切替: OFF",
  effectivePresetNote: "実効プリセットは自動変更していません",
  watchGauges: "トリガー距離",
  recoveryChecklist: "復帰条件",
  shadowComparison: "シャドウ比較",
  manualOverride: "手動解除",
  ddRecoveryV3Todo:
    "rolling_100_dd はクラッシュが窓から抜けるまで復帰を遅らせる可能性がある。monitor_only 期間では post-fire segment の shadow_standard_equity_dd を復帰判定候補として比較する。",
  ineligiblePrefix: "判定不可",
} as const;

export const CIRCUIT_BREAKER_SEVERITY_CLASS: Record<string, string> = {
  info: "border-border bg-card text-foreground",
  watch: "border-amber-500/40 bg-amber-500/5",
  defensive: "border-orange-500/40 bg-orange-500/5",
  deep: "border-red-500/40 bg-red-500/5",
  recovery: "border-blue-500/40 bg-blue-500/5",
};
