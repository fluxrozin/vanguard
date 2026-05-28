"use client";

import { useCallback } from "react";

import { SortableTableHeader } from "@/components/v2/sortable-table-header";
import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type {
  RollingStability,
  WeeklyRollingHistoryCards,
  WeeklyRollingHistoryRow,
} from "@/lib/api-client";
import { useSortableTable } from "@/lib/sortable-table";
import { cn } from "@/lib/utils";

function formatDiff(value: number | null | undefined): string {
  if (value == null) {
    return "—";
  }
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toFixed(4)}`;
}

function diffToneClass(value: number | null | undefined): string {
  if (value == null || value === 0) {
    return "text-muted-foreground";
  }
  return value > 0 ? "text-emerald-600" : "text-red-600";
}

interface V2RollingStabilityCardProps {
  stability: RollingStability | null;
  cards: WeeklyRollingHistoryCards | null;
  rows: WeeklyRollingHistoryRow[];
  className?: string;
}

export function V2RollingStabilityCard({
  stability,
  cards,
  rows,
  className,
}: V2RollingStabilityCardProps) {
  const isWarn = stability?.rolling_8w_warn === true;

  const getValue = useCallback(
    (row: WeeklyRollingHistoryRow, sortKey: string) => {
      switch (sortKey) {
        case "n_bets":
          return row.n_bets;
        case "roi":
          return row.roi_proxy_corrected;
        case "max_drawdown":
          return row.max_drawdown;
        default:
          return null;
      }
    },
    [],
  );

  const { sortedRows, sortKey, sortDirection, requestSort } = useSortableTable(
    rows,
    getValue,
  );

  if (!stability && rows.length === 0) {
    return (
      <Card variant="edge" className={className}>
        <CardHeader>
          <CardTitle>{DASHBOARD_COPY.rollingStabilityTitle}</CardTitle>
          <CardDescription>
            {DASHBOARD_COPY.rollingStabilityEmptyHint}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground text-sm">
            {DASHBOARD_COPY.rollingStabilityPending}
          </p>
        </CardContent>
      </Card>
    );
  }

  if (stability != null && !stability.rolling_8w_available) {
    return (
      <Card variant="edge" className={className}>
        <CardHeader>
          <CardTitle>{DASHBOARD_COPY.rollingStabilityTitle}</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground text-sm">
            有効データが 3 件未満のため算出不可
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card
      variant="edge"
      className={cn(isWarn && "border-amber-500", className)}
    >
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          {DASHBOARD_COPY.rollingStabilityTitle}
          {isWarn ? (
            <span className="rounded bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800">
              警告
            </span>
          ) : null}
        </CardTitle>
        <CardDescription>
          {DASHBOARD_COPY.rollingStabilityDetailHint}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-1 gap-3 text-sm md:grid-cols-3">
          <div className="rounded border p-3">
            <p className="text-muted-foreground">{DASHBOARD_COPY.sharpe8w}</p>
            <p className="font-numeric text-lg font-semibold tabular-nums">
              {cards?.rolling_8w_sharpe?.toFixed(4) ??
                stability?.rolling_8w_sharpe?.toFixed(4) ??
                "—"}
            </p>
            <p
              className={cn(
                "text-xs",
                diffToneClass(cards?.rolling_8w_sharpe_diff_prev),
              )}
            >
              前回比(8週窓): {formatDiff(cards?.rolling_8w_sharpe_diff_prev)}
            </p>
          </div>
          <div className="rounded border p-3">
            <p className="text-muted-foreground">{DASHBOARD_COPY.meanRoi8w}</p>
            <p className="font-numeric text-lg font-semibold tabular-nums">
              {cards?.rolling_8w_mean_roi?.toFixed(4) ??
                stability?.rolling_8w_mean_roi?.toFixed(4) ??
                "—"}
            </p>
            <p
              className={cn(
                "text-xs",
                diffToneClass(cards?.rolling_8w_mean_roi_diff_prev),
              )}
            >
              前回比(8週窓): {formatDiff(cards?.rolling_8w_mean_roi_diff_prev)}
            </p>
          </div>
          <div className="rounded border p-3">
            <p className="text-muted-foreground">{DASHBOARD_COPY.weeklyRoi}</p>
            <p className="font-numeric text-lg font-semibold tabular-nums">
              {cards?.latest_week_roi?.toFixed(4) ?? "—"}
            </p>
            <p
              className={cn(
                "text-xs",
                diffToneClass(cards?.latest_week_roi_diff_prev),
              )}
            >
              前週比(単体): {formatDiff(cards?.latest_week_roi_diff_prev)}
            </p>
          </div>
        </div>
        {isWarn && stability?.rolling_8w_warn_reasons ? (
          <div className="rounded bg-amber-50 p-2 text-xs text-amber-800">
            {stability.rolling_8w_warn_reasons.map((reason) => (
              <p key={reason}>{reason}</p>
            ))}
          </div>
        ) : null}
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left">
                <th className="pr-4 pb-2 font-medium">週</th>
                <SortableTableHeader
                  label={DASHBOARD_COPY.sampleCount}
                  sortKey="n_bets"
                  activeSortKey={sortKey}
                  sortDirection={sortDirection}
                  onSort={requestSort}
                />
                <SortableTableHeader
                  label={DASHBOARD_COPY.roi}
                  sortKey="roi"
                  activeSortKey={sortKey}
                  sortDirection={sortDirection}
                  onSort={requestSort}
                />
                <SortableTableHeader
                  label={DASHBOARD_COPY.maxDrawdown}
                  sortKey="max_drawdown"
                  activeSortKey={sortKey}
                  sortDirection={sortDirection}
                  onSort={requestSort}
                  className="pr-0"
                />
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 ? (
                <tr>
                  <td
                    className="text-muted-foreground py-2 text-sm"
                    colSpan={4}
                  >
                    {DASHBOARD_COPY.rollingStabilityNo8Weeks}
                  </td>
                </tr>
              ) : (
                sortedRows.map((row, index) => (
                  <tr
                    key={`${row.week_label ?? "unknown"}-${index}`}
                    className="border-b last:border-0"
                  >
                    <td className="font-numeric py-1.5 pr-4 tabular-nums">
                      {row.week_label ?? "—"}
                    </td>
                    <td className="font-numeric py-1.5 pr-4 text-right tabular-nums">
                      {row.n_bets}
                    </td>
                    <td className="font-numeric py-1.5 pr-4 text-right tabular-nums">
                      {row.roi_proxy_corrected.toFixed(4)}
                    </td>
                    <td className="font-numeric py-1.5 text-right tabular-nums">
                      {row.max_drawdown.toFixed(4)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}
