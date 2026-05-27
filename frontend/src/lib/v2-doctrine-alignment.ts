/** doctrine_alignment 週次ブロックの型とパーサ (Plan §5.13). */

export type SignedKlDistribution = {
  cell_a_plus_count: number;
  cell_a_minus_skip_count: number;
  cell_b_plus_buy_count: number;
  cell_b_minus_fade_count: number;
  cell_c_plus_dream_count: number;
  cell_c_minus_spurious_count: number;
};

export type DoctrineAlignmentSnapshot = {
  available: boolean;
  reason: string | null;
  weekLabel: string | null;
  zoneShare: Record<string, number>;
  zoneShareWithinAnchor: boolean | null;
  signedKl: SignedKlDistribution | null;
  schoolClassification: string | null;
  hitRate: number | null;
  avgPayoutMultiplier: number | null;
  autoHaltStatus: string | null;
  autoHaltTriggered: string[];
  doctrinePenaltyAlpha: number | null;
  lossWeekLabels: Record<string, number>;
  tacticSwitchCount: number | null;
  tacticSwitchReviewRequired: boolean;
  tacticDistinctPerDayMax: number | null;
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

function parseSignedKl(
  record: Record<string, unknown>,
): SignedKlDistribution | null {
  const keys = [
    "cell_a_plus_count",
    "cell_a_minus_skip_count",
    "cell_b_plus_buy_count",
    "cell_b_minus_fade_count",
    "cell_c_plus_dream_count",
    "cell_c_minus_spurious_count",
  ] as const;
  const out: Partial<SignedKlDistribution> = {};
  for (const key of keys) {
    const num = toNumber(record[key]);
    if (num == null) {
      return null;
    }
    out[key] = num;
  }
  return out as SignedKlDistribution;
}

function parseZoneShare(value: unknown): Record<string, number> {
  if (!value || typeof value !== "object") {
    return {};
  }
  const out: Record<string, number> = {};
  for (const [key, raw] of Object.entries(value as Record<string, unknown>)) {
    const num = toNumber(raw);
    if (num != null) {
      out[key] = num;
    }
  }
  return out;
}

function parseLossWeekLabels(value: unknown): Record<string, number> {
  if (!value || typeof value !== "object") {
    return {};
  }
  const out: Record<string, number> = {};
  for (const [key, raw] of Object.entries(value as Record<string, unknown>)) {
    const num = toNumber(raw);
    if (num != null) {
      out[key] = num;
    }
  }
  return out;
}

/** 週次 latest JSON から doctrine_alignment スナップショットを構築する */
export function parseDoctrineAlignmentFromLatest(
  latest: Record<string, unknown> | null,
): DoctrineAlignmentSnapshot {
  const empty: DoctrineAlignmentSnapshot = {
    available: false,
    reason: null,
    weekLabel: null,
    zoneShare: {},
    zoneShareWithinAnchor: null,
    signedKl: null,
    schoolClassification: null,
    hitRate: null,
    avgPayoutMultiplier: null,
    autoHaltStatus: null,
    autoHaltTriggered: [],
    doctrinePenaltyAlpha: null,
    lossWeekLabels: {},
    tacticSwitchCount: null,
    tacticSwitchReviewRequired: false,
    tacticDistinctPerDayMax: null,
  };
  if (!latest) {
    return empty;
  }
  const weekLabel = toStringField(latest.week_label);
  const alignment = latest.doctrine_alignment;
  if (!alignment || typeof alignment !== "object") {
    return { ...empty, weekLabel, reason: "doctrine_alignment ブロックなし" };
  }
  const record = alignment as Record<string, unknown>;
  const available = record.available === true;
  const triggered = Array.isArray(record.auto_halt_triggered)
    ? record.auto_halt_triggered.filter(
        (item): item is string => typeof item === "string",
      )
    : [];
  return {
    available,
    reason: toStringField(record.reason),
    weekLabel,
    zoneShare: parseZoneShare(record.zone_share),
    zoneShareWithinAnchor:
      typeof record.zone_share_within_anchor === "boolean"
        ? record.zone_share_within_anchor
        : null,
    signedKl:
      record.signed_kl_distribution &&
      typeof record.signed_kl_distribution === "object"
        ? parseSignedKl(
            record.signed_kl_distribution as Record<string, unknown>,
          )
        : null,
    schoolClassification: toStringField(record.school_classification),
    hitRate: toNumber(record.hit_rate),
    avgPayoutMultiplier: toNumber(record.avg_payout_multiplier),
    autoHaltStatus: toStringField(record.auto_halt_status),
    autoHaltTriggered: triggered,
    doctrinePenaltyAlpha: toNumber(record.doctrine_penalty_alpha),
    lossWeekLabels: parseLossWeekLabels(record.loss_week_labels),
    tacticSwitchCount: toNumber(record.tactic_switch_count),
    tacticSwitchReviewRequired: record.tactic_switch_review_required === true,
    tacticDistinctPerDayMax: toNumber(record.tactic_distinct_per_day_max),
  };
}

export function formatPercent(value: number | null): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return `${(value * 100).toFixed(1)}%`;
}

export function formatShareRecord(shares: Record<string, number>): string {
  const entries = Object.entries(shares);
  if (entries.length === 0) {
    return "—";
  }
  return entries
    .map(([zone, share]) => `${zone}: ${formatPercent(share)}`)
    .join(" · ");
}
