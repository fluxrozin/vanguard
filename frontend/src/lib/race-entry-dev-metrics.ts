import type {
  EntryHorseDevMetrics,
  LatestPredictionResponse,
} from "@/lib/types";

/** Dev 出馬表列向け: 馬番 → 予測時点メトリクス */
export function getEntryMetricsByHorse(
  prediction: LatestPredictionResponse | null | undefined,
): Map<number, EntryHorseDevMetrics> {
  const result = new Map<number, EntryHorseDevMetrics>();
  if (prediction == null) {
    return result;
  }

  const fromPrediction = prediction.entry_metrics_by_horse;
  if (fromPrediction != null) {
    for (const [horseKey, metrics] of Object.entries(fromPrediction)) {
      result.set(Number(horseKey), metrics);
    }
    return result;
  }

  const fromDevDebug = prediction.dev_debug?.entry_metrics_by_horse;
  if (fromDevDebug != null) {
    for (const [horseKey, metrics] of Object.entries(fromDevDebug)) {
      result.set(Number(horseKey), metrics);
    }
  }

  return result;
}

/** 内部数値列の表示 (欠損は em dash) */
export function formatDevMetricValue(
  value: number | null | undefined,
  fractionDigits = 3,
): string {
  if (value == null || !Number.isFinite(value)) {
    return "\u2015";
  }
  return value.toFixed(fractionDigits);
}

/** EV 閾値判定の表示 */
export function formatDevThresholdLabel(meets: boolean | null | undefined): {
  text: string;
  ariaLabel: string;
} {
  if (meets === true) {
    return { text: "\u2713", ariaLabel: "EV 閾値を満たす" };
  }
  if (meets === false) {
    return { text: "\u2717", ariaLabel: "EV 閾値未達" };
  }
  return { text: "\u2015", ariaLabel: "EV 閾値判定なし" };
}

/** ランク列の表示 */
export function formatDevRankValue(rank: number | null | undefined): string {
  if (rank == null || !Number.isFinite(rank)) {
    return "\u2015";
  }
  return String(rank);
}
