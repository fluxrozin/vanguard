"use client";

import { Badge } from "@/components/ui/badge";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { resolvePortfolioNoBetReasonLabel } from "@/constants/no-bet-labels";
import { cn } from "@/lib/utils";

interface ReasonLabelBadgeProps {
  label: string;
  /** Tooltip 本文（next action 等） */
  hint?: string | null;
  /** API code があれば portfolio ラベル解決に利用 */
  code?: string | null;
  variant?: "default" | "secondary" | "outline" | "destructive";
  className?: string;
}

export function ReasonLabelBadge({
  label,
  hint,
  code,
  variant = "secondary",
  className,
}: ReasonLabelBadgeProps) {
  const displayLabel =
    label.trim() ||
    (code ? resolvePortfolioNoBetReasonLabel(code) : "理由未設定");
  const tooltipText = hint?.trim() || displayLabel;

  return (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Badge variant={variant} className={cn("cursor-default", className)}>
            {displayLabel}
          </Badge>
        </TooltipTrigger>
        <TooltipContent>{tooltipText}</TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
