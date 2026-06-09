/** ダッシュボード画面のユーザー向け文言（§9.9 / §9.12）— 平易な日本語＋略語は括弧書き */

/** 実際に馬券を買った結果の集計（Forward Ops） */
export const PRODUCTION_OPS_LABEL = "実際の購入成績";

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
  { id: "weekly", label: "今週の状況" },
  { id: "forward_ops", label: "購入成績（全体）" },
  { id: "model", label: "予測の精度" },
  { id: "analysis", label: "順位と比較" },
  { id: "audit", label: "データの出どころ" },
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
  odds_band: "オッズの高さの帯",
  zone: "人気の強さの帯",
  bet_type: "券種（馬券の種類）",
  venue: "競馬場",
  distance_band: "距離の帯",
  venue_distance: "競馬場と距離の組み合わせ",
};

export const CONDITION_DIMENSION_ORDER = [
  "odds_band",
  "zone",
  "bet_type",
  "venue",
  "distance_band",
  "venue_distance",
] as const;

export function resolveConditionDimensionLabel(dimension: string): string {
  return CONDITION_DIMENSION_LABELS[dimension] ?? "区分を特定できない";
}

export const DATA_KIND_LABELS: Record<string, string> = {
  forward_ops: PRODUCTION_OPS_LABEL,
  oof_backtest: "過去データでの検証",
};

export function resolveDataKindLabel(
  dataKind: string | null | undefined,
): string {
  if (!dataKind) {
    return "—";
  }
  return DATA_KIND_LABELS[dataKind] ?? "種別を特定できない";
}

/** 思想整合 — 予測と結果のズレを6区分で見る表 */
export const DOCTRINE_SIGNED_KL_CELL_LABELS: Record<string, string> = {
  "A+": "A＋（うまく読めた）",
  "A− skip": "A−（見送りが妥当だった）",
  "B+ buy": "B＋（購入してよかった）",
  "B− fade": "B−（様子見でよかった）",
  "C+ dream": "C＋（高配当を狙えた）",
  "C− spurious": "C−（当たりに見えたが誤り）",
};

export function resolveDoctrineSignedKlCellLabel(key: string): string {
  return DOCTRINE_SIGNED_KL_CELL_LABELS[key] ?? "区分を特定できない";
}

export const DASHBOARD_COPY = {
  pageTitle: "ダッシュボード",
  proPageDescription:
    "今週の運用のようすと、購入を続けてよいかの目安を示す。金額の詳しい数字は出さない。",
  devPageDescription:
    "今週の状況・購入成績・予測の精度を、確認用にまとめて表示する（閲覧のみ）。",
  performancePageDescription: `今週の状況と、${PRODUCTION_OPS_LABEL}をまとめて確認できる。`,
  forwardOps: PRODUCTION_OPS_LABEL,
  adoptionGateProgress: "目標件数への進み具合",
  adoptionGateTarget: "目標（150件の購入）",
  cumulativeBets: "これまでの購入件数",
  cg1DetailTitle: "目標件数の達成状況",
  cg1DetailHint:
    "採用に必要な購入件数が、どれだけたまったかを示す。今週分が目標に足されるかも併記する。",
  cg1CumulativeLine: "たまった購入件数",
  cg1WeeklyIncrementLine: "今週の追加分",
  cg1EligibleYes: "（目標のカウントに含める）",
  cg1EligibleNo: "（今週はカウントに含めない）",
  cg1ProgressRate: "達成率",
  recentActionsTitle: "直近5週の運用の指示",
  recentActionsHint:
    "毎週、購入を続けるか・金額を抑えるか・止めるかの目安と、安全装置(ガードレール)の作動有無。",
  recommendedBetSizeScale: "推奨の購入金額倍率",
  operationPhaseAriaLabel: "いまの運用の状態",
  weekColumn: "週",
  recommendedActionColumn: "運用の指示",
  guardrailColumn: "安全装置(ガードレール)",
  weeklyBets: "今週の購入件数",
  correctedRoi: "回収率(ROI)（補正後）",
  maxDrawdown: "最大下落幅(Max DD)",
  weekLabel: "対象の週",
  autoHalt: "停止シグナル(監視)",
  autoHaltDescription:
    "あらかじめ決めた条件を満たしているかどうかの参考表示である。実際に購入を続けるか・金額を抑えるか・止めるかは、同じ画面の「運用の指示」に従う。",
  discretionaryBudget: "裁量予算(隔離)",
  discretionaryBudgetDescription:
    "週次資金の1%以内で記録する、本格モードとは分けた裁量用の枠である。ここでの購入は通常の成績集計に混ぜない。",
  discretionaryBudgetCap: "今週の上限",
  discretionaryBudgetUsed: "記録済みの使用額",
  discretionaryBudgetRemaining: "残り",
  discretionaryBudgetBets: "記録件数",
  hitRateContext: "的中率の見方",
  hitRateContextTitle: "的中率の見方",
  hitRateContextProHint:
    "今週の的中率が、想定の範囲内かどうかの判定だけを示す（パーセントの数字は出さない）。",
  hitRateContextDevHint:
    "今週の的中率と、選んだ戦術ごとの「普通はこのくらい」の幅を数字で示す。",
  hitRateThisWeek: "今週の的中率",
  hitRateExpectedRange: "想定の幅",
  hitRateBacktestMean: "過去検証での平均",
  hitRatePsychologicalFloor: "心配ライン（下限）",
  hitRateVerdictPrefix: "判定",
  hitRateBaselinePrefix: "比較した戦術",
  hitRateFloorWarning:
    "心配ラインを2週続けて下回っている可能性がある。運用の見直し（合議）の対象になりうる。",
  performanceSummaryTitle: "購入成績の要約",
  performanceSummaryProHint: `${PRODUCTION_OPS_LABEL}について、回収率(ROI)・的中率の数字は出さず、判定ラベルのみ示す。`,
  performanceLoadFailed: "購入成績のデータを読み込めなかった。",
  weeklyPipelineHint:
    "週ごとの集計がまだの可能性がある。集計が終わってから、もう一度読み込む。",
  performanceBuildHint:
    "購入成績のまとめがまだ作られていない。集計が終わってから、もう一度読み込む。",
  internalMetricsTitle: "くわしい数字（確認用）",
  internalMetricsDescription:
    "通常の画面では出さない内部データ。ここでは読み取りだけできる。",
  rawJsonTitle: "集計データ（そのまま）",
  auditEmptyHint: "購入成績のまとめがまだない。",
  performanceSummaryUnavailable: "判定に使えるデータがまだない。",
  modelPerformanceTitle: "予測の精度（過去データでの検証）",
  modelPerformanceUnavailable: "予測の精度データがまだない。",
  modelPerformanceUnavailableHint:
    "過去検証用の予測ファイルが未配置である。集計完了後に再読み込みする。",
  modelPerformanceDetailTitle: "予測の精度（くわしく）",
  modelPerformanceDetailHint:
    "判別性能(AUC)・対数損失(Log Loss)・予測のズレ(Brier Score) など",
  modelWinDiscrimination: "1着を当てる力(AUC)",
  modelShowDiscrimination: "複勝圏を当てる力(AUC)",
  logLoss: "対数損失(Log Loss)",
  brierScore: "予測のズレ(Brier Score)",
  calibrationTitle: "予測の確率の当たり具合（勝利・5区分）",
  calibrationHint:
    "モデルが出した勝率の区分ごとに、実際にどれだけ勝ったかを示す。",
  calibrationBin: "確率の区分",
  calibrationMeanPred: "モデルの平均予測",
  calibrationActualWin: "実際の勝率",
  rowCount: "データ行数",
  conditionalPerformanceTitle: `${PRODUCTION_OPS_LABEL} — 条件ごとの成績`,
  conditionalMinSample: "表示に必要な最少件数",
  sampleCount: "件数",
  roi: "回収率(ROI)",
  hitRate: "的中率",
  profitFactor: "損益比率(Profit Factor)",
  riskMetricsTitle: "リスクのざっくり指標",
  riskMetricsHint:
    "連続で外した回数・大きな配当に依存しすぎていないか・損益比率(Profit Factor) など。",
  equityChartsTitle: `${PRODUCTION_OPS_LABEL} — お金の増減グラフ`,
  equityChartsHint: "これまでの累積収支と、月ごとの収支の推移。",
  presetStreakTitle: "戦術の型ごとの連敗（暫定）",
  presetStreakHint:
    "いまは暫定の表である。過去データで買い直した結果から数えている。",
  presetStreakMaxLoss: "いちばん長い連敗（購入した回）",
  presetStreakMaxLossRace: "いちばん長い連敗（レース単位）",
  weeklySummaryTitle: "今週のまとめ（いちばん新しい週）",
  weeklySummaryHint: `${PRODUCTION_OPS_LABEL}の週次まとめ。過去データだけの検証結果とは別物として見る。`,
  weekLabelField: "対象の週",
  weeklyBetsField: "今週の購入件数",
  weeklySummaryFootnote:
    "的中率の基準は下の「運用方針との整合」へ。長い期間の成績は「購入成績（全体）」タブで見る。",
  weeklySummaryCardDesc: "目標件数に向けた、今週までの進み具合の概要。",
  recentWeekActionTitle: "いちばん新しい週の運用の指示",
  doctrineAlignmentTitle: "運用方針との整合（週次の確認）",
  doctrineAlignmentHint:
    "人気帯への偏りや、予測と結果のズレ（6区分）などを見る。ここでは自動で購入金額は変えない。",
  doctrineSchoolClassification: "いまの戦略タイプ",
  doctrinePenaltyAlpha: "方針に沿わないときのペナルティ係数",
  doctrineZoneShare: "人気帯ごとの購入の割合",
  doctrineWithinAnchor: "想定の範囲内か",
  doctrineSignedKlTitle: "予測と結果のズレ（6区分）",
  doctrineSignedKlHint: "区分ごとの件数。数字の自動変更には使わない。",
  doctrineHitRateVerdict: "的中率の判定",
  doctrineTacticSwitchTitle: "戦術の切り替え（週のあいだ）",
  doctrineSwitchCount: "切り替えた回数",
  doctrineSwitchReview: "切り替えの確認",
  doctrineSwitchReviewRequired: "要確認",
  doctrineDisciplineTitle: "規律・メンタル面の確認",
  doctrineLossWeekTitle: "負けた週の理由づけ（4区分）",
  doctrineLossWeekHint: "システム・方針・規律・外部要因の4つに分けて数える。",
  progressUpdatedAt: "集計の更新日時",
  betTypeMetricsTitle: "券種ごとの成績（いちばん新しい週）",
  betTypeMetricsExpandedHint:
    "回収率(ROI)・的中率・払い戻しと投資の差額など（週次）。",
  betTypeMetricsDefaultHint:
    "いちばん新しい週の、券種ごとの回収率(ROI)と的中率。",
  stake: "投資額（購入した金額）",
  payout: "払戻額",
  profit: "収支（払戻 − 投資）",
  rollingStabilityTitle: "直近8週の安定性",
  rollingStabilityEmptyHint: "週ごとの回収率(ROI)を8週分並べたもの。",
  rollingStabilityDetailHint:
    "8週の安定性指標(Sharpe)・平均回収率(ROI)・週ごとの最大下落幅(Max DD)。",
  sharpe8w: "8週の安定性(Sharpe)",
  meanRoi8w: "8週の平均回収率(ROI)",
  weeklyRoi: "今週の回収率(ROI)",
  validationPeriodTitle: "検証に使った期間と条件",
  presetComparisonHint: `「標準・保守・分散・積極」は過去データで買い直した比較。表の2行目（小さい字）は${PRODUCTION_OPS_LABEL}。`,
  maxDd: "最大下落幅(Max DD)",
  auditDataSourceTitle: "この画面の数字の出どころ",
  auditPortfolioFiles: "購入を記録したファイル",
  auditPredictionsFiles: "予測を保存したファイル",
  auditPortfolioPaths: "購入記録の保存場所",
  auditPredictionsPaths: "予測データの保存場所",
  auditPathsSuffix: "件の場所",
  rankByUnavailable: "予測データがまだそろっていない",
  baselineUnavailable: "比較用データがまだそろっていない",
  rankByTitle: "予測した順位ごとの成績",
  rankByHint:
    "各レースで「モデルが何位と評価した馬」が、実際にどれだけ勝ったか。",
  baselineTitle: "人気順・オッズ順との比較",
  baselineHint:
    "単に人気の高い馬を買うだけと比べて、モデル予測に優位があるか。",
  interpretationTitle: "読み取りのメモ",
  interpretationHint: "モデル・条件別・リスクについて、短文で補足したもの。",
  presetPerformanceTitle: "戦術の型ごとの成績",
  validationPeriodCardTitle: "検証に使った期間と条件",
  purchaseCount: "購入件数",
  monthlyWinRate: "月ごとにプラスだった割合",
  forwardOpsLiveLine: "実際の購入",
  forwardOpsRaceLine: "レース",
  forwardOpsBetTypeDesc:
    "目標達成の期間に買った馬券を、券種ごとに集計した回収率(ROI)。",
  recentNoBetRate: "直近の見送り率",
  recentNoBetRateHint: "購入しなかった割合。高いほど様子見が多い。",
  rollbackStatusPrefix: "慎重運用の状態",
  dataNone: "データなし",
  reload: "再読込",
  performanceVerdictRoi: "回収率(ROI)",
  performanceVerdictModel: "予測の優れ具合",
  performanceVerdictDrawdown: "資金の落ち込み",
  recommendedPreset: "いま推奨している戦術の型",
  strongCondition: "特に良かった条件",
  proDashboardWeeklyCardTitle: "週次サマリ（最新週）",
  proDashboardWeeklyGoalTitle: "週次の進捗",
  progressUpdatedShort: "更新",
  validationPeriodRange: "集計した期間",
  validationWeekCount: "対象の週数",
  validationRaceCount: "対象レース数",
  dataSource: "データの出どころ",
  conditions: "集計の条件",
  presetAvailable: "利用可",
  presetUnavailable: "未整備",
  windowColumn: "期間の窓",
  totalRow: "合算",
  presetNameColumn: "戦術の型",
  rankColumn: "予測した順位",
  targetRaces: "対象レース数",
  winRateColumn: "勝った割合",
  baselineColumn: "比較のしかた",
  firstPlaceWinRate: "1位の勝率",
  top3ContainsWinner: "上位3頭の中に勝ち馬",
  baselineCompareEmpty: "比較データがまだない。",
  auditGenerated: "作成日時",
  auditProgressPath: "進捗ファイル",
  longestSlumpDays: "いちばん長い不調（日数）",
  baselineCompareDetail:
    "モデルが1位と評価した馬と、いちばん人気の馬を比べた勝率など。",
  rollingStabilityPending:
    "データがまだない（次の週次集計のあとに表示される）。",
  rollingStabilityNo8Weeks: "直近8週分のデータがまだない。",
} as const;
