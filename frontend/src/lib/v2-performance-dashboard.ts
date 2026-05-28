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
  proSummary: PerformanceProSummarySnapshot | null;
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
    proSummary: parseProSummary(raw.pro_summary),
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
