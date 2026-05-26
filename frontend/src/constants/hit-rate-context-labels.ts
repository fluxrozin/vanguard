/** doctrine_alignment.hit_rate_context.verdict のユーザー向けラベル（Plan §5.13.4） */

export const HIT_RATE_VERDICT_LABELS: Record<string, string> = {
  normal: "正常",
  above_high: "やや高い",
  below_low: "想定外",
};

export function resolveHitRateVerdictLabel(verdict: string | null): string {
  if (!verdict) {
    return "—";
  }
  return HIT_RATE_VERDICT_LABELS[verdict] ?? verdict;
}
