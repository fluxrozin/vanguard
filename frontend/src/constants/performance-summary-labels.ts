/** performance_dashboard.pro_summary のユーザー向けラベル (§9.3 / §9.12) */

import { resolveHitRateVerdictLabel } from "@/constants/hit-rate-context-labels";

export const PERFORMANCE_OVERALL_VERDICT_LABELS: Record<string, string> = {
  continue: "継続",
  caution: "注意",
  review: "要観察",
  insufficient_data: "判定保留",
};

export const PERFORMANCE_ROI_VERDICT_LABELS: Record<string, string> = {
  normal: "想定内",
  above_high: "想定以上",
  below_low: "想定以下",
  insufficient_data: "判定保留",
};

export const PERFORMANCE_MODEL_VERDICT_LABELS: Record<string, string> = {
  normal: "同等",
  above_high: "人気順より優位",
  below_low: "人気順より劣位",
  insufficient_data: "判定保留",
};

export const PERFORMANCE_DRAWDOWN_VERDICT_LABELS: Record<string, string> = {
  normal: "許容範囲",
  above_high: "軽微",
  below_low: "警戒",
  insufficient_data: "判定保留",
};

export function resolvePerformanceOverallVerdictLabel(
  verdict: string | null,
): string {
  if (!verdict) {
    return "—";
  }
  return PERFORMANCE_OVERALL_VERDICT_LABELS[verdict] ?? verdict;
}

export function resolvePerformanceRoiVerdictLabel(
  verdict: string | null,
): string {
  if (!verdict) {
    return "—";
  }
  return PERFORMANCE_ROI_VERDICT_LABELS[verdict] ?? verdict;
}

export function resolvePerformanceModelVerdictLabel(
  verdict: string | null,
): string {
  if (!verdict) {
    return "—";
  }
  return (
    PERFORMANCE_MODEL_VERDICT_LABELS[verdict] ??
    resolveHitRateVerdictLabel(verdict)
  );
}

export function resolvePerformanceDrawdownVerdictLabel(
  verdict: string | null,
): string {
  if (!verdict) {
    return "—";
  }
  return PERFORMANCE_DRAWDOWN_VERDICT_LABELS[verdict] ?? verdict;
}

export function performanceVerdictBadgeVariant(
  verdict: string | null,
): "default" | "secondary" | "destructive" | "outline" {
  if (
    verdict === "below_low" ||
    verdict === "caution" ||
    verdict === "review"
  ) {
    return "destructive";
  }
  if (verdict === "above_high") {
    return "outline";
  }
  if (verdict === "insufficient_data") {
    return "secondary";
  }
  return "secondary";
}
