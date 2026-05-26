"use client";

import { cn } from "@/lib/utils";
import {
  formatPredictionTimelineChip,
  formatPredictionTimelineMeta,
} from "@/lib/prediction-timeline-labels";
import type { PredictionSnapshotListItem } from "@/lib/types";

interface PredictionTimelinePanelProps {
  items: PredictionSnapshotListItem[];
  selectedVersion: string | null;
  onSelect: (predictionVersion: string | null) => void;
  disabled?: boolean;
}

export function PredictionTimelinePanel({
  items,
  selectedVersion,
  onSelect,
  disabled = false,
}: PredictionTimelinePanelProps) {
  if (items.length === 0 && selectedVersion == null) {
    return null;
  }

  const effectiveSelection =
    selectedVersion ?? items[0]?.prediction_version ?? null;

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
            disabled={
              disabled || effectiveSelection === items[0]?.prediction_version
            }
            onClick={() => onSelect(null)}
          >
            最新を表示
          </button>
        )}
      </div>

      <div className="-mx-1 flex gap-2 overflow-x-auto px-1 pb-1 lg:flex-col lg:overflow-visible lg:pb-0">
        {items.map((row) => {
          const isSelected = row.prediction_version === effectiveSelection;
          const meta = formatPredictionTimelineMeta(row);
          return (
            <button
              key={row.prediction_version}
              type="button"
              disabled={disabled}
              onClick={() => onSelect(row.prediction_version)}
              className={cn(
                "min-w-[14rem] shrink-0 rounded-md border px-3 py-2 text-left transition-colors lg:min-w-0 lg:shrink",
                isSelected
                  ? "border-primary bg-primary/5 ring-primary/30 ring-1"
                  : "border-border bg-background hover:bg-muted/40",
                disabled && "cursor-not-allowed opacity-60",
              )}
            >
              <p className="text-foreground text-xs leading-snug font-medium">
                {formatPredictionTimelineChip(row)}
              </p>
              {meta ? (
                <p className="text-muted-foreground mt-0.5 text-[11px] tabular-nums">
                  {meta}
                </p>
              ) : null}
            </button>
          );
        })}
        {selectedVersion != null &&
          !items.some((row) => row.prediction_version === selectedVersion) && (
            <div className="min-w-[14rem] shrink-0 rounded-md border border-amber-300 bg-amber-50/80 px-3 py-2 text-left lg:min-w-0">
              <p className="text-xs font-medium text-amber-900">
                選択中の履歴は一覧にない（表示のみ）
              </p>
            </div>
          )}
      </div>
    </div>
  );
}
