"use client";

import type { InferencePathStep } from "@/lib/dev-inspection-types";
import { cn } from "@/lib/utils";

const STEP_CLASS: Record<string, string> = {
  ok: "border-emerald-400 bg-emerald-50",
  failed: "border-red-400 bg-red-50",
  skipped: "border-border bg-muted/30",
  fallback: "border-amber-400 bg-amber-50",
};

interface DevInferencePathPanelProps {
  steps: InferencePathStep[];
}

export function DevInferencePathPanel({ steps }: DevInferencePathPanelProps) {
  if (steps.length === 0) {
    return null;
  }

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-semibold">推論経路</h4>
      <ol className="space-y-2">
        {steps.map((step, index) => (
          <li
            key={step.step_id}
            className={cn(
              "rounded-md border-l-4 px-3 py-2 text-xs",
              STEP_CLASS[step.status] ?? "border-border",
            )}
          >
            <div className="flex items-center gap-2">
              <span className="text-muted-foreground font-mono">
                {index + 1}.
              </span>
              <span className="font-medium">{step.label}</span>
              <span className="text-muted-foreground">({step.status})</span>
            </div>
            {step.detail ? (
              <p className="text-muted-foreground mt-1">{step.detail}</p>
            ) : null}
          </li>
        ))}
      </ol>
    </div>
  );
}
