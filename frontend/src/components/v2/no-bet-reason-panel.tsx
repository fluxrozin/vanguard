"use client";

import { ReasonLabelBadge } from "@/components/v2/reason-label-badge";
import {
  noBetReasonUiToneClass,
  resolveNoBetReasonUi,
} from "@/constants/no-bet-reason-ui";
import type { LatestPredictionResponse } from "@/lib/types";
import { cn } from "@/lib/utils";

interface NoBetReasonPanelProps {
  prediction: LatestPredictionResponse;
  className?: string;
}

/** 見送り理由 — 理由コード → 見出し → 説明の順で表示する */
export function NoBetReasonPanel({
  prediction,
  className,
}: NoBetReasonPanelProps) {
  const ui = resolveNoBetReasonUi(prediction.no_bet_reason_code);

  return (
    <div
      className={cn(
        "space-y-2 rounded-md border p-3",
        noBetReasonUiToneClass(ui.tone),
        className,
      )}
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs font-medium opacity-80">理由コード</span>
        <ReasonLabelBadge
          label=""
          code={prediction.no_bet_reason_code}
          variant="outline"
        />
      </div>
      <p className="text-sm font-semibold">{ui.headline}</p>
      <p className="text-xs leading-relaxed">{ui.explanation}</p>
    </div>
  );
}
