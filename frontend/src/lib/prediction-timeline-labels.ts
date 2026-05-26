import {
  PRO_RACE_TACTIC_KEYS,
  PRO_RACE_TACTIC_LABELS,
  type ProRaceTacticKey,
} from "@/constants/pro-race-tactic";
import { formatJstTimestamp, formatYen } from "@/lib/format-utils";
import type { PredictionSnapshotListItem } from "@/lib/types";

const DECISION_LABELS: Record<PredictionSnapshotListItem["decision"], string> =
  {
    BET: "購入推奨",
    NO_BET: "見送り",
    ERROR: "エラー",
  };

const PURCHASE_STATUS_LABELS = {
  pending: "購入待ち",
  committed: "購入確定",
  passed: "見送り確定",
} as const;

function strategyLabel(row: PredictionSnapshotListItem): string {
  const base = "長期運用";
  if (
    row.pro_race_tactic &&
    PRO_RACE_TACTIC_KEYS.includes(row.pro_race_tactic)
  ) {
    const tactic =
      PRO_RACE_TACTIC_LABELS[row.pro_race_tactic as ProRaceTacticKey];
    return `${base} · ${tactic}`;
  }
  if (row.strategy_mode === "single_race_opt") {
    return "単体最適化";
  }
  return base;
}

/** 予測履歴チップ・一覧行の短いラベル */
export function formatPredictionTimelineChip(
  row: PredictionSnapshotListItem,
): string {
  const time = formatJstTimestamp(row.generated_at);
  const decision = DECISION_LABELS[row.decision];
  const strategy = strategyLabel(row);
  return `${time} · ${decision} · ${strategy}`;
}

/** 予測履歴の補助行（点数・金額・PLAY 確定状態） */
export function formatPredictionTimelineMeta(
  row: PredictionSnapshotListItem,
): string {
  const parts: string[] = [];
  if (row.ticket_count > 0) {
    parts.push(`${row.ticket_count} 点`);
  }
  if (row.total_recommended_bet > 0) {
    parts.push(formatYen(row.total_recommended_bet));
  }
  if (row.purchase_status) {
    parts.push(PURCHASE_STATUS_LABELS[row.purchase_status]);
  }
  return parts.join(" · ");
}

export function purchaseStatusLabel(
  status: NonNullable<PredictionSnapshotListItem["purchase_status"]>,
): string {
  return PURCHASE_STATUS_LABELS[status];
}
