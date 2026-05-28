/** 週次モニタリング（legacy /monitoring）表示用ヘルパ */

import { resolveRollbackReasonLabel } from "@/constants/no-bet-labels";
import type { WeeklyRecentActionRow } from "@/lib/api-client";

export const RECOMMENDED_ACTION_LABELS: Record<string, string> = {
  continue: "継続（いつもどおり）",
  stop: "停止（購入を控える）",
  reduce: "減額（慎重に）",
};

export function formatRecommendedAction(
  action: string,
  reason?: string,
): string {
  const label = RECOMMENDED_ACTION_LABELS[action] ?? "状態を判定できない";
  if (!reason?.trim()) {
    return label;
  }
  const reasonLabel = resolveRollbackReasonLabel(reason);
  return `${label}（${reasonLabel}）`;
}

export function recommendedActionToneClass(action?: string | null): string {
  if (action === "continue") {
    return "bg-emerald-100 text-emerald-800";
  }
  if (action === "reduce") {
    return "bg-amber-100 text-amber-800";
  }
  if (action === "stop") {
    return "bg-red-100 text-red-800";
  }
  return "bg-muted text-muted-foreground";
}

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

export type Cg1WeeklyIncrementSnapshot = {
  nBets: number | null;
  eligible: boolean | null;
  increment: number | null;
  weekLabel: string | null;
};

/** 週次 latest JSON から今週の目標カウント追加分を抽出する */
export function parseCg1WeeklyIncrement(
  latest: Record<string, unknown> | null,
): Cg1WeeklyIncrementSnapshot {
  if (!latest) {
    return {
      nBets: null,
      eligible: null,
      increment: null,
      weekLabel: null,
    };
  }
  const nBets = toNumber(latest.n_bets);
  const eligible =
    "cg1_count_eligible" in latest &&
    typeof latest.cg1_count_eligible === "boolean"
      ? latest.cg1_count_eligible
      : null;
  const increment =
    nBets != null && eligible != null
      ? eligible === true
        ? Math.max(0, Math.trunc(nBets))
        : 0
      : null;
  const weekLabel =
    "week_label" in latest && typeof latest.week_label === "string"
      ? latest.week_label
      : null;
  return { nBets, eligible, increment, weekLabel };
}

export function firstRecentActionRow(
  rows: WeeklyRecentActionRow[],
): WeeklyRecentActionRow | null {
  return rows[0] ?? null;
}
