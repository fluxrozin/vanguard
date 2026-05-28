"use client";

import { useCallback, useMemo } from "react";

import { SortableTableHeader } from "@/components/v2/sortable-table-header";
import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { getBetTypeLabel } from "@/lib/bet-types";
import { useSortableTable } from "@/lib/sortable-table";
import { cn } from "@/lib/utils";
import {
  formatJpy,
  formatPercent,
  type BetTypeMetricsRow,
  WEEKLY_BET_TYPE_ORDER,
} from "@/lib/v2-weekly-performance";

function roiToneClass(roi: number): string {
  if (roi >= 1.0) {
    return "text-emerald-600";
  }
  if (roi >= 0.8) {
    return "text-amber-600";
  }
  return "text-red-600";
}

type BetTypeTableRow = {
  key: string;
  label: string;
  metrics: BetTypeMetricsRow | undefined;
};

interface V2BetTypeMetricsCardProps {
  metrics: Record<string, BetTypeMetricsRow>;
  /** Dev: 収支・投資額等の追加列 */
  showExpandedColumns?: boolean;
  className?: string;
  title?: string;
  description?: string;
}

export function V2BetTypeMetricsCard({
  metrics,
  showExpandedColumns = false,
  className,
  title = DASHBOARD_COPY.betTypeMetricsTitle,
  description,
}: V2BetTypeMetricsCardProps) {
  const tableRows = useMemo(
    (): BetTypeTableRow[] =>
      WEEKLY_BET_TYPE_ORDER.map((key) => ({
        key,
        label: getBetTypeLabel(key),
        metrics: metrics[key],
      })),
    [metrics],
  );

  const getValue = useCallback((row: BetTypeTableRow, sortKey: string) => {
    const m = row.metrics;
    if (!m || m.n_bets <= 0) {
      return null;
    }
    switch (sortKey) {
      case "n_bets":
        return m.n_bets;
      case "roi":
        return m.roi;
      case "hit_rate":
        return m.hit_rate;
      case "total_profit":
        return m.total_profit;
      case "total_bet":
        return m.total_bet;
      case "total_return":
        return m.total_return;
      default:
        return null;
    }
  }, []);

  const { sortedRows, sortKey, sortDirection, requestSort } = useSortableTable(
    tableRows,
    getValue,
  );

  const hasAnyBets = WEEKLY_BET_TYPE_ORDER.some(
    (key) => (metrics[key]?.n_bets ?? 0) > 0,
  );

  return (
    <Card variant="edge" className={cn(className)}>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <CardDescription>
          {description ??
            (showExpandedColumns
              ? DASHBOARD_COPY.betTypeMetricsExpandedHint
              : DASHBOARD_COPY.betTypeMetricsDefaultHint)}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {!hasAnyBets ? (
          <p className="text-muted-foreground text-sm">
            券種別集計がまだないか、当週は全券種 0 件である。
          </p>
        ) : null}
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left">
                <th className="pr-4 pb-2 font-medium">券種</th>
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
                  label={DASHBOARD_COPY.hitRate}
                  sortKey="hit_rate"
                  activeSortKey={sortKey}
                  sortDirection={sortDirection}
                  onSort={requestSort}
                />
                {showExpandedColumns ? (
                  <>
                    <SortableTableHeader
                      label={DASHBOARD_COPY.profit}
                      sortKey="total_profit"
                      activeSortKey={sortKey}
                      sortDirection={sortDirection}
                      onSort={requestSort}
                    />
                    <SortableTableHeader
                      label={DASHBOARD_COPY.stake}
                      sortKey="total_bet"
                      activeSortKey={sortKey}
                      sortDirection={sortDirection}
                      onSort={requestSort}
                    />
                    <SortableTableHeader
                      label={DASHBOARD_COPY.payout}
                      sortKey="total_return"
                      activeSortKey={sortKey}
                      sortDirection={sortDirection}
                      onSort={requestSort}
                      className="pr-0"
                    />
                  </>
                ) : null}
              </tr>
            </thead>
            <tbody>
              {sortedRows.map((row) => {
                const m = row.metrics;
                const nBets = m?.n_bets ?? 0;
                const hasMetrics = nBets > 0 && m != null;
                return (
                  <tr key={row.key} className="border-b last:border-0">
                    <td className="py-1.5 pr-4">{row.label}</td>
                    <td className="font-numeric py-1.5 pr-4 text-right tabular-nums">
                      {nBets}
                    </td>
                    <td
                      className={cn(
                        "font-numeric py-1.5 pr-4 text-right font-medium tabular-nums",
                        !hasMetrics
                          ? "text-muted-foreground"
                          : roiToneClass(m.roi),
                      )}
                    >
                      {hasMetrics ? formatPercent(m.roi) : "—"}
                    </td>
                    <td
                      className={cn(
                        "font-numeric py-1.5 pr-4 text-right tabular-nums",
                        !hasMetrics && "text-muted-foreground",
                      )}
                    >
                      {hasMetrics ? formatPercent(m.hit_rate) : "—"}
                    </td>
                    {showExpandedColumns ? (
                      <>
                        <td className="font-numeric py-1.5 pr-4 text-right tabular-nums">
                          {hasMetrics ? formatJpy(m.total_profit) : "—"}
                        </td>
                        <td className="font-numeric py-1.5 pr-4 text-right tabular-nums">
                          {hasMetrics ? formatJpy(m.total_bet) : "—"}
                        </td>
                        <td className="font-numeric py-1.5 text-right tabular-nums">
                          {hasMetrics ? formatJpy(m.total_return) : "—"}
                        </td>
                      </>
                    ) : null}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}
