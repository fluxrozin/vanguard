/** 星判断の材料を出さない見送り理由（Operator では「分析できない」） */
export const UNANALYZABLE_NO_BET_REASON_CODES = new Set<string>([
  "RACE_TYPE_SKIP",
  "FEATURE_MISSING_SKIP",
  "FALLBACK_CIRCUIT_OPEN",
  "STAKING_HALT",
  "ODDS_UNAVAILABLE",
  "EMPTY_ENTRIES",
  "DAILY_BUDGET_LIMIT",
]);

export const UNANALYZABLE_PREDICTION_COPY: Record<
  string,
  { headline: string; explanation: string }
> = {
  RACE_TYPE_SKIP: {
    headline: "分析できない",
    explanation: "対象外のレースのため、星で判断できる材料を出せない。",
  },
  FEATURE_MISSING_SKIP: {
    headline: "分析できない",
    explanation: "データが足りないため、星で判断できる材料を出せない。",
  },
  FALLBACK_CIRCUIT_OPEN: {
    headline: "分析できない",
    explanation: "予測経路の異常のため、星で判断できる材料を出せない。",
  },
  STAKING_HALT: {
    headline: "分析できない",
    explanation: "購入停止中のため、買い目は出さない。",
  },
  ODDS_UNAVAILABLE: {
    headline: "分析できない",
    explanation: "オッズが取れないため、星で判断できる材料を出せない。",
  },
  EMPTY_ENTRIES: {
    headline: "分析できない",
    explanation: "出馬情報がないため、星で判断できる材料を出せない。",
  },
  DAILY_BUDGET_LIMIT: {
    headline: "分析できない",
    explanation: "その日の購入上限に達したため、買い目は出さない。",
  },
};

export const UNANALYZABLE_PREDICTION_FALLBACK = {
  headline: "分析できない",
  explanation: "このレースは星で判断できる材料を出せない。",
} as const;

export function resolveUnanalyzableCopy(
  reasonCode: string | null | undefined,
): {
  headline: string;
  explanation: string;
} {
  const trimmed = reasonCode?.trim() ?? "";
  return (
    UNANALYZABLE_PREDICTION_COPY[trimmed] ?? UNANALYZABLE_PREDICTION_FALLBACK
  );
}
