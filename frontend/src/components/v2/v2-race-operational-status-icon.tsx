"use client";

import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import {
  formatRaceOperationalStatusTooltip,
  raceOperationalStatusToneClassName,
  resolveRaceOperationalStatusDisplay,
} from "@/lib/race-operational-status-labels";
import type { RaceOperationalStatusItem } from "@/lib/types";
import { cn } from "@/lib/utils";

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
            raceOperationalStatusToneClassName[display.tone],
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
