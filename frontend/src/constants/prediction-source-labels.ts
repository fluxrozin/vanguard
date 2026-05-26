/** 予測 API `strategy_summary.strategy_name` のユーザー向け表示ラベル */

export const STRATEGY_NAME_LABELS: Record<string, string> = {
  portfolio_opt_realtime: "リアルタイム予測",
  portfolio_opt_pipeline: "保存データ予測",
  portfolio_opt_fallback: "簡易予測",
  portfolio_opt_limited: "試用予測",
};

export function getStrategyNameLabel(strategyName: string): string {
  return STRATEGY_NAME_LABELS[strategyName] ?? strategyName;
}

/** 週次監査正本と一致しうる経路 */
export function isCanonicalRealtimeStrategy(strategyName: string): boolean {
  return strategyName === "portfolio_opt_realtime";
}
