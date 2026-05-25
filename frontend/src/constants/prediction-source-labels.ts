/** 予測 API `strategy_summary.strategy_name` の表示ラベル（operations-guide.md §5.0 正本） */

export const STRATEGY_NAME_LABELS: Record<string, string> = {
  portfolio_opt_realtime: "リアルタイム ML",
  portfolio_opt_pipeline: "パイプライン CSV",
  portfolio_opt_fallback: "オッズ近似",
  portfolio_opt_limited: "限定開放",
};

export function getStrategyNameLabel(strategyName: string): string {
  return STRATEGY_NAME_LABELS[strategyName] ?? strategyName;
}

/** 週次監査正本と一致しうる経路 */
export function isCanonicalRealtimeStrategy(strategyName: string): boolean {
  return strategyName === "portfolio_opt_realtime";
}
