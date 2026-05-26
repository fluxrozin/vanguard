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
};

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
    };
  }
  const ctxRecord = ctx as Record<string, unknown>;
  const verdict =
    typeof ctxRecord.verdict === "string" ? ctxRecord.verdict : null;
  const tacticBaselineKey =
    typeof ctxRecord.tactic_baseline_key === "string"
      ? ctxRecord.tactic_baseline_key
      : null;
  return {
    verdict,
    verdictLabel: resolveHitRateVerdictLabel(verdict),
    tacticBaselineKey,
    psychologicalFloorBreached: ctxRecord.psychological_floor_breached === true,
    available: true,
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
    };
  }
  return parseHitRateContextRecord(alignment as Record<string, unknown>);
}
