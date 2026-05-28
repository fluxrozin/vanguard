import { resolveHitRateVerdictLabel } from "@/constants/hit-rate-context-labels";

export type AutoHaltSnapshot = {
  status: string | null;
  triggered: string[];
};

export type HitRateContextSnapshot = {
  verdict: string | null;
  verdictLabel: string;
  tacticBaselineKey: string | null;
  psychologicalFloorBreached: boolean;
  available: boolean;
  current: number | null;
  expectedRangeLow: number | null;
  expectedRangeHigh: number | null;
  backtestMean: number | null;
  psychologicalFloor: number | null;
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

function isStringArray(value: unknown): value is string[] {
  return (
    Array.isArray(value) && value.every((item) => typeof item === "string")
  );
}

function parseHitRateContextRecord(
  record: Record<string, unknown>,
): HitRateContextSnapshot {
  const ctx = record.hit_rate_context;
  if (!ctx || typeof ctx !== "object") {
    return {
      verdict: null,
      verdictLabel: "—",
      tacticBaselineKey: null,
      psychologicalFloorBreached: false,
      available: false,
      current: null,
      expectedRangeLow: null,
      expectedRangeHigh: null,
      backtestMean: null,
      psychologicalFloor: null,
    };
  }
  const ctxRecord = ctx as Record<string, unknown>;
  const verdict =
    typeof ctxRecord.verdict === "string" ? ctxRecord.verdict : null;
  const tacticBaselineKey =
    typeof ctxRecord.tactic_baseline_key === "string"
      ? ctxRecord.tactic_baseline_key
      : null;
  const expectedRange =
    ctxRecord.expected_range && typeof ctxRecord.expected_range === "object"
      ? (ctxRecord.expected_range as Record<string, unknown>)
      : null;
  return {
    verdict,
    verdictLabel: resolveHitRateVerdictLabel(verdict),
    tacticBaselineKey,
    psychologicalFloorBreached: ctxRecord.psychological_floor_breached === true,
    available: true,
    current: toNumber(ctxRecord.current),
    expectedRangeLow: expectedRange ? toNumber(expectedRange.low) : null,
    expectedRangeHigh: expectedRange ? toNumber(expectedRange.high) : null,
    backtestMean: toNumber(ctxRecord.backtest_mean),
    psychologicalFloor: toNumber(ctxRecord.psychological_floor),
  };
}

/** 週次 latest JSON の doctrine_alignment から auto-halt を抽出する */
export function parseAutoHaltFromLatest(
  latest: Record<string, unknown> | null,
): AutoHaltSnapshot {
  if (!latest) {
    return { status: null, triggered: [] };
  }
  const alignment = latest.doctrine_alignment;
  if (!alignment || typeof alignment !== "object") {
    return { status: null, triggered: [] };
  }
  const record = alignment as Record<string, unknown>;
  const status =
    typeof record.auto_halt_status === "string"
      ? record.auto_halt_status
      : null;
  const triggered = isStringArray(record.auto_halt_triggered)
    ? record.auto_halt_triggered
    : [];
  return { status, triggered };
}

/** 週次 latest JSON の doctrine_alignment から hit_rate_context を抽出する */
export function parseHitRateContextFromLatest(
  latest: Record<string, unknown> | null,
): HitRateContextSnapshot {
  if (!latest) {
    return {
      verdict: null,
      verdictLabel: "—",
      tacticBaselineKey: null,
      psychologicalFloorBreached: false,
      available: false,
      current: null,
      expectedRangeLow: null,
      expectedRangeHigh: null,
      backtestMean: null,
      psychologicalFloor: null,
    };
  }
  const alignment = latest.doctrine_alignment;
  if (!alignment || typeof alignment !== "object") {
    return {
      verdict: null,
      verdictLabel: "—",
      tacticBaselineKey: null,
      psychologicalFloorBreached: false,
      available: false,
      current: null,
      expectedRangeLow: null,
      expectedRangeHigh: null,
      backtestMean: null,
      psychologicalFloor: null,
    };
  }
  return parseHitRateContextRecord(alignment as Record<string, unknown>);
}
