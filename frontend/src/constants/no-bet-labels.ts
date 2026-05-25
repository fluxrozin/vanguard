/**
 * P16 Stage 0 — Operator UX 理由ラベル正本（下書き）。
 *
 * `guardrail_reasons` キーおよび週次監視 reason と 1:1 対応する。
 * バックエンド正本: `src/vanguard/models/prediction.py`（API `no_bet_reason_code`）。
 * 合議: Plan §10 #14（上書き機能は本期実装しない）。
 */

/** meta_model_runner が日次に付与する auto-halt キー（`|` 区切り） */
export const GUARDRAIL_REASON_LABELS = {
  daily_stop_loss_rate: "日次損失率上限到達（当日停止）",
  daily_stop_consecutive_losses: "連敗上限到達（当日停止）",
} as const;

/** mvp_weekly_summary が guardrail 監視に付与するプレフィックス（値付き文字列の先頭） */
export const GUARDRAIL_MONITORING_PREFIX_LABELS = {
  rolling_sharpe: "ローリング Sharpe 警戒",
  rolling_mean_roi: "ローリング ROI 警戒",
} as const;

/** 週次 rollback / no_bet 監視 reason（shrink インジケータ・monitoring 画面向け） */
export const ROLLBACK_REASON_LABELS = {
  rollback_status_ok: "ロールバック警戒なし",
  rollback_roi_streak_warn: "ROI 劣化 2 週連続（縮退継続）",
  rollback_roi_streak: "ROI 劣化 3 週連続",
  rollback_guardrail_streak_warn: "ガードレール 2 週連続（縮退継続）",
  rollback_guardrail_streak: "ガードレール 3 週連続",
  rollback_roi_streak_and_guardrail_streak: "ROI・ガードレール複合停止",
  no_bet_rate_warn_streak: "見送り率 2 週連続警戒",
  no_bet_rate_stop_streak: "見送り率 2 週連続停止",
  consecutive_no_bet_races_warn: "連続見送りレース警戒",
  no_bet_status_ok: "見送り率正常",
} as const;

/** portfolio_simulator が race_decision CSV に記録する内部 reason コード */
export const PORTFOLIO_NO_BET_REASON_LABELS = {
  min_race_ev: "期待値ゲート未達",
  min_confidence_gap: "信頼度差不足",
  insufficient_runners: "出走頭数不足",
  skip_if_odds_drop_gt: "オッズ急落スキップ",
  skip_if_volatility_gt: "オッズ変動スキップ",
  skip_if_feature_missing_rate_gt: "特徴量欠損スキップ",
  max_bet_per_day: "日次予算上限到達",
  no_candidate: "購入候補なし",
  pair_unavailable: "組合せ候補なし",
  decision_score_below_threshold: "Decision スコア未達",
  race_type_skip: "レース種別除外 (障害・地方)",
  allocation_zero: "配分ゼロ (MILP 不可)",
} as const;

export type GuardrailReasonKey = keyof typeof GUARDRAIL_REASON_LABELS;
export type RollbackReasonKey = keyof typeof ROLLBACK_REASON_LABELS;
export type PortfolioNoBetReasonKey =
  keyof typeof PORTFOLIO_NO_BET_REASON_LABELS;

function matchPrefixLabel(
  reason: string,
  prefixLabels: Record<string, string>,
): string | undefined {
  for (const [prefix, label] of Object.entries(prefixLabels)) {
    if (reason === prefix || reason.startsWith(`${prefix}=`)) {
      return label;
    }
  }
  return undefined;
}

/** guardrail_reasons トークン（単一）を UI 表示ラベルに変換する */
export function resolveGuardrailReasonLabel(reason: string): string {
  const trimmed = reason.trim();
  if (!trimmed) {
    return "理由未設定";
  }
  const exact = GUARDRAIL_REASON_LABELS[trimmed as GuardrailReasonKey];
  if (exact) {
    return exact;
  }
  const prefix = matchPrefixLabel(trimmed, GUARDRAIL_MONITORING_PREFIX_LABELS);
  if (prefix) {
    return prefix;
  }
  return trimmed;
}

/** `|` 区切り guardrail_reasons 文字列をラベル配列に変換する */
export function resolveGuardrailReasonLabels(reasons: string): string[] {
  if (!reasons.trim()) {
    return [];
  }
  return reasons
    .split("|")
    .map((token) => token.trim())
    .filter(Boolean)
    .map(resolveGuardrailReasonLabel);
}

/** 週次 rollback / no_bet reason を UI ラベルに変換する */
export function resolveRollbackReasonLabel(reason: string): string {
  const trimmed = reason.trim();
  if (!trimmed) {
    return "理由未設定";
  }
  const exact = ROLLBACK_REASON_LABELS[trimmed as RollbackReasonKey];
  if (exact) {
    return exact;
  }
  if (trimmed.startsWith("no_bet_rate_stop_streak_by_bet_type:")) {
    return "券種別見送り率停止";
  }
  if (trimmed.startsWith("no_bet_rate_warn_streak_by_bet_type:")) {
    return "券種別見送り率警戒";
  }
  return trimmed;
}

/** portfolio 内部 reason を UI ラベルに変換する */
export function resolvePortfolioNoBetReasonLabel(reason: string): string {
  const trimmed = reason.trim();
  if (!trimmed) {
    return "理由未設定";
  }
  return (
    PORTFOLIO_NO_BET_REASON_LABELS[trimmed as PortfolioNoBetReasonKey] ??
    trimmed
  );
}
