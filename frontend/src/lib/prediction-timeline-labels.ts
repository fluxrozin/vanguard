import {
  isProRaceTacticKey,
  normalizeProRaceTacticForUi,
  resolveProRaceTacticDisplayLabel,
  type ProRaceTacticKey,
} from "@/constants/pro-race-tactic";
import {
  formatDataVersionTimestamp,
  formatJstTimestamp,
  formatYen,
} from "@/lib/format-utils";
import type { PredictionSnapshotListItem } from "@/lib/types";

/** PRO 予測履歴プルダウン: 予測未選択（最新 DB 出馬表） */
export const PREDICTION_TIMELINE_RACE_CARD_ONLY_LABEL = "出馬表のみ（最新 DB）";

const PURCHASE_STATUS_LABELS = {
  pending: "購入待ち",
  committed: "購入確定",
  passed: "見送り確定",
} as const;

function strategyLabel(row: PredictionSnapshotListItem): string {
  if (row.pro_race_tactic && isProRaceTacticKey(row.pro_race_tactic)) {
    const version = row.tactic_profile_version ?? null;
    const raw = row.pro_race_tactic as ProRaceTacticKey;
    const uiKey = normalizeProRaceTacticForUi(raw, {
      tacticProfileVersion: version,
    });
    return resolveProRaceTacticDisplayLabel(raw, uiKey, {
      tacticProfileVersion: version,
    });
  }
  if (row.strategy_mode === "single_race_opt") {
    return "単体最適化";
  }
  return "標準";
}

/** 予測履歴チップ・一覧行の短いラベル */
export function formatPredictionTimelineChip(
  row: PredictionSnapshotListItem,
): string {
  const time = formatJstTimestamp(row.generated_at);
  const strategy = strategyLabel(row);
  const betStars = row.bet_recommendation_stars ?? 0;
  const confStars = row.prediction_confidence_stars ?? 0;
  let strength = "分析できない";
  if (betStars > 0) {
    strength = `勝負度 ${betStars}/5`;
  } else if (confStars > 0) {
    strength = `分析信頼度 ${confStars}/5`;
  }
  return `${time} · ${strategy} · ${strength}`;
}

const EVALUATION_OUTCOME_LABELS = {
  hit: "的中",
  miss: "外れ",
} as const;

/** 予測履歴の補助行（点数・金額・的中/外れ・採用）。見送り時も 0 点・0 円で 2 行固定 */
export function formatPredictionTimelineMeta(
  row: PredictionSnapshotListItem,
): string {
  const parts: string[] = [
    `${row.ticket_count} 点`,
    formatYen(row.total_recommended_bet),
  ];
  if (row.decision === "BET" && row.evaluation_outcome) {
    parts.push(EVALUATION_OUTCOME_LABELS[row.evaluation_outcome]);
  }
  if (row.purchase_status) {
    parts.push(PURCHASE_STATUS_LABELS[row.purchase_status]);
  }
  if (row.is_adopted) {
    parts.push("採用");
  }
  return parts.join(" · ");
}

/** Dev 向け: 履歴行の予測日時・データ世代（2 行） */
export function formatPredictionTimelineUpdateInfo(
  row: PredictionSnapshotListItem,
): string {
  return [
    `予測日時: ${formatJstTimestamp(row.snapshot_at)}`,
    `データ世代: ${formatDataVersionTimestamp(row.data_version)}`,
  ].join("\n");
}

export function purchaseStatusLabel(
  status: NonNullable<PredictionSnapshotListItem["purchase_status"]>,
): string {
  return PURCHASE_STATUS_LABELS[status];
}
