"use client";

import { useEffect, useMemo, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { DevRaceSummaryItem } from "@/lib/dev-inspection-types";
import { fetchDevRaceSummaries } from "@/lib/dev-api-client";

export type DevRaceListFilter =
  | "all"
  | "fallback"
  | "no_bet"
  | "ml_failed"
  | "auto";

interface DevRaceListFiltersProps {
  dateStr: string;
  filter: DevRaceListFilter;
  onFilterChange: (filter: DevRaceListFilter) => void;
  onSummariesLoaded?: (items: DevRaceSummaryItem[]) => void;
}

export function DevRaceListFilters({
  dateStr,
  filter,
  onFilterChange,
  onSummariesLoaded,
}: DevRaceListFiltersProps) {
  const [items, setItems] = useState<DevRaceSummaryItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    void fetchDevRaceSummaries(dateStr)
      .then((res) => {
        if (!cancelled) {
          setItems(res.items);
          onSummariesLoaded?.(res.items);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setItems([]);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [dateStr, onSummariesLoaded]);

  const counts = useMemo(() => {
    return {
      fallback: items.filter((i) => i.fallback_used).length,
      no_bet: items.filter((i) => i.decision === "NO_BET").length,
      ml_failed: items.filter((i) => i.realtime_ml_failure_code).length,
      auto: items.filter((i) => i.prediction_source === "auto").length,
    };
  }, [items]);

  const chips: Array<{ id: DevRaceListFilter; label: string; count?: number }> =
    [
      { id: "all", label: "すべて" },
      { id: "fallback", label: "フォールバック", count: counts.fallback },
      { id: "no_bet", label: "NO_BET", count: counts.no_bet },
      { id: "ml_failed", label: "ML 失敗", count: counts.ml_failed },
      { id: "auto", label: "自動予測", count: counts.auto },
    ];

  return (
    <div className="flex flex-wrap items-center gap-2 px-4 md:px-0">
      <span className="text-muted-foreground text-xs">Dev フィルタ</span>
      {chips.map((chip) => (
        <Button
          key={chip.id}
          type="button"
          size="sm"
          variant={filter === chip.id ? "default" : "outline"}
          className="h-7 gap-1"
          disabled={loading}
          onClick={() => onFilterChange(chip.id)}
        >
          {chip.label}
          {chip.count != null && chip.count > 0 ? (
            <Badge variant="secondary" className="h-4 px-1 text-[10px]">
              {chip.count}
            </Badge>
          ) : null}
        </Button>
      ))}
    </div>
  );
}

export function matchesDevRaceFilter(
  raceId: string,
  filter: DevRaceListFilter,
  summaries: DevRaceSummaryItem[],
): boolean {
  if (filter === "all") {
    return true;
  }
  const row = summaries.find((i) => i.race_id === raceId);
  if (!row?.has_prediction) {
    return filter === "no_bet";
  }
  switch (filter) {
    case "fallback":
      return row.fallback_used === true;
    case "no_bet":
      return row.decision === "NO_BET";
    case "ml_failed":
      return Boolean(row.realtime_ml_failure_code);
    case "auto":
      return row.prediction_source === "auto";
    default:
      return true;
  }
}
