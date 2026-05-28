import { AlertCircle, Pause, Play } from "lucide-react";

import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import { Badge } from "@/components/ui/badge";
import { VG_STATE_BADGE } from "@/lib/vg-state-badge";
import { cn } from "@/lib/utils";
import {
  resolveShrinkPhaseLabel,
  type ShrinkPhaseInput,
} from "@/lib/v2-shrink";

type ShrinkPhase = "normal" | "shrink" | "halt";

interface ShrinkPhaseIndicatorProps {
  input: ShrinkPhaseInput;
  className?: string;
}

function deriveShrinkPhase(
  input: ShrinkPhaseInput,
  label: string,
): ShrinkPhase {
  if (label.includes("停止") || input.guardrailTriggered) {
    return "halt";
  }
  if (label.includes("縮退") || label.includes("ガードレール")) {
    return "shrink";
  }
  return "normal";
}

const PHASE_CLASS: Record<ShrinkPhase, string> = {
  normal: VG_STATE_BADGE.success,
  shrink: VG_STATE_BADGE.warning,
  halt: VG_STATE_BADGE.destructive,
};

const PHASE_ICON: Record<ShrinkPhase, typeof Pause> = {
  normal: Play,
  shrink: Pause,
  halt: AlertCircle,
};

/**
 * 運用フェーズ表示（縮退・停止・通常。§9.3）。
 *
 * フェーズ名は `resolveShrinkPhaseLabel` から導出する。色は phase に応じて
 * success / warning / destructive トークンを当てる。**乗数等の数値は表示しない**
 * (§9.3 規律)。色のみで状態を伝えないため、必ずフェーズ名ラベル + 左添えアイコン
 * との併用とする。
 */
export function ShrinkPhaseIndicator({
  input,
  className,
}: ShrinkPhaseIndicatorProps) {
  const label = resolveShrinkPhaseLabel(input);
  const phase = deriveShrinkPhase(input, label);
  const Icon = PHASE_ICON[phase];

  return (
    <Badge
      variant="outline"
      aria-label={DASHBOARD_COPY.operationPhaseAriaLabel}
      data-phase={phase}
      className={cn(
        "inline-flex items-center gap-1.5 font-medium",
        PHASE_CLASS[phase],
        className,
      )}
    >
      <Icon className="size-3.5" aria-hidden="true" />
      <span>{label}</span>
    </Badge>
  );
}
