import { resolveRollbackReasonLabel } from "@/constants/no-bet-labels";

const RECOMMENDED_ACTION_LABELS: Record<string, string> = {
  continue: "いつもどおり購入してよい",
  reduce: "慎重モード(購入金額を減らす)",
  stop: "停止推奨(購入を控える)",
};

export interface ShrinkPhaseInput {
  recommendedAction?: string | null;
  rollbackReason?: string | null;
  guardrailTriggered?: boolean;
}

/** 週次監視から「いまの運用の状態」文言のみを導出する（金額の生値は出さない）。 */
export function resolveShrinkPhaseLabel(input: ShrinkPhaseInput): string {
  const action = input.recommendedAction?.trim() ?? "";
  if (action === "reduce" || action === "stop") {
    return RECOMMENDED_ACTION_LABELS[action] ?? "慎重運用中";
  }

  const rollback = input.rollbackReason?.trim() ?? "";
  if (rollback && rollback !== "rollback_status_ok") {
    const rollbackLabel = resolveRollbackReasonLabel(rollback);
    if (
      rollbackLabel.includes("慎重") ||
      rollbackLabel.includes("停止") ||
      rollbackLabel.includes("警告")
    ) {
      return rollbackLabel;
    }
  }

  if (input.guardrailTriggered) {
    return "安全装置(ガードレール)が作動(要確認)";
  }

  if (action === "continue") {
    return RECOMMENDED_ACTION_LABELS.continue;
  }

  return action
    ? (RECOMMENDED_ACTION_LABELS[action] ?? "状態を判定できない")
    : "状態を判定できない";
}
