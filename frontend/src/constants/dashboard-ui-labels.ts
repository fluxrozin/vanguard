/** ダッシュボード画面のユーザー向け文言（§9.9 / §9.12） */

/** 週次 pipeline 実測（Forward Ops）の表示名 */
export const PRODUCTION_OPS_LABEL = "本番運用（実運用成績）";

export type DashboardSectionId =
  | "weekly"
  | "forward_ops"
  | "model"
  | "analysis"
  | "audit";

export const DASHBOARD_SECTIONS: {
  id: DashboardSectionId;
  label: string;
}[] = [
  { id: "weekly", label: "今週の運用" },
  { id: "forward_ops", label: "運用成績" },
  { id: "model", label: "予測精度" },
  { id: "analysis", label: "順位・比較" },
  { id: "audit", label: "集計の根拠" },
];

const DASHBOARD_SECTION_IDS = new Set<string>(
  DASHBOARD_SECTIONS.map((item) => item.id),
);

export function isDashboardSection(
  value: string | null | undefined,
): value is DashboardSectionId {
  return value != null && DASHBOARD_SECTION_IDS.has(value);
}

/** 条件別分析の軸ラベル */
export const CONDITION_DIMENSION_LABELS: Record<string, string> = {
  odds_band: "オッズ帯",
  zone: "人気帯",
  bet_type: "券種",
  venue: "競馬場",
  distance_band: "距離帯",
  venue_distance: "競馬場×距離",
};

/** 条件別分析テーブルの軸表示順 */
export const CONDITION_DIMENSION_ORDER = [
  "odds_band",
  "zone",
  "bet_type",
  "venue",
  "distance_band",
  "venue_distance",
] as const;

export function resolveConditionDimensionLabel(dimension: string): string {
  return CONDITION_DIMENSION_LABELS[dimension] ?? dimension;
}

/** API `data_kind` のユーザー向けラベル */
export const DATA_KIND_LABELS: Record<string, string> = {
  forward_ops: PRODUCTION_OPS_LABEL,
  oof_backtest: "過去データ検証",
};

export function resolveDataKindLabel(
  dataKind: string | null | undefined,
): string {
  if (!dataKind) {
    return "—";
  }
  return DATA_KIND_LABELS[dataKind] ?? dataKind;
}

export const DASHBOARD_COPY = {
  pageTitle: "ダッシュボード",
  proPageDescription: "週次サマリと運用フェーズ（数値は非表示・状態名のみ）",
  devPageDescription: "今週の運用状況・運用成績の横断集計・予測精度を一覧する",
  performancePageDescription: `今週の運用状況と、${PRODUCTION_OPS_LABEL}の横断集計`,
  forwardOps: PRODUCTION_OPS_LABEL,
  adoptionGateProgress: "採用目標の進捗",
  adoptionGateTarget: "採用目標（150件）",
  cumulativeBets: "累積購入件数",
  cg1DetailTitle: "Conditional Go #1（件数蓄積）達成度",
  cg1DetailHint: "累積 n_bets の達成状況（CG-1）",
  recentActionsTitle: "推奨アクション推移（直近5週）",
  recentActionsHint:
    "週次パイプラインの推奨アクション・bet_size_scale・ガードレール",
  weeklyBets: "今週の購入件数",
  correctedRoi: "回収率（補正後）",
  maxDrawdown: "最大ドローダウン",
  weekLabel: "対象週",
  autoHalt: "自動停止",
  autoHaltDescription: "停止条件の発火状況。復帰は四半期合議でのみ行う。",
  hitRateContext: "的中率の見方",
  hitRateContextProHint: "週次監視に基づく判定。的中率の数値は表示しない。",
  hitRateContextDevHint: "今週の的中率と、戦術別の想定レンジを表示する。",
  performanceSummaryTitle: "運用サマリ",
  performanceSummaryProHint: `${PRODUCTION_OPS_LABEL}に基づく判定のみ表示する。回収率・的中率の数値は表示しない。`,
  performanceLoadFailed: "運用成績の取得に失敗した。",
  weeklyPipelineHint:
    "週次集計が未実行の可能性がある。集計後に再読み込みする。",
  performanceBuildHint:
    "運用成績の集計が未生成である。集計完了後に再読み込みする。",
  internalMetricsTitle: "詳細数値（管理者向け）",
  internalMetricsDescription:
    "通常画面では非表示の詳細データ。閲覧専用である。",
  rawJsonTitle: "集計データ（詳細）",
  auditEmptyHint: "運用成績の集計がまだ生成されていない。",
  // 運用サマリ
  performanceSummaryUnavailable: "運用判定データがない。",
  // 予測精度（OOF）
  modelPerformanceTitle: "予測精度（過去データ検証）",
  modelPerformanceUnavailable: "予測精度データがない。",
  modelPerformanceUnavailableHint:
    "過去データ検証用の予測ファイルが未配置である。集計完了後に再読み込みする。",
  modelPerformanceDetailTitle: "予測精度（過去データ検証）",
  modelPerformanceDetailHint: "AUC・対数損失・ブライアスコア",
  logLoss: "対数損失",
  brierScore: "ブライアスコア",
  // 条件別・リスク
  conditionalPerformanceTitle: "本番運用における条件別成績",
  conditionalMinSample: "最小件数",
  sampleCount: "件数",
  profitFactor: "損益比率",
  riskMetricsTitle: "リスク簡易指標",
  riskMetricsHint: "連敗・高配当依存・損益比率",
  // 収支グラフ
  equityChartsTitle: "本番運用における収支グラフ",
  equityChartsHint: "累積収支・月次収支（Recharts）",
  presetStreakTitle: "戦術プリセット別連敗指標（MILP BT 暫定）",
  presetStreakHint:
    "UI-19 暫定テーブル。single_race MILP フル BT から算出。本 UI 実装は 2026-09 GO/NO-GO。",
  // 週次サマリ
  weeklySummaryTitle: "週次サマリ（最新週）",
  weeklySummaryHint: `${PRODUCTION_OPS_LABEL}の週次集計。バックテスト結果とは区別する。`,
  weekLabelField: "対象週",
  weeklyBetsField: "今週の購入件数",
  weeklySummaryFootnote:
    "的中率の戦術別基準は下記「思想整合」セクションを参照。全期間の検証は「運用成績」タブで確認する。",
  doctrineAlignmentTitle: "思想整合（週次監視）",
  doctrineAlignmentHint:
    "Zone 配分・signed KL 6 マス等。監視専用で自動配分は変更しない（Plan §5.13）。",
  progressUpdatedAt: "集計更新",
  // 券種別
  betTypeMetricsExpandedHint: "回収率・的中率・収支の詳細（週次集計）。",
  betTypeMetricsDefaultHint: "直近週の券種別回収率と的中率。",
  // 的中率
  hitRateContextTitle: "的中率の見方",
  // ローリング安定性
  rollingStabilityTitle: "直近8週の安定性",
  rollingStabilityEmptyHint: "週次回収率の8週推移",
  rollingStabilityDetailHint:
    "8週のシャープレシオ・平均回収率・週次最大ドローダウン",
  sharpe8w: "8週シャープレシオ",
  meanRoi8w: "8週平均回収率",
  weeklyRoi: "今週回収率",
  // 検証期間
  validationPeriodTitle: "検証期間・バックテスト条件",
  presetComparisonHint: `標準・保守・分散・積極は OOF 上の single_race MILP 再シミュレーション。標準行の各セル 2 行目（小さく表示）が${PRODUCTION_OPS_LABEL}。`,
  maxDd: "最大ドローダウン",
  // 監査
  auditDataSourceTitle: "集計の根拠・データ源",
  auditPortfolioFiles: "購入記録ファイル",
  auditPredictionsFiles: "予測ファイル",
  auditPortfolioPaths: "購入記録の保存場所",
  auditPredictionsPaths: "予測データの保存場所",
  auditPathsSuffix: "件のパス",
  // 順位・比較
  rankByUnavailable: "予測データが未整備",
  baselineUnavailable: "予測データが未整備",
  rankByHint: "各レースでモデルが N 位と評価した馬の勝率",
  // 解釈
  interpretationTitle: "解釈コメント",
  interpretationHint: "モデル・条件別・リスクの判定文",
} as const;
