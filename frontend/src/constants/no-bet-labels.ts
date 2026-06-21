/**
 * P16 Stage 0 — Operator UX 理由ラベル正本（下書き）。
 *
 * `guardrail_reasons` キーおよび週次監視 reason と 1:1 対応する。
 * バックエンド正本: `src/vanguard/models/prediction.py`（API `no_bet_reason_code`）。
 * 合議: Plan §10 #14（上書き機能は本期実装しない）。
 */

/** meta_model_runner が日次に付与する auto-halt キー（`|` 区切り） */
export const GUARDRAIL_REASON_LABELS = {
  daily_stop_loss_rate: "日次損失率上限到達(当日停止)",
  daily_stop_consecutive_losses: "連敗上限到達(当日停止)",
} as const;

/** mvp_weekly_summary が guardrail 監視に付与するプレフィックス（値付き文字列の先頭） */
export const GUARDRAIL_MONITORING_PREFIX_LABELS = {
  rolling_sharpe: "直近8週の安定性(Sharpe)が基準を下回った",
  rolling_mean_roi: "直近8週の回収率(ROI)が基準を下回った",
} as const;

/** 週次の慎重運用 / 見送り監視 reason（運用状態の表示・ダッシュボード向け） */
export const ROLLBACK_REASON_LABELS = {
  rollback_status_ok: "慎重運用の警告なし",
  rollback_roi_streak_warn: "回収率(ROI)が2週続けて悪化(慎重運用を続ける)",
  rollback_roi_streak: "回収率(ROI)が3週続けて悪化",
  rollback_guardrail_streak_warn:
    "安全装置(ガードレール)が2週続けて作動(慎重運用を続ける)",
  rollback_guardrail_streak: "安全装置(ガードレール)が3週続けて作動",
  rollback_roi_streak_and_guardrail_streak:
    "回収率(ROI)と安全装置(ガードレール)の両方で停止条件",
  no_bet_rate_warn_streak: "見送りが2週続けて多い(警告)",
  no_bet_rate_stop_streak: "見送りが2週続けて多い(停止)",
  consecutive_no_bet_races_warn: "連続して買わないレースが続いている(警告)",
  no_bet_status_ok: "見送りの割合は平常どおり",
} as const;

/**
 * API `no_bet_reason_code` の表示ラベル正本。
 * バックエンド: `src/vanguard/models/prediction.py` の `NO_BET_REASON_LABELS` と整合すること。
 */
export const NO_BET_REASON_LABELS = {
  EV_BELOW_THRESHOLD: "現時点では優位性が低いため",
  ODDS_UNAVAILABLE: "オッズを取得できなかったため",
  EMPTY_ENTRIES: "出馬情報がないため",
  WIN_EV_BELOW_THRESHOLD: "優位性が低いため",
  SHOW_EV_BELOW_THRESHOLD: "優位性が低いため",
  WIDE_EV_BELOW_THRESHOLD: "優位性が低いため",
  FRAME_QUINELLA_EV_BELOW_THRESHOLD: "優位性が低いため",
  QUINELLA_EV_BELOW_THRESHOLD: "優位性が低いため",
  EXACTA_EV_BELOW_THRESHOLD: "優位性が低いため",
  TRIO_EV_BELOW_THRESHOLD: "優位性が低いため",
  TRIFECTA_EV_BELOW_THRESHOLD: "優位性が低いため",
  FALLBACK_CIRCUIT_OPEN: "フォールバック異常が継続しているため",
  RACE_TYPE_SKIP: "対象外レースのため",
  ALLOCATION_ZERO: "配分できないため",
  DECISION_SCORE_BELOW_THRESHOLD: "判断スコアが不足しているため",
  MIN_CONFIDENCE_GAP: "信頼度差が不足しているため",
  DAILY_BUDGET_LIMIT: "日次予算上限に達したため",
  NO_CANDIDATE: "購入候補がないため",
  ODDS_DROP_SKIP: "オッズが急落したため",
  ODDS_VOLATILITY_SKIP: "オッズ変動が大きいため",
  FEATURE_MISSING_SKIP: "特徴量が欠損しているため",
  SINGLE_RACE_PROFIT_GATE: "期待利益が不足しているため",
  SINGLE_RACE_TICKET_GATE: "券種数条件を満たさないため",
  SINGLE_RACE_P10_GATE: "下位利益条件を満たさないため",
  SINGLE_RACE_CONCENTRATION_GATE: "集中度上限を超えるため",
  TACTIC_MIN_DISTINCT_HORSES: "軸馬数が不足しているため",
  STAKING_HALT: "購入停止状態(監視または手動設定)のため",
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
  race_type_skip: "レース種別除外 (障害・地方・新馬)",
  allocation_zero: "配分ゼロ (MILP 不可)",
  staking_halt: "購入停止(監視または手動設定)",
} as const;

export type GuardrailReasonKey = keyof typeof GUARDRAIL_REASON_LABELS;
export type RollbackReasonKey = keyof typeof ROLLBACK_REASON_LABELS;
export type NoBetReasonCode = keyof typeof NO_BET_REASON_LABELS;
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
  return "安全装置(ガードレール)の理由を特定できない";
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

/** 週次 `latest_rollback_status` 等を UI ラベルに変換する（reason と同一辞書） */
export function resolveRollbackStatusLabel(status: string): string {
  return resolveRollbackReasonLabel(status);
}

/** 週次縮退 / no_bet reason を UI ラベルに変換する */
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
  return "運用状態の理由を特定できない";
}

/** API `no_bet_reason_code` を UI ラベルに変換する (保存済み文言より優先) */
export function resolveNoBetReasonLabel(
  code: string | null | undefined,
): string {
  const trimmed = code?.trim() ?? "";
  if (!trimmed) {
    return "理由未設定";
  }
  return (
    NO_BET_REASON_LABELS[trimmed as NoBetReasonCode] ??
    "見送り理由を特定できない"
  );
}

/** portfolio 内部 reason を UI ラベルに変換する */
export function resolvePortfolioNoBetReasonLabel(reason: string): string {
  const trimmed = reason.trim();
  if (!trimmed) {
    return "理由未設定";
  }
  return (
    PORTFOLIO_NO_BET_REASON_LABELS[trimmed as PortfolioNoBetReasonKey] ??
    "見送り理由を特定できない"
  );
}
