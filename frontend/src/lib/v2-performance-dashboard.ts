/** 性能ダッシュボード（Perf-2）用の型とパーサ */

export type PerformancePresetRow = {
  key: string;
  label: string;
  available: boolean;
  reason?: string;
  roi?: number;
  hitRate?: number;
  maxDrawdown?: number;
  monthlyPositiveRate?: number;
  nBets?: number;
  nRaces?: number;
  totalBet?: number;
  totalReturn?: number;
  totalProfit?: number;
  /** 標準プリセット行の 2 行目: 実運用（Forward Ops） */
  forwardOps?: PerformancePresetRow;
};

export type PerformanceRankByRow = {
  rank: number;
  nRaces: number;
  winRate: number;
};

export type PerformanceBaselineRow = {
  key: string;
  label: string;
  winRate: number;
  top3ContainsWinnerRate: number;
  nRaces: number;
};

export type PerformanceProSummarySnapshot = {
  available: boolean;
  reason: string | null;
  roiVerdict: string | null;
  modelVerdict: string | null;
  drawdownVerdict: string | null;
  overallVerdict: string | null;
  recommendedPresetLabel: string | null;
  recommendationComment: string | null;
  strongConditionLabel: string | null;
};

export type PerformanceModelWindowRow = {
  window: string;
  nRows: number | null;
  winAuc: number | null;
  showAuc: number | null;
  logLoss: number | null;
  brierScore: number | null;
};

export type PerformanceModelAggregate = {
  nRows: number | null;
  winAuc: number | null;
  showAuc: number | null;
  logLoss: number | null;
  brierScore: number | null;
};

export type PerformanceCalibrationBinRow = {
  window: string;
  bin: number;
  meanPred: number | null;
  actualRate: number | null;
};

export type PerformanceModelPerformance = {
  available: boolean;
  reason: string | null;
  dataKind: string | null;
  interpretation: string | null;
  windows: PerformanceModelWindowRow[];
  aggregate: PerformanceModelAggregate | null;
  calibrationBins: PerformanceCalibrationBinRow[];
};

export type PerformanceConditionalSliceRow = {
  dimension: string;
  bucket: string;
  nBets: number;
  roi: number;
  hitRate: number;
  sufficientSample: boolean;
};

export type PerformanceConditionalAnalysis = {
  available: boolean;
  reason: string | null;
  minNBets: number | null;
  interpretation: string | null;
  rows: PerformanceConditionalSliceRow[];
};

export type PerformanceRiskSummary = {
  available: boolean;
  reason: string | null;
  maxLosingStreakDays: number | null;
  highPayoutShareTopDecile: number | null;
  profitFactor: number | null;
  interpretation: string | null;
};

export type PerformanceChartPoint = {
  date: string;
  cumulativeProfit: number;
};

export type PerformanceMonthlyProfitRow = {
  month: string;
  profit: number;
};

export type PerformanceForwardOpsCharts = {
  available: boolean;
  reason: string | null;
  cumulativeEquity: PerformanceChartPoint[];
  monthlyProfit: PerformanceMonthlyProfitRow[];
};

export type PerformanceInterpretation = {
  model: string | null;
  conditional: string | null;
  risk: string | null;
};

export type PerformancePresetStreakRow = {
  key: string;
  label: string;
  maxLosingStreakBets: number | null;
  maxLosingStreakRaces: number | null;
  longestSlumpDays: number | null;
  nBets: number | null;
  nRaces: number | null;
};

export type PerformancePresetStreakReference = {
  available: boolean;
  reason: string | null;
  note: string | null;
  rows: PerformancePresetStreakRow[];
};

export type PerformanceDashboardSnapshot = {
  generatedAt: string | null;
  dataKind: string | null;
  validationPeriod: {
    start: string | null;
    end: string | null;
    nWeeks: number | null;
    nRaces: number | null;
    nBets: number | null;
  };
  backtestConditions: {
    available: boolean;
    source: string | null;
    description: string | null;
    note: string | null;
  };
  presets: PerformancePresetRow[];
  rankByRows: PerformanceRankByRow[];
  rankByAvailable: boolean;
  rankByReason: string | null;
  baselineRows: PerformanceBaselineRow[];
  baselineAvailable: boolean;
  baselineReason: string | null;
  modelPerformance: PerformanceModelPerformance | null;
  conditionalAnalysis: PerformanceConditionalAnalysis | null;
  riskAnalysis: PerformanceRiskSummary | null;
  forwardOpsCharts: PerformanceForwardOpsCharts | null;
  interpretation: PerformanceInterpretation | null;
  proSummary: PerformanceProSummarySnapshot | null;
  presetStreakReference: PerformancePresetStreakReference | null;
  audit: {
    sourceProgressPath: string | null;
    portfolioBetsPaths: string[];
    predictionsPaths: string[];
    nPortfolioFilesLoaded: number | null;
    nPredictionsFilesLoaded: number | null;
  };
};

function toNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function toStringOrNull(value: unknown): string | null {
  return typeof value === "string" && value.trim() !== "" ? value : null;
}

function parsePresetRow(raw: unknown): PerformancePresetRow | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  const key = toStringOrNull(row.key);
  const label = toStringOrNull(row.label);
  if (!key || !label) {
    return null;
  }
  const forwardOpsRaw = row.forward_ops;
  const forwardOps =
    forwardOpsRaw && typeof forwardOpsRaw === "object"
      ? parsePresetRow(forwardOpsRaw)
      : null;

  return {
    key,
    label,
    available: row.available === true,
    reason: toStringOrNull(row.reason) ?? undefined,
    roi: toNumber(row.roi) ?? undefined,
    hitRate: toNumber(row.hit_rate) ?? undefined,
    maxDrawdown: toNumber(row.max_drawdown) ?? undefined,
    monthlyPositiveRate: toNumber(row.monthly_positive_rate) ?? undefined,
    nBets: toNumber(row.n_bets) ?? undefined,
    nRaces: toNumber(row.n_races) ?? undefined,
    totalBet: toNumber(row.total_bet) ?? undefined,
    totalReturn: toNumber(row.total_return) ?? undefined,
    totalProfit: toNumber(row.total_profit) ?? undefined,
    forwardOps: forwardOps ?? undefined,
  };
}

function parseRankByRow(raw: unknown): PerformanceRankByRow | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  const rank = toNumber(row.rank);
  const nRaces = toNumber(row.n_races);
  const winRate = toNumber(row.win_rate);
  if (rank == null || nRaces == null || winRate == null) {
    return null;
  }
  return { rank, nRaces, winRate };
}

function parseBaselineRow(raw: unknown): PerformanceBaselineRow | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  const key = toStringOrNull(row.key);
  const label = toStringOrNull(row.label);
  const winRate = toNumber(row.win_rate);
  const top3 = toNumber(row.top3_contains_winner_rate);
  const nRaces = toNumber(row.n_races);
  if (!key || !label || winRate == null || top3 == null || nRaces == null) {
    return null;
  }
  return {
    key,
    label,
    winRate,
    top3ContainsWinnerRate: top3,
    nRaces,
  };
}

function parseProSummary(raw: unknown): PerformanceProSummarySnapshot | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  return {
    available: row.available === true,
    reason: toStringOrNull(row.reason),
    roiVerdict: toStringOrNull(row.roi_verdict),
    modelVerdict: toStringOrNull(row.model_verdict),
    drawdownVerdict: toStringOrNull(row.drawdown_verdict),
    overallVerdict: toStringOrNull(row.overall_verdict),
    recommendedPresetLabel: toStringOrNull(row.recommended_preset_label),
    recommendationComment: toStringOrNull(row.recommendation_comment),
    strongConditionLabel: toStringOrNull(row.strong_condition_label),
  };
}

function parseModelWindowRow(raw: unknown): PerformanceModelWindowRow | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  const window = toStringOrNull(row.window);
  if (!window) {
    return null;
  }
  return {
    window,
    nRows: toNumber(row.n_rows),
    winAuc: toNumber(row.win_auc),
    showAuc: toNumber(row.show_auc),
    logLoss: toNumber(row.log_loss),
    brierScore: toNumber(row.brier_score),
  };
}

function parseModelPerformance(
  raw: unknown,
): PerformanceModelPerformance | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  const windowsRaw = Array.isArray(row.windows) ? row.windows : [];
  const calibrationRaw = Array.isArray(row.calibration_bins)
    ? row.calibration_bins
    : [];
  const aggregateRaw =
    row.aggregate && typeof row.aggregate === "object"
      ? (row.aggregate as Record<string, unknown>)
      : null;

  return {
    available: row.available === true,
    reason: toStringOrNull(row.reason),
    dataKind: toStringOrNull(row.data_kind),
    interpretation: toStringOrNull(row.interpretation),
    windows: windowsRaw
      .map(parseModelWindowRow)
      .filter((item): item is PerformanceModelWindowRow => item != null),
    aggregate: aggregateRaw
      ? {
          nRows: toNumber(aggregateRaw.n_rows),
          winAuc: toNumber(aggregateRaw.win_auc),
          showAuc: toNumber(aggregateRaw.show_auc),
          logLoss: toNumber(aggregateRaw.log_loss),
          brierScore: toNumber(aggregateRaw.brier_score),
        }
      : null,
    calibrationBins: calibrationRaw
      .map((item): PerformanceCalibrationBinRow | null => {
        if (!item || typeof item !== "object") {
          return null;
        }
        const binRow = item as Record<string, unknown>;
        const window = toStringOrNull(binRow.window);
        const bin = toNumber(binRow.bin);
        if (!window || bin == null) {
          return null;
        }
        return {
          window,
          bin,
          meanPred: toNumber(binRow.mean_pred),
          actualRate: toNumber(binRow.actual_rate),
        };
      })
      .filter((item): item is PerformanceCalibrationBinRow => item != null),
  };
}

function parseConditionalSliceRow(
  raw: unknown,
): PerformanceConditionalSliceRow | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  const dimension = toStringOrNull(row.dimension);
  const bucket = toStringOrNull(row.bucket);
  const nBets = toNumber(row.n_bets);
  const roi = toNumber(row.roi);
  const hitRate = toNumber(row.hit_rate);
  if (
    !dimension ||
    !bucket ||
    nBets == null ||
    roi == null ||
    hitRate == null
  ) {
    return null;
  }
  return {
    dimension,
    bucket,
    nBets,
    roi,
    hitRate,
    sufficientSample: row.sufficient_sample === true,
  };
}

function parseConditionalAnalysis(
  raw: unknown,
): PerformanceConditionalAnalysis | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  const rowsRaw = Array.isArray(row.rows) ? row.rows : [];
  return {
    available: row.available === true,
    reason: toStringOrNull(row.reason),
    minNBets: toNumber(row.min_n_bets),
    interpretation: toStringOrNull(row.interpretation),
    rows: rowsRaw
      .map(parseConditionalSliceRow)
      .filter((item): item is PerformanceConditionalSliceRow => item != null),
  };
}

function parseRiskAnalysis(raw: unknown): PerformanceRiskSummary | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  return {
    available: row.available === true,
    reason: toStringOrNull(row.reason),
    maxLosingStreakDays: toNumber(row.max_losing_streak_days),
    highPayoutShareTopDecile: toNumber(row.high_payout_share_top_decile),
    profitFactor: toNumber(row.profit_factor),
    interpretation: toStringOrNull(row.interpretation),
  };
}

function parseForwardOpsCharts(
  raw: unknown,
): PerformanceForwardOpsCharts | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  const cumulativeRaw = Array.isArray(row.cumulative_equity)
    ? row.cumulative_equity
    : [];
  const monthlyRaw = Array.isArray(row.monthly_profit)
    ? row.monthly_profit
    : [];

  return {
    available: row.available === true,
    reason: toStringOrNull(row.reason),
    cumulativeEquity: cumulativeRaw
      .map((item): PerformanceChartPoint | null => {
        if (!item || typeof item !== "object") {
          return null;
        }
        const point = item as Record<string, unknown>;
        const date = toStringOrNull(point.date);
        const cumulativeProfit = toNumber(point.cumulative_profit);
        if (!date || cumulativeProfit == null) {
          return null;
        }
        return { date, cumulativeProfit };
      })
      .filter((item): item is PerformanceChartPoint => item != null),
    monthlyProfit: monthlyRaw
      .map((item): PerformanceMonthlyProfitRow | null => {
        if (!item || typeof item !== "object") {
          return null;
        }
        const monthRow = item as Record<string, unknown>;
        const month = toStringOrNull(monthRow.month);
        const profit = toNumber(monthRow.profit);
        if (!month || profit == null) {
          return null;
        }
        return { month, profit };
      })
      .filter((item): item is PerformanceMonthlyProfitRow => item != null),
  };
}

function parseInterpretation(raw: unknown): PerformanceInterpretation | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  return {
    model: toStringOrNull(row.model),
    conditional: toStringOrNull(row.conditional),
    risk: toStringOrNull(row.risk),
  };
}

function parsePresetStreakReference(
  raw: unknown,
): PerformancePresetStreakReference | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const row = raw as Record<string, unknown>;
  const rowsRaw = Array.isArray(row.rows) ? row.rows : [];
  return {
    available: row.available === true,
    reason: toStringOrNull(row.reason),
    note: toStringOrNull(row.note),
    rows: rowsRaw
      .map((item): PerformancePresetStreakRow | null => {
        if (!item || typeof item !== "object") {
          return null;
        }
        const entry = item as Record<string, unknown>;
        const key = toStringOrNull(entry.key);
        const label = toStringOrNull(entry.label);
        if (!key || !label) {
          return null;
        }
        return {
          key,
          label,
          maxLosingStreakBets: toNumber(entry.max_losing_streak_bets),
          maxLosingStreakRaces: toNumber(entry.max_losing_streak_races),
          longestSlumpDays: toNumber(entry.longest_slump_days),
          nBets: toNumber(entry.n_bets),
          nRaces: toNumber(entry.n_races),
        };
      })
      .filter((item): item is PerformancePresetStreakRow => item != null),
  };
}

export function parsePerformanceDashboard(
  raw: Record<string, unknown> | null | undefined,
): PerformanceDashboardSnapshot | null {
  if (!raw) {
    return null;
  }

  const validationRaw =
    raw.validation_period && typeof raw.validation_period === "object"
      ? (raw.validation_period as Record<string, unknown>)
      : {};
  const backtestRaw =
    raw.backtest_conditions && typeof raw.backtest_conditions === "object"
      ? (raw.backtest_conditions as Record<string, unknown>)
      : {};
  const rankByRaw =
    raw.rank_by_model && typeof raw.rank_by_model === "object"
      ? (raw.rank_by_model as Record<string, unknown>)
      : {};
  const baselineRaw =
    raw.baseline_comparison && typeof raw.baseline_comparison === "object"
      ? (raw.baseline_comparison as Record<string, unknown>)
      : {};
  const auditRaw =
    raw.audit && typeof raw.audit === "object"
      ? (raw.audit as Record<string, unknown>)
      : {};

  const presetsRaw = Array.isArray(raw.presets) ? raw.presets : [];
  const rankRowsRaw = Array.isArray(rankByRaw.rows) ? rankByRaw.rows : [];
  const baselineRowsRaw = Array.isArray(baselineRaw.rows)
    ? baselineRaw.rows
    : [];

  return {
    generatedAt: toStringOrNull(raw.generated_at),
    dataKind: toStringOrNull(raw.data_kind),
    validationPeriod: {
      start: toStringOrNull(validationRaw.start),
      end: toStringOrNull(validationRaw.end),
      nWeeks: toNumber(validationRaw.n_weeks),
      nRaces: toNumber(validationRaw.n_races),
      nBets: toNumber(validationRaw.n_bets),
    },
    backtestConditions: {
      available: backtestRaw.available === true,
      source: toStringOrNull(backtestRaw.source),
      description: toStringOrNull(backtestRaw.description),
      note: toStringOrNull(backtestRaw.note),
    },
    presets: presetsRaw
      .map(parsePresetRow)
      .filter((row): row is PerformancePresetRow => row != null),
    rankByRows: rankRowsRaw
      .map(parseRankByRow)
      .filter((row): row is PerformanceRankByRow => row != null),
    rankByAvailable: rankByRaw.available === true,
    rankByReason: toStringOrNull(rankByRaw.reason),
    baselineRows: baselineRowsRaw
      .map(parseBaselineRow)
      .filter((row): row is PerformanceBaselineRow => row != null),
    baselineAvailable: baselineRaw.available === true,
    baselineReason: toStringOrNull(baselineRaw.reason),
    modelPerformance: parseModelPerformance(raw.model_performance),
    conditionalAnalysis: parseConditionalAnalysis(raw.conditional_analysis),
    riskAnalysis: parseRiskAnalysis(raw.risk_analysis),
    forwardOpsCharts: parseForwardOpsCharts(raw.forward_ops_charts),
    interpretation: parseInterpretation(raw.interpretation),
    proSummary: parseProSummary(raw.pro_summary),
    presetStreakReference: parsePresetStreakReference(
      raw.preset_streak_reference,
    ),
    audit: {
      sourceProgressPath: toStringOrNull(auditRaw.source_progress_path),
      portfolioBetsPaths: Array.isArray(auditRaw.portfolio_bets_paths)
        ? auditRaw.portfolio_bets_paths.filter(
            (path): path is string => typeof path === "string",
          )
        : [],
      predictionsPaths: Array.isArray(auditRaw.predictions_paths)
        ? auditRaw.predictions_paths.filter(
            (path): path is string => typeof path === "string",
          )
        : [],
      nPortfolioFilesLoaded: toNumber(auditRaw.n_portfolio_files_loaded),
      nPredictionsFilesLoaded: toNumber(auditRaw.n_predictions_files_loaded),
    },
  };
}

export function formatDrawdown(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return `${(value * 100).toFixed(1)}%`;
}
