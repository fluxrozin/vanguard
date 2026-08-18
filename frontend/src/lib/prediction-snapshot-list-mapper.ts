import type {
  LatestPredictionResponse,
  PredictionSnapshotListItem,
} from "@/lib/types";

/** 保存済み予測 JSON 相当から履歴一覧行を組み立てる。 */
export function mapLatestPredictionToSnapshotListItem(
  latest: LatestPredictionResponse,
): PredictionSnapshotListItem {
  const ticketCount = latest.decision === "BET" ? latest.tickets.length : 0;
  const totalRecommendedBet =
    latest.decision === "BET"
      ? latest.strategy_summary.total_recommended_bet
      : 0;

  return {
    prediction_version: latest.prediction_version,
    generated_at: latest.generated_at,
    data_version: latest.data_version,
    snapshot_at: latest.snapshot_at,
    decision: latest.decision,
    strategy_mode: latest.strategy_summary.strategy_mode,
    single_race_preset: latest.single_race_preset ?? null,
    session_mode: latest.session_mode ?? "pro",
    pro_race_tactic: latest.pro_race_tactic ?? null,
    tactic_profile_version: latest.tactic_profile_version ?? null,
    play_race_stance: latest.play_race_stance ?? null,
    purchase_status: null,
    total_recommended_bet: totalRecommendedBet,
    ticket_count: ticketCount,
    bet_recommendation_stars: latest.bet_recommendation_stars ?? 0,
    prediction_confidence_stars: latest.prediction_confidence_stars ?? 0,
    is_adopted: false,
  };
}

/** サーバー応答とローカル楽観行を prediction_version で統合する。 */
export function mergePredictionSnapshotRows(
  serverRows: PredictionSnapshotListItem[],
  localRows: PredictionSnapshotListItem[],
): PredictionSnapshotListItem[] {
  const byVersion = new Map<string, PredictionSnapshotListItem>();
  for (const row of serverRows) {
    byVersion.set(row.prediction_version, row);
  }
  for (const row of localRows) {
    if (!byVersion.has(row.prediction_version)) {
      byVersion.set(row.prediction_version, row);
    }
  }
  return [...byVersion.values()].sort(
    (left, right) =>
      new Date(right.generated_at).getTime() -
      new Date(left.generated_at).getTime(),
  );
}
