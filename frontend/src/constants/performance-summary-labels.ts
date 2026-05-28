/** performance_dashboard.pro_summary のユーザー向けラベル (§9.3 / §9.12) */

import { resolveHitRateVerdictLabel } from "@/constants/hit-rate-context-labels";

export const PERFORMANCE_OVERALL_VERDICT_LABELS: Record<string, string> = {
  continue: "このまま継続してよい",
  caution: "注意して運用する",
  review: "様子を見る",
  insufficient_data: "データ不足のため判定できない",
};

export const PERFORMANCE_ROI_VERDICT_LABELS: Record<string, string> = {
  normal: "想定どおり",
  above_high: "想定より良い",
  below_low: "想定より悪い",
  insufficient_data: "データ不足のため判定できない",
};

export const PERFORMANCE_MODEL_VERDICT_LABELS: Record<string, string> = {
  normal: "人気順と同程度",
  above_high: "人気順より予測が優れている",
  below_low: "人気順より予測が劣っている",
  insufficient_data: "データ不足のため判定できない",
};

export const PERFORMANCE_DRAWDOWN_VERDICT_LABELS: Record<string, string> = {
  normal: "許容できる下落",
  above_high: "下落は小さい",
  below_low: "下落が大きい(注意)",
  insufficient_data: "データ不足のため判定できない",
};

export function resolvePerformanceOverallVerdictLabel(
  verdict: string | null,
): string {
  if (!verdict) {
    return "—";
  }
  return PERFORMANCE_OVERALL_VERDICT_LABELS[verdict] ?? "判定を特定できない";
}

export function resolvePerformanceRoiVerdictLabel(
  verdict: string | null,
): string {
  if (!verdict) {
    return "—";
  }
  return PERFORMANCE_ROI_VERDICT_LABELS[verdict] ?? "判定を特定できない";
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
  return PERFORMANCE_DRAWDOWN_VERDICT_LABELS[verdict] ?? "判定を特定できない";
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
