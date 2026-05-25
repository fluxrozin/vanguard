import { resolveRollbackReasonLabel } from "@/constants/no-bet-labels";

const RECOMMENDED_ACTION_LABELS: Record<string, string> = {
  continue: "通常運用",
  reduce: "縮退中（減額推奨）",
  stop: "縮退中（停止推奨）",
};

export interface ShrinkPhaseInput {
  recommendedAction?: string | null;
  rollbackReason?: string | null;
  guardrailTriggered?: boolean;
}

/** 週次監視から shrink フェーズ名のみを導出する（乗数の生値は出さない）。 */
export function resolveShrinkPhaseLabel(input: ShrinkPhaseInput): string {
  const action = input.recommendedAction?.trim() ?? "";
  if (action === "reduce" || action === "stop") {
    return RECOMMENDED_ACTION_LABELS[action] ?? "縮退中";
  }

  const rollback = input.rollbackReason?.trim() ?? "";
  if (rollback && rollback !== "rollback_status_ok") {
    const rollbackLabel = resolveRollbackReasonLabel(rollback);
    if (rollbackLabel.includes("縮退") || rollbackLabel.includes("停止")) {
      return rollbackLabel;
    }
  }

  if (input.guardrailTriggered) {
    return "ガードレール発動（要確認）";
  }

  if (action === "continue") {
    return RECOMMENDED_ACTION_LABELS.continue;
  }

  return action
    ? (RECOMMENDED_ACTION_LABELS[action] ?? action)
    : "フェーズ未設定";
}
