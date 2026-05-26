"use client";

import { ChevronDown } from "lucide-react";
import { useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import {
  formatPredictionTimelineChip,
  formatPredictionTimelineMeta,
} from "@/lib/prediction-timeline-labels";
import type { PredictionSnapshotListItem } from "@/lib/types";
import { cn } from "@/lib/utils";

interface PredictionTimelinePanelProps {
  items: PredictionSnapshotListItem[];
  selectedVersion: string | null;
  onSelect: (predictionVersion: string | null) => void;
  disabled?: boolean;
}

function TimelineOptionLines({
  row,
  className,
}: {
  row: PredictionSnapshotListItem;
  className?: string;
}) {
  const meta = formatPredictionTimelineMeta(row);
  return (
    <div className={cn("min-w-0 flex-1 text-left", className)}>
      <p className="text-foreground text-xs leading-snug font-medium">
        {formatPredictionTimelineChip(row)}
      </p>
      {meta ? (
        <p className="text-muted-foreground mt-0.5 text-[11px] tabular-nums">
          {meta}
        </p>
      ) : null}
    </div>
  );
}

export function PredictionTimelinePanel({
  items,
  selectedVersion,
  onSelect,
  disabled = false,
}: PredictionTimelinePanelProps) {
  const [open, setOpen] = useState(false);

  const effectiveSelection =
    selectedVersion ?? items[0]?.prediction_version ?? null;

  const selectedRow = useMemo(
    () =>
      items.find((row) => row.prediction_version === effectiveSelection) ??
      items[0] ??
      null,
    [effectiveSelection, items],
  );

  if (items.length === 0 && selectedVersion == null) {
    return null;
  }

  const latestVersion = items[0]?.prediction_version ?? null;
  const onLatest =
    selectedVersion == null ||
    (latestVersion != null && effectiveSelection === latestVersion);

  const handleSelect = (predictionVersion: string): void => {
    if (predictionVersion === latestVersion) {
      onSelect(null);
    } else {
      onSelect(predictionVersion);
    }
    setOpen(false);
  };

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-muted-foreground text-xs font-medium">
          予測履歴
          {items.length > 0 ? `（${items.length} 件）` : ""}
        </p>
        {items.length > 1 && (
          <button
            type="button"
            className="text-muted-foreground hover:text-foreground text-xs underline-offset-2 hover:underline disabled:opacity-50"
            disabled={disabled || onLatest}
            onClick={() => onSelect(null)}
          >
            最新を表示
          </button>
        )}
      </div>

      {items.length > 1 && selectedRow ? (
        <Popover open={open} onOpenChange={setOpen}>
          <PopoverTrigger asChild>
            <Button
              type="button"
              variant="outline"
              disabled={disabled}
              className="h-auto w-full justify-between gap-2 px-3 py-2 text-left font-normal"
              aria-label="予測履歴を選択"
            >
              <TimelineOptionLines row={selectedRow} />
              <ChevronDown
                className={cn(
                  "text-muted-foreground size-4 shrink-0 transition-transform",
                  open && "rotate-180",
                )}
              />
            </Button>
          </PopoverTrigger>
          <PopoverContent
            align="start"
            className="max-h-72 w-[var(--radix-popover-trigger-width)] overflow-y-auto p-1"
          >
            <ul className="space-y-0.5" role="listbox" aria-label="予測履歴">
              {items.map((row) => {
                const isSelected =
                  row.prediction_version === effectiveSelection;
                return (
                  <li key={row.prediction_version}>
                    <button
                      type="button"
                      role="option"
                      aria-selected={isSelected}
                      disabled={disabled}
                      onClick={() => handleSelect(row.prediction_version)}
                      className={cn(
                        "hover:bg-muted/60 w-full rounded-md px-2 py-2 text-left transition-colors",
                        isSelected && "bg-primary/5 ring-primary/30 ring-1",
                        disabled && "cursor-not-allowed opacity-60",
                      )}
                    >
                      <TimelineOptionLines row={row} />
                    </button>
                  </li>
                );
              })}
            </ul>
          </PopoverContent>
        </Popover>
      ) : selectedRow ? (
        <div className="border-border bg-background rounded-md border px-3 py-2">
          <TimelineOptionLines row={selectedRow} />
        </div>
      ) : null}

      {selectedVersion != null &&
        !items.some((row) => row.prediction_version === selectedVersion) && (
          <div className="rounded-md border border-amber-300 bg-amber-50/80 px-3 py-2 text-left">
            <p className="text-xs font-medium text-amber-900">
              選択中の履歴は一覧にない（表示のみ）
            </p>
          </div>
        )}
    </div>
  );
}
