import type { PortfolioMutationPreviewResponse } from "./types";

type AdoptionGate = PortfolioMutationPreviewResponse["adoption_gate"];

export type OperationSafetyLevel = "ok" | "caution" | "unknown";

export type OperationSafetySummary = {
  level: OperationSafetyLevel;
  title: string;
  detail: string;
};

export type AvgBetEstimateSummary = {
  hasData: boolean;
  beforeLabel: string;
  afterLabel: string;
  detail: string;
};

function formatYenAmount(value: number): string {
  return `${Math.round(value).toLocaleString("ja-JP")} 円`;
}

export function summarizeAvgBetEstimate(
  before: number | null | undefined,
  after: number | null | undefined,
): AvgBetEstimateSummary {
  if (before == null || after == null) {
    return {
      hasData: false,
      beforeLabel: "—",
      afterLabel: "—",
      detail:
        "直近 4 週の PRO 運用実績が十分でないため、変更後の 1 レース平均購入額は試算できない。",
    };
  }

  const delta = after - before;
  const deltaText =
    delta === 0
      ? "（変化なし）"
      : `（${delta > 0 ? "+" : ""}${formatYenAmount(delta)}）`;

  return {
    hasData: true,
    beforeLabel: formatYenAmount(before),
    afterLabel: formatYenAmount(after),
    detail: `直近 4 週の実績をもとに、新しい設定での 1 レース平均購入額の目安 ${deltaText}`,
  };
}

export function summarizeOperationSafety(
  gate: AdoptionGate,
  maxBetDeltaJpy: number,
): OperationSafetySummary {
  if (gate.within_adoption_gate == null && gate.current_max_drawdown == null) {
    return {
      level: "unknown",
      title: "週次実績が不足しており、運用基準との照合ができない",
      detail:
        "上限変更の内容は上記で確認できる。確定前に運用責任者へ相談することを推奨する。",
    };
  }

  const headroom = gate.dd_headroom_jpy;
  const tighteningHeadroom = headroom != null && headroom < 0;
  const increasingLimit = maxBetDeltaJpy > 0;

  if (gate.within_adoption_gate === false) {
    if (tighteningHeadroom && increasingLimit) {
      return {
        level: "caution",
        title: "上限を上げると、許容できる損失の余裕がさらに不足する見込み",
        detail: `参考試算では、余裕が約 ${formatYenAmount(Math.abs(headroom))} 不足する可能性がある。`,
      };
    }
    return {
      level: "caution",
      title: "現在の週次チェック基準を満たしていない",
      detail:
        "この状態での設定変更は慎重に行うこと。必要なら運用責任者と相談してから確定する。",
    };
  }

  if (increasingLimit && tighteningHeadroom && headroom != null) {
    return {
      level: "caution",
      title: "変更は可能だが、運用上の余裕は限定的",
      detail: `参考試算では、余裕が約 ${formatYenAmount(Math.abs(headroom))} 不足する可能性がある。`,
    };
  }

  if (increasingLimit && headroom != null && headroom < 30_000) {
    return {
      level: "caution",
      title: "上限増加は小さいが、運用上の余裕は大きくない",
      detail: "変更後も週次モニタリングを継続すること。",
    };
  }

  return {
    level: "ok",
    title: "現時点の運用基準の範囲内と判断できる",
    detail: "確定後も週次モニタリングは継続すること。",
  };
}

export function summarizeMaxBetChange(
  preview: PortfolioMutationPreviewResponse,
): { title: string; body: string } {
  const delta = preview.max_bet_per_race_delta_jpy;
  const before = formatYenAmount(preview.max_bet_per_race_before_jpy);
  const after = formatYenAmount(preview.max_bet_per_race_after_jpy);

  if (delta === 0) {
    return {
      title: "1 レースあたりの購入上限",
      body: `${after}（変更なし）`,
    };
  }

  const pct = preview.max_bet_per_race_delta_pct > 0 ? "+" : "";
  const pctText = `${pct}${preview.max_bet_per_race_delta_pct.toFixed(1)}%`;

  return {
    title: "1 レースあたりの購入上限",
    body: `${before} → ${after}（${delta > 0 ? "+" : ""}${formatYenAmount(delta)} / ${pctText}）`,
  };
}
