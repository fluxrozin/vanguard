"use client";

import { ReasonLabelBadge } from "@/components/v2/reason-label-badge";
import {
  noBetReasonUiToneClass,
  resolveNoBetReasonUi,
} from "@/constants/no-bet-reason-ui";
import { resolveEffectiveNoBetReasonCode } from "@/lib/resolve-effective-no-bet-reason";
import type {
  LatestPredictionResponse,
  PortfolioBudgetSnapshot,
} from "@/lib/types";
import { cn } from "@/lib/utils";

interface NoBetReasonPanelProps {
  prediction: LatestPredictionResponse;
  /** portfolio/budget。週次ガードレール適用後の購入停止判定に使う */
  portfolioBudget?: PortfolioBudgetSnapshot | null;
  className?: string;
}

/** 見送り理由 — ラベル → 見出し → 説明の順で表示する */
export function NoBetReasonPanel({
  prediction,
  portfolioBudget = null,
  className,
}: NoBetReasonPanelProps) {
  const effectiveCode = resolveEffectiveNoBetReasonCode(
    prediction.no_bet_reason_code,
    portfolioBudget,
  );
  const ui = resolveNoBetReasonUi(effectiveCode);

  return (
    <div
      className={cn(
        "space-y-2 rounded-md border p-3",
        noBetReasonUiToneClass(ui.tone),
        className,
      )}
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs font-medium opacity-80">見送り理由</span>
        <ReasonLabelBadge label="" code={effectiveCode} variant="outline" />
      </div>
      <p className="text-sm font-semibold">{ui.headline}</p>
      <p className="text-xs leading-relaxed">{ui.explanation}</p>
    </div>
  );
}
