"use client";

import { resolveUnanalyzableCopy } from "@/constants/unanalyzable-prediction-ui";
import { cn } from "@/lib/utils";

interface UnanalyzablePredictionPanelProps {
  reasonCode?: string | null;
  className?: string;
}

/** 新馬・欠損・購入停止など、星判断の材料を出せないときの説明 */
export function UnanalyzablePredictionPanel({
  reasonCode,
  className,
}: UnanalyzablePredictionPanelProps) {
  const copy = resolveUnanalyzableCopy(reasonCode);

  return (
    <div
      className={cn(
        "space-y-1 rounded-md border border-amber-300 bg-amber-50 p-3 text-amber-950 dark:bg-amber-950/40 dark:text-amber-100",
        className,
      )}
    >
      <p className="text-sm font-semibold">{copy.headline}</p>
      <p className="text-xs leading-relaxed">{copy.explanation}</p>
    </div>
  );
}
