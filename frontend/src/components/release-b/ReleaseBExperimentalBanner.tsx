"use client";

import { RELEASE_B_EXPERIMENTAL_LABELS } from "@/constants/release-b-experimental-labels";

/**
 * Release B experimental ラベル帯 (admin Dev UI 用).
 * 本番推奨・自信あり表現は使わない。
 */
export function ReleaseBExperimentalBanner() {
  const labels = RELEASE_B_EXPERIMENTAL_LABELS;
  return (
    <div
      role="note"
      aria-label="Release B experimental notice"
      className="text-foreground rounded-md border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm"
    >
      <p className="font-semibold">{labels.title}</p>
      <p className="text-muted-foreground mt-1">{labels.subtitle}</p>
      <p className="mt-2">{labels.disclaimer}</p>
      <p className="text-muted-foreground mt-1 text-xs">{labels.budgetNote}</p>
    </div>
  );
}
