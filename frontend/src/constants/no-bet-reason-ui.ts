/**
 * 見送り理由別のオペレータ向け UI コピー。
 * `no_bet_reason_code` ごとに見出し・説明・トーンを切り替える。
 */

export type NoBetReasonUiTone = "neutral" | "caution" | "info";

export interface NoBetReasonUiCopy {
  headline: string;
  explanation: string;
  tone: NoBetReasonUiTone;
}

const NO_BET_REASON_UI: Record<string, NoBetReasonUiCopy> = {
  MIN_CONFIDENCE_GAP: {
    headline: "分析は完了したが、1位と2位の差が小さい",
    explanation:
      "勝率の差が戦略閾値未満のため購入は見送る。下記の印・参考候補は分析結果である。",
    tone: "info",
  },
  FEATURE_MISSING_SKIP: {
    headline: "分析は完了したが、データ欠損が多い",
    explanation:
      "特徴量の欠損率が高く ML 出力の信頼性が低いため購入は見送る。参考情報として印・候補を表示する。",
    tone: "caution",
  },
  EV_BELOW_THRESHOLD: {
    headline: "分析は完了したが、期待値が閾値未満",
    explanation:
      "レース全体の期待値が戦略閾値を下回るため購入は見送る。下記は参考候補である。",
    tone: "neutral",
  },
  WIN_EV_BELOW_THRESHOLD: {
    headline: "単勝の期待値が閾値未満",
    explanation: "単勝券種で優位性が確認できないため購入は見送る。",
    tone: "neutral",
  },
  ODDS_UNAVAILABLE: {
    headline: "オッズが取得できない",
    explanation: "オッズ情報がないため分析・購入判断を実行できない。",
    tone: "caution",
  },
  EMPTY_ENTRIES: {
    headline: "出馬情報がない",
    explanation: "出走馬データがないため分析を実行できない。",
    tone: "caution",
  },
  FALLBACK_CIRCUIT_OPEN: {
    headline: "代替経路が利用できない",
    explanation: "フォールバック異常が継続しているため予測を停止している。",
    tone: "caution",
  },
};

const DEFAULT_NO_BET_UI: NoBetReasonUiCopy = {
  headline: "戦略上、購入を見送る",
  explanation:
    "下記の印・参考候補があれば分析結果である。最終判断は利用者が行うこと。",
  tone: "neutral",
};

/** API `no_bet_reason_code` から見送り UI コピーを解決する */
export function resolveNoBetReasonUi(
  code: string | null | undefined,
): NoBetReasonUiCopy {
  if (!code) {
    return DEFAULT_NO_BET_UI;
  }
  if (code.endsWith("_EV_BELOW_THRESHOLD")) {
    return NO_BET_REASON_UI.EV_BELOW_THRESHOLD;
  }
  return NO_BET_REASON_UI[code] ?? DEFAULT_NO_BET_UI;
}

export function noBetReasonUiToneClass(tone: NoBetReasonUiTone): string {
  switch (tone) {
    case "caution":
      return "border-amber-300 bg-amber-50 text-amber-950 dark:border-amber-700 dark:bg-amber-950/40 dark:text-amber-100";
    case "info":
      return "border-sky-300 bg-sky-50 text-sky-950 dark:border-sky-700 dark:bg-sky-950/40 dark:text-sky-100";
    default:
      return "border-muted bg-muted/30 text-foreground";
  }
}
