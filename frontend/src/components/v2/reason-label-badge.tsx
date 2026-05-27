"use client";

import { Badge } from "@/components/ui/badge";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { resolveNoBetReasonLabel } from "@/constants/no-bet-labels";
import { VG_STATE_BADGE } from "@/lib/vg-state-badge";
import { cn } from "@/lib/utils";

/**
 * Stage 3b §5.1: Vanguard 独自バリアントを整備する。
 *
 * - `no_bet`: 見送り理由 (default secondary 系)
 * - `evidence`: 採用根拠の強調 (success トークン)
 * - `warning`: 警告系の理由 (warning トークン)
 *
 * 互換性のため shadcn 既定 variant (`default` / `secondary` / `outline` / `destructive`) も
 * 引き続き受け付ける。
 */
export type ReasonLabelVariant =
  | "no_bet"
  | "evidence"
  | "warning"
  | "default"
  | "secondary"
  | "outline"
  | "destructive";

interface ReasonLabelBadgeProps {
  label: string;
  /** Tooltip 本文（next action 等） */
  hint?: string | null;
  /** API code があれば portfolio ラベル解決に利用 */
  code?: string | null;
  variant?: ReasonLabelVariant;
  className?: string;
}

const VARIANT_CLASS: Partial<Record<ReasonLabelVariant, string>> = {
  no_bet: "bg-neutral-100 text-neutral-700 border-neutral-200",
  evidence: VG_STATE_BADGE.success,
  warning: VG_STATE_BADGE.warning,
};

const SHADCN_VARIANTS = new Set([
  "default",
  "secondary",
  "outline",
  "destructive",
]);

export function ReasonLabelBadge({
  label,
  hint,
  code,
  variant = "no_bet",
  className,
}: ReasonLabelBadgeProps) {
  const displayLabel = code
    ? resolveNoBetReasonLabel(code)
    : label.trim() || "理由未設定";
  const tooltipText = hint?.trim() || displayLabel;

  const isShadcnVariant = SHADCN_VARIANTS.has(variant);
  const customClass = !isShadcnVariant ? VARIANT_CLASS[variant] : undefined;
  const shadcnVariant = isShadcnVariant
    ? (variant as "default" | "secondary" | "outline" | "destructive")
    : "outline";

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Badge
            variant={shadcnVariant}
            className={cn("cursor-default", customClass, className)}
          >
            {displayLabel}
          </Badge>
        </TooltipTrigger>
        <TooltipContent>{tooltipText}</TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
