/** 週次性能ダッシュボード（Perf-1）用の定数とパーサ */

export const WEEKLY_BET_TYPE_ORDER = [
  "win",
  "show",
  "wide",
  "frame_quinella",
  "quinella",
  "exacta",
  "trio",
  "trifecta",
] as const;

export type WeeklyBetTypeKey = (typeof WEEKLY_BET_TYPE_ORDER)[number];

export type BetTypeMetricsRow = {
  n_bets: number;
  roi: number;
  hit_rate: number;
  n_hits?: number;
  total_bet?: number;
  total_return?: number;
  total_profit?: number;
  roi_slippage_3pct?: number;
};

export type WeeklyTraceabilitySnapshot = {
  weekLabel: string | null;
  weekStart: string | null;
  weekEnd: string | null;
  nBets: number | null;
  roiProxyCorrected: number | null;
  maxDrawdown: number | null;
  uniqueRaceDates: number | null;
  dataRangeStart: string | null;
  dataRangeEnd: string | null;
};

function toNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return null;
}

function toStringField(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

function parseBetTypeMetricsRow(value: unknown): BetTypeMetricsRow | null {
  if (!value || typeof value !== "object") {
    return null;
  }
  const record = value as Record<string, unknown>;
  const nBets = toNumber(record.n_bets);
  const roi = toNumber(record.roi);
  const hitRate = toNumber(record.hit_rate);
  if (nBets == null || roi == null || hitRate == null) {
    return null;
  }
  return {
    n_bets: nBets,
    roi,
    hit_rate: hitRate,
    n_hits: toNumber(record.n_hits) ?? undefined,
    total_bet: toNumber(record.total_bet) ?? undefined,
    total_return: toNumber(record.total_return) ?? undefined,
    total_profit: toNumber(record.total_profit) ?? undefined,
    roi_slippage_3pct: toNumber(record.roi_slippage_3pct) ?? undefined,
  };
}

/** progress / latest から券種別 metrics をマージする（latest を優先） */
export function resolveMetricsByBetType(
  progressMetrics: Record<string, unknown> | null | undefined,
  latestMetrics: Record<string, unknown> | null | undefined,
): Record<string, BetTypeMetricsRow> {
  const out: Record<string, BetTypeMetricsRow> = {};
  for (const source of [progressMetrics, latestMetrics]) {
    if (!source || typeof source !== "object") {
      continue;
    }
    for (const [key, raw] of Object.entries(source)) {
      const parsed = parseBetTypeMetricsRow(raw);
      if (parsed) {
        out[key] = parsed;
      }
    }
  }
  return out;
}

export function parseWeeklyTraceabilityFromLatest(
  latest: Record<string, unknown> | null,
): WeeklyTraceabilitySnapshot {
  const empty: WeeklyTraceabilitySnapshot = {
    weekLabel: null,
    weekStart: null,
    weekEnd: null,
    nBets: null,
    roiProxyCorrected: null,
    maxDrawdown: null,
    uniqueRaceDates: null,
    dataRangeStart: null,
    dataRangeEnd: null,
  };
  if (!latest) {
    return empty;
  }
  const weekLabel = toStringField(latest.week_label);
  const traceability =
    latest.traceability && typeof latest.traceability === "object"
      ? (latest.traceability as Record<string, unknown>)
      : null;
  const targetWeek =
    traceability?.target_week && typeof traceability.target_week === "object"
      ? (traceability.target_week as Record<string, unknown>)
      : null;
  const dataRange =
    traceability?.data_range && typeof traceability.data_range === "object"
      ? (traceability.data_range as Record<string, unknown>)
      : null;

  return {
    weekLabel,
    weekStart: targetWeek ? toStringField(targetWeek.week_start) : null,
    weekEnd: targetWeek ? toStringField(targetWeek.week_end) : null,
    nBets: toNumber(latest.n_bets),
    roiProxyCorrected: toNumber(latest.roi_proxy_corrected),
    maxDrawdown: toNumber(latest.max_drawdown),
    uniqueRaceDates: dataRange ? toNumber(dataRange.unique_race_dates) : null,
    dataRangeStart: dataRange
      ? toStringField(dataRange.data_range_start)
      : null,
    dataRangeEnd: dataRange ? toStringField(dataRange.data_range_end) : null,
  };
}

export function formatRoiMultiplier(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return `${(value * 100).toFixed(1)}%`;
}

export function formatJpy(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return `${value.toLocaleString("ja-JP")}円`;
}

export function formatPercent(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return `${(value * 100).toFixed(1)}%`;
}
