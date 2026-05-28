/** 予測 API `decision` のユーザー向け表示ラベル */

export type PredictionDecision = "BET" | "NO_BET" | "ERROR";

export const PREDICTION_DECISION_LABELS: Record<PredictionDecision, string> = {
  BET: "購入推奨",
  NO_BET: "見送り",
  ERROR: "エラー",
};

export function getPredictionDecisionLabel(
  decision: PredictionDecision,
): string {
  return PREDICTION_DECISION_LABELS[decision] ?? "判定を特定できない";
}
