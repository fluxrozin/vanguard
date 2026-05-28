"use client";

import { useCallback } from "react";

import { SortableTableHeader } from "@/components/v2/sortable-table-header";
import {
  DASHBOARD_COPY,
  PRODUCTION_OPS_LABEL,
} from "@/constants/dashboard-ui-labels";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  formatDrawdown,
  type PerformanceDashboardSnapshot,
  type PerformancePresetRow,
} from "@/lib/v2-performance-dashboard";
import { useSortableTable } from "@/lib/sortable-table";
import { formatPercent } from "@/lib/v2-weekly-performance";

interface V2PerformanceSummaryCardProps {
  snapshot: PerformanceDashboardSnapshot | null;
}

export function V2PerformanceSummaryCard({
  snapshot,
}: V2PerformanceSummaryCardProps) {
  if (!snapshot) {
    return null;
  }

  const period = snapshot.validationPeriod;
  const backtest = snapshot.backtestConditions;

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>{DASHBOARD_COPY.validationPeriodCardTitle}</CardTitle>
        <CardDescription>{DASHBOARD_COPY.forwardOps}</CardDescription>
      </CardHeader>
      <CardContent className="grid gap-4 text-sm md:grid-cols-2">
        <dl className="space-y-2">
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">
              {DASHBOARD_COPY.validationPeriodRange}
            </dt>
            <dd className="text-right font-medium">
              {period.start && period.end
                ? `${period.start} 〜 ${period.end}`
                : "—"}
            </dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">
              {DASHBOARD_COPY.validationWeekCount}
            </dt>
            <dd className="text-right font-medium">{period.nWeeks ?? "—"}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">
              {DASHBOARD_COPY.validationRaceCount}
            </dt>
            <dd className="text-right font-medium">{period.nRaces ?? "—"}</dd>
          </div>
          <div className="flex justify-between gap-4">
            <dt className="text-muted-foreground">
              {DASHBOARD_COPY.purchaseCount}
            </dt>
            <dd className="text-right font-medium">{period.nBets ?? "—"}</dd>
          </div>
        </dl>
        <dl className="space-y-2">
          <div>
            <dt className="text-muted-foreground">
              {DASHBOARD_COPY.dataSource}
            </dt>
            <dd className="mt-1 font-medium">{backtest.source ?? "—"}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">
              {DASHBOARD_COPY.conditions}
            </dt>
            <dd className="mt-1">{backtest.description ?? "—"}</dd>
          </div>
          {backtest.note ? (
            <p className="text-muted-foreground text-xs">{backtest.note}</p>
          ) : null}
        </dl>
      </CardContent>
    </Card>
  );
}

function PresetComparisonCell({
  primary,
  secondaryLine,
  uniformTwoLine,
  align = "right",
  className = "",
}: {
  primary: React.ReactNode;
  secondaryLine?: React.ReactNode;
  uniformTwoLine: boolean;
  align?: "left" | "right";
  className?: string;
}) {
  return (
    <td
      className={`py-2 pr-4 align-top ${align === "right" ? "text-right" : "text-left"} ${className}`}
    >
      <div className="min-h-5 leading-5">{primary}</div>
      {uniformTwoLine ? (
        <div
          className={`mt-0.5 min-h-4 text-xs leading-4 font-normal ${
            secondaryLine != null
              ? "text-muted-foreground"
              : "text-muted-foreground invisible"
          }`}
        >
          {secondaryLine ?? "\u00a0"}
        </div>
      ) : null}
    </td>
  );
}

function formatPresetAvailability(preset: PerformancePresetRow): string {
  return preset.available
    ? DASHBOARD_COPY.presetAvailable
    : (preset.reason ?? DASHBOARD_COPY.presetUnavailable);
}

function PresetComparisonRow({
  preset,
  forwardOps,
  uniformTwoLine,
}: {
  preset: PerformancePresetRow;
  forwardOps?: PerformancePresetRow;
  uniformTwoLine: boolean;
}) {
  const showForwardOps = preset.key === "standard" && forwardOps != null;

  const forwardOpsMetric = (
    formatter: (row: PerformancePresetRow) => React.ReactNode,
  ): React.ReactNode | undefined => {
    if (!showForwardOps) {
      return undefined;
    }
    if (!forwardOps.available) {
      return "—";
    }
    return formatter(forwardOps);
  };

  return (
    <tr className="border-b last:border-0">
      <PresetComparisonCell
        align="left"
        uniformTwoLine={uniformTwoLine}
        primary={preset.label}
        secondaryLine={
          showForwardOps ? (
            <span className="text-muted-foreground/80">
              {PRODUCTION_OPS_LABEL}
            </span>
          ) : undefined
        }
      />
      <PresetComparisonCell
        uniformTwoLine={uniformTwoLine}
        primary={formatPresetAvailability(preset)}
      />
      <PresetComparisonCell
        uniformTwoLine={uniformTwoLine}
        primary={
          preset.available && preset.roi != null
            ? formatPercent(preset.roi)
            : "—"
        }
        secondaryLine={forwardOpsMetric((row) =>
          row.roi != null ? formatPercent(row.roi) : "—",
        )}
      />
      <PresetComparisonCell
        uniformTwoLine={uniformTwoLine}
        primary={
          preset.available && preset.hitRate != null
            ? formatPercent(preset.hitRate)
            : "—"
        }
        secondaryLine={forwardOpsMetric((row) =>
          row.hitRate != null ? formatPercent(row.hitRate) : "—",
        )}
      />
      <PresetComparisonCell
        uniformTwoLine={uniformTwoLine}
        primary={preset.available ? formatDrawdown(preset.maxDrawdown) : "—"}
        secondaryLine={forwardOpsMetric((row) =>
          formatDrawdown(row.maxDrawdown),
        )}
      />
      <PresetComparisonCell
        className="pr-0"
        uniformTwoLine={uniformTwoLine}
        primary={
          preset.available && preset.monthlyPositiveRate != null
            ? formatPercent(preset.monthlyPositiveRate)
            : "—"
        }
        secondaryLine={forwardOpsMetric((row) =>
          row.monthlyPositiveRate != null
            ? formatPercent(row.monthlyPositiveRate)
            : "—",
        )}
      />
    </tr>
  );
}

export function V2PerformancePresetComparisonCard({
  snapshot,
  showExpandedMetrics = false,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
  showExpandedMetrics?: boolean;
}) {
  const presets = snapshot?.presets ?? [];
  const standardPreset = presets.find((preset) => preset.key === "standard");
  const forwardOps = standardPreset?.forwardOps;
  const uniformTwoLine = forwardOps != null;

  const getPresetSortValue = useCallback(
    (preset: PerformancePresetRow, sortKey: string) => {
      if (!preset.available) {
        return null;
      }
      switch (sortKey) {
        case "roi":
          return preset.roi ?? null;
        case "hitRate":
          return preset.hitRate ?? null;
        case "maxDrawdown":
          return preset.maxDrawdown ?? null;
        case "monthlyPositiveRate":
          return preset.monthlyPositiveRate ?? null;
        default:
          return null;
      }
    },
    [],
  );

  const { sortedRows, sortKey, sortDirection, requestSort } = useSortableTable(
    presets,
    getPresetSortValue,
  );

  if (!snapshot) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>{DASHBOARD_COPY.presetPerformanceTitle}</CardTitle>
        <CardDescription>{DASHBOARD_COPY.presetComparisonHint}</CardDescription>
      </CardHeader>
      <CardContent className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left">
              <th className="pr-4 pb-2 font-medium">プリセット</th>
              <th className="pr-4 pb-2 text-right font-medium">状態</th>
              <SortableTableHeader
                label={DASHBOARD_COPY.roi}
                sortKey="roi"
                activeSortKey={sortKey}
                sortDirection={sortDirection}
                onSort={requestSort}
              />
              <SortableTableHeader
                label={DASHBOARD_COPY.hitRate}
                sortKey="hitRate"
                activeSortKey={sortKey}
                sortDirection={sortDirection}
                onSort={requestSort}
              />
              <SortableTableHeader
                label={DASHBOARD_COPY.maxDd}
                sortKey="maxDrawdown"
                activeSortKey={sortKey}
                sortDirection={sortDirection}
                onSort={requestSort}
              />
              <SortableTableHeader
                label={DASHBOARD_COPY.monthlyWinRate}
                sortKey="monthlyPositiveRate"
                activeSortKey={sortKey}
                sortDirection={sortDirection}
                onSort={requestSort}
                className="pr-0"
              />
            </tr>
          </thead>
          <tbody>
            {sortedRows.map((preset) => (
              <PresetComparisonRow
                key={preset.key}
                preset={preset}
                forwardOps={preset.key === "standard" ? forwardOps : undefined}
                uniformTwoLine={uniformTwoLine}
              />
            ))}
          </tbody>
        </table>
        {showExpandedMetrics && forwardOps ? (
          <p className="text-muted-foreground mt-3 text-xs">
            {DASHBOARD_COPY.forwardOpsLiveLine}: 購入 {forwardOps.nBets ?? "—"}{" "}
            件 / {DASHBOARD_COPY.forwardOpsRaceLine} {forwardOps.nRaces ?? "—"}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
