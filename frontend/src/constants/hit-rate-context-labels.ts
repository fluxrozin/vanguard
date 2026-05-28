/** doctrine_alignment.hit_rate_context.verdict のユーザー向けラベル（Plan §5.13.4） */

export const HIT_RATE_VERDICT_LABELS: Record<string, string> = {
  normal: "想定の範囲内",
  above_high: "やや高め(想定より当たっている)",
  below_low: "想定より低い(要確認)",
};

export function resolveHitRateVerdictLabel(verdict: string | null): string {
  if (!verdict) {
    return "—";
  }
  return HIT_RATE_VERDICT_LABELS[verdict] ?? "判定を特定できない";
}
