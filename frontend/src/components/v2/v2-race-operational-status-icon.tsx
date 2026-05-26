"use client";

import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import {
  formatRaceOperationalStatusTooltip,
  resolveRaceOperationalStatusDisplay,
} from "@/lib/race-operational-status-labels";
import type { RaceOperationalStatusItem } from "@/lib/types";
import { cn } from "@/lib/utils";

const toneClassName: Record<
  NonNullable<ReturnType<typeof resolveRaceOperationalStatusDisplay>>["tone"],
  string
> = {
  muted: "text-muted-foreground",
  info: "text-blue-700 dark:text-blue-300",
  success: "text-emerald-700 dark:text-emerald-300",
  warning: "text-amber-700 dark:text-amber-300",
  danger: "text-red-700 dark:text-red-300",
};

interface V2RaceOperationalStatusIconProps {
  status: RaceOperationalStatusItem | undefined;
}

export function V2RaceOperationalStatusIcon({
  status,
}: V2RaceOperationalStatusIconProps) {
  const display = resolveRaceOperationalStatusDisplay(status);
  if (!status || !display) {
    return (
      <span className="text-muted-foreground/40 inline-block w-6 text-center text-sm">
        —
      </span>
    );
  }

  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span
          className={cn(
            "inline-flex h-6 w-6 items-center justify-center rounded-full border text-xs font-semibold tabular-nums",
            toneClassName[display.tone],
          )}
          aria-label={display.label}
        >
          {display.symbol}
        </span>
      </TooltipTrigger>
      <TooltipContent side="left">
        {formatRaceOperationalStatusTooltip(status, display)}
      </TooltipContent>
    </Tooltip>
  );
}
