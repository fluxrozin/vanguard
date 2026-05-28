/** 予測 API `strategy_summary.strategy_name` のユーザー向け表示ラベル */

export const STRATEGY_NAME_LABELS: Record<string, string> = {
  portfolio_opt_realtime: "リアルタイム予測",
  portfolio_opt_pipeline: "保存データ予測",
  portfolio_opt_fallback: "簡易予測",
  portfolio_opt_limited: "試用予測",
  portfolio_opt_nobet: "見送り(購入候補なし)",
};

const UNRESOLVED_STRATEGY_LABEL = "予測種別を特定できない";

export function getStrategyNameLabel(strategyName: string): string {
  const trimmed = strategyName.trim();
  if (!trimmed) {
    return UNRESOLVED_STRATEGY_LABEL;
  }
  return STRATEGY_NAME_LABELS[trimmed] ?? UNRESOLVED_STRATEGY_LABEL;
}

/** 週次監査正本と一致しうる経路 */
export function isCanonicalRealtimeStrategy(strategyName: string): boolean {
  return strategyName === "portfolio_opt_realtime";
}
