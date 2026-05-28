"use client";

import { Fragment, useCallback, useMemo, useState } from "react";

import {
  CumulativeEquityRecharts,
  MonthlyProfitRecharts,
} from "@/components/v2/performance-equity-charts";
import { SortableTableHeader } from "@/components/v2/sortable-table-header";
import {
  CONDITION_DIMENSION_ORDER,
  DASHBOARD_COPY,
  resolveConditionDimensionLabel,
} from "@/constants/dashboard-ui-labels";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type {
  PerformanceCalibrationBinRow,
  PerformanceConditionalSliceRow,
  PerformanceDashboardSnapshot,
  PerformanceForwardOpsCharts,
  PerformanceModelAggregate,
  PerformanceModelWindowRow,
} from "@/lib/v2-performance-dashboard";
import { getBetTypeLabel } from "@/lib/bet-types";
import { sortRowsByNumber, useSortableTable } from "@/lib/sortable-table";
import { formatPercent } from "@/lib/v2-weekly-performance";

function formatAuc(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return value.toFixed(3);
}

function formatFloat(value: number | null | undefined, digits = 4): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return value.toFixed(digits);
}

function ModelWindowsTable({
  windows,
  aggregate,
}: {
  windows: PerformanceModelWindowRow[];
  aggregate: PerformanceModelAggregate | null;
}) {
  const getValue = useCallback(
    (row: PerformanceModelWindowRow, sortKey: string) => {
      switch (sortKey) {
        case "nRows":
          return row.nRows;
        case "winAuc":
          return row.winAuc;
        case "showAuc":
          return row.showAuc;
        case "logLoss":
          return row.logLoss;
        case "brierScore":
          return row.brierScore;
        default:
          return null;
      }
    },
    [],
  );

  const { sortedRows, sortKey, sortDirection, requestSort } = useSortableTable(
    windows,
    getValue,
  );

  return (
    <table className="w-full min-w-[480px] text-left">
      <thead>
        <tr className="border-b">
          <th className="py-2 pr-4 font-medium">
            {DASHBOARD_COPY.windowColumn}
          </th>
          <SortableTableHeader
            label={DASHBOARD_COPY.rowCount}
            sortKey="nRows"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            align="left"
          />
          <SortableTableHeader
            label={DASHBOARD_COPY.modelWinDiscrimination}
            sortKey="winAuc"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            align="left"
          />
          <SortableTableHeader
            label={DASHBOARD_COPY.modelShowDiscrimination}
            sortKey="showAuc"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            align="left"
          />
          <SortableTableHeader
            label={DASHBOARD_COPY.logLoss}
            sortKey="logLoss"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            align="left"
          />
          <SortableTableHeader
            label={DASHBOARD_COPY.brierScore}
            sortKey="brierScore"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            align="left"
            className="pr-0"
          />
        </tr>
      </thead>
      <tbody>
        {sortedRows.map((row) => (
          <tr key={row.window} className="border-b last:border-0">
            <td className="py-2 pr-4">{row.window}</td>
            <td className="py-2 pr-4 tabular-nums">{row.nRows ?? "—"}</td>
            <td className="py-2 pr-4 font-mono tabular-nums">
              {formatAuc(row.winAuc)}
            </td>
            <td className="py-2 pr-4 font-mono tabular-nums">
              {formatAuc(row.showAuc)}
            </td>
            <td className="py-2 pr-4 font-mono tabular-nums">
              {formatFloat(row.logLoss)}
            </td>
            <td className="py-2 font-mono tabular-nums">
              {formatFloat(row.brierScore)}
            </td>
          </tr>
        ))}
        {aggregate ? (
          <tr className="bg-muted/40 font-medium">
            <td className="py-2 pr-4">{DASHBOARD_COPY.totalRow}</td>
            <td className="py-2 pr-4 tabular-nums">{aggregate.nRows ?? "—"}</td>
            <td className="py-2 pr-4 font-mono tabular-nums">
              {formatAuc(aggregate.winAuc)}
            </td>
            <td className="py-2 pr-4 font-mono tabular-nums">
              {formatAuc(aggregate.showAuc)}
            </td>
            <td className="py-2 pr-4 font-mono tabular-nums">
              {formatFloat(aggregate.logLoss)}
            </td>
            <td className="py-2 font-mono tabular-nums">
              {formatFloat(aggregate.brierScore)}
            </td>
          </tr>
        ) : null}
      </tbody>
    </table>
  );
}

function CalibrationBinsTable({
  rows,
}: {
  rows: PerformanceCalibrationBinRow[];
}) {
  const getValue = useCallback(
    (row: PerformanceCalibrationBinRow, sortKey: string) => {
      switch (sortKey) {
        case "bin":
          return row.bin;
        case "meanPred":
          return row.meanPred;
        case "actualRate":
          return row.actualRate;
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

  return (
    <table className="w-full min-w-[360px] text-left text-sm">
      <thead>
        <tr className="border-b">
          <th className="py-2 pr-4 font-medium">窓</th>
          <SortableTableHeader
            label={DASHBOARD_COPY.calibrationBin}
            sortKey="bin"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            align="left"
          />
          <SortableTableHeader
            label={DASHBOARD_COPY.calibrationMeanPred}
            sortKey="meanPred"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            align="left"
          />
          <SortableTableHeader
            label={DASHBOARD_COPY.calibrationActualWin}
            sortKey="actualRate"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            align="left"
            className="pr-0"
          />
        </tr>
      </thead>
      <tbody>
        {sortedRows.map((row) => (
          <tr
            key={`${row.window}-${row.bin}`}
            className="border-b last:border-0"
          >
            <td className="py-2 pr-4">{row.window}</td>
            <td className="py-2 pr-4 tabular-nums">{row.bin}</td>
            <td className="py-2 pr-4 font-mono tabular-nums">
              {formatFloat(row.meanPred, 3)}
            </td>
            <td className="py-2 font-mono tabular-nums">
              {formatFloat(row.actualRate, 3)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function resolveConditionalBucketLabel(
  dimension: string,
  bucket: string,
): string {
  if (dimension === "bet_type") {
    return getBetTypeLabel(bucket);
  }
  return bucket;
}

function ConditionalSliceTable({
  rows,
  showExpandedMetrics,
}: {
  rows: PerformanceConditionalSliceRow[];
  showExpandedMetrics: boolean;
}) {
  const [sortKey, setSortKey] = useState<string | null>("nBets");
  const [sortDirection, setSortDirection] = useState<"asc" | "desc">("desc");

  const requestSort = useCallback((key: string) => {
    setSortKey((currentKey) => {
      if (currentKey === key) {
        setSortDirection((direction) => (direction === "asc" ? "desc" : "asc"));
        return currentKey;
      }
      setSortDirection("desc");
      return key;
    });
  }, []);

  const getValue = useCallback(
    (row: PerformanceConditionalSliceRow, key: string) => {
      switch (key) {
        case "nBets":
          return row.nBets;
        case "roi":
          return row.roi;
        case "hitRate":
          return row.hitRate;
        default:
          return null;
      }
    },
    [],
  );

  const groupedRows = useMemo(() => {
    const byDimension = new Map<string, PerformanceConditionalSliceRow[]>();
    for (const row of rows) {
      const bucket = byDimension.get(row.dimension) ?? [];
      bucket.push(row);
      byDimension.set(row.dimension, bucket);
    }

    const groups: {
      dimension: string;
      label: string;
      rows: PerformanceConditionalSliceRow[];
    }[] = [];
    for (const dimension of CONDITION_DIMENSION_ORDER) {
      const dimensionRows = byDimension.get(dimension);
      if (!dimensionRows?.length) {
        continue;
      }
      const sorted =
        sortKey != null
          ? sortRowsByNumber(dimensionRows, sortDirection, (row) =>
              getValue(row, sortKey),
            )
          : dimensionRows;
      groups.push({
        dimension,
        label: resolveConditionDimensionLabel(dimension),
        rows: sorted,
      });
    }

    for (const [dimension, dimensionRows] of byDimension.entries()) {
      if (
        CONDITION_DIMENSION_ORDER.includes(
          dimension as (typeof CONDITION_DIMENSION_ORDER)[number],
        )
      ) {
        continue;
      }
      const sorted =
        sortKey != null
          ? sortRowsByNumber(dimensionRows, sortDirection, (row) =>
              getValue(row, sortKey),
            )
          : dimensionRows;
      groups.push({
        dimension,
        label: resolveConditionDimensionLabel(dimension),
        rows: sorted,
      });
    }

    return groups;
  }, [rows, sortKey, sortDirection, getValue]);

  const columnCount = showExpandedMetrics ? 4 : 3;

  return (
    <table className="w-full min-w-[480px] text-left">
      <thead>
        <tr className="border-b">
          <th className="py-2 pr-4 font-medium">区分</th>
          <SortableTableHeader
            label={DASHBOARD_COPY.sampleCount}
            sortKey="nBets"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            align="left"
          />
          {showExpandedMetrics ? (
            <>
              <SortableTableHeader
                label={DASHBOARD_COPY.roi}
                sortKey="roi"
                activeSortKey={sortKey}
                sortDirection={sortDirection}
                onSort={requestSort}
                align="left"
              />
              <SortableTableHeader
                label={DASHBOARD_COPY.hitRate}
                sortKey="hitRate"
                activeSortKey={sortKey}
                sortDirection={sortDirection}
                onSort={requestSort}
                align="left"
                className="pr-0"
              />
            </>
          ) : (
            <th className="py-2 font-medium">サンプル</th>
          )}
        </tr>
      </thead>
      <tbody>
        {groupedRows.map((group) => (
          <Fragment key={group.dimension}>
            <tr className="bg-muted/40 border-b">
              <td
                colSpan={columnCount}
                className="text-muted-foreground py-2 text-xs font-semibold"
              >
                {group.label}
              </td>
            </tr>
            {group.rows.map((row) => (
              <tr
                key={`${row.dimension}-${row.bucket}`}
                className="border-b last:border-0"
              >
                <td className="py-2 pr-4">
                  {resolveConditionalBucketLabel(row.dimension, row.bucket)}
                </td>
                <td className="py-2 pr-4 tabular-nums">{row.nBets}</td>
                {showExpandedMetrics ? (
                  <>
                    <td className="py-2 pr-4 font-mono tabular-nums">
                      {formatPercent(row.roi)}
                    </td>
                    <td className="py-2 font-mono tabular-nums">
                      {formatPercent(row.hitRate)}
                    </td>
                  </>
                ) : (
                  <td className="py-2">
                    {row.sufficientSample ? "十分" : "不足"}
                  </td>
                )}
              </tr>
            ))}
          </Fragment>
        ))}
      </tbody>
    </table>
  );
}

interface V2PerformanceModelMetricsCardProps {
  snapshot: PerformanceDashboardSnapshot | null;
}

export function V2PerformanceModelMetricsCard({
  snapshot,
}: V2PerformanceModelMetricsCardProps) {
  const model = snapshot?.modelPerformance;
  if (!model?.available) {
    return (
      <Card variant="edge">
        <CardHeader>
          <CardTitle>{DASHBOARD_COPY.modelPerformanceTitle}</CardTitle>
          <CardDescription>
            {model?.reason === "oof_predictions_not_found"
              ? DASHBOARD_COPY.modelPerformanceUnavailableHint
              : DASHBOARD_COPY.modelPerformanceUnavailable}
          </CardDescription>
        </CardHeader>
      </Card>
    );
  }

  const windows = model.windows ?? [];
  const aggregate = model.aggregate;
  const calibration = model.calibrationBins ?? [];

  return (
    <div className="space-y-6">
      <Card variant="edge">
        <CardHeader>
          <CardTitle>{DASHBOARD_COPY.modelPerformanceDetailTitle}</CardTitle>
          <CardDescription>
            {DASHBOARD_COPY.modelPerformanceDetailHint}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4 text-sm">
          {model.interpretation ? (
            <p className="text-muted-foreground">{model.interpretation}</p>
          ) : null}
          <div className="overflow-x-auto">
            <ModelWindowsTable
              windows={windows}
              aggregate={aggregate ?? null}
            />
          </div>
        </CardContent>
      </Card>

      {calibration.length > 0 ? (
        <Card variant="edge">
          <CardHeader>
            <CardTitle>{DASHBOARD_COPY.calibrationTitle}</CardTitle>
            <CardDescription>{DASHBOARD_COPY.calibrationHint}</CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <CalibrationBinsTable rows={calibration} />
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}

interface V2PerformanceConditionalCardProps {
  snapshot: PerformanceDashboardSnapshot | null;
  showExpandedMetrics?: boolean;
}

export function V2PerformanceConditionalCard({
  snapshot,
  showExpandedMetrics = false,
}: V2PerformanceConditionalCardProps) {
  const conditional = snapshot?.conditionalAnalysis;
  if (!conditional?.available) {
    return null;
  }

  const rows = (conditional.rows ?? []).filter(
    (row) => showExpandedMetrics || row.sufficientSample,
  );

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>{DASHBOARD_COPY.conditionalPerformanceTitle}</CardTitle>
        <CardDescription>
          オッズ帯・Zone・券種・競馬場・距離帯・競馬場×距離（
          {DASHBOARD_COPY.conditionalMinSample} n={conditional.minNBets ?? 30}）
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {conditional.interpretation ? (
          <p className="text-muted-foreground">{conditional.interpretation}</p>
        ) : null}
        <div className="overflow-x-auto">
          <ConditionalSliceTable
            rows={rows}
            showExpandedMetrics={showExpandedMetrics}
          />
        </div>
      </CardContent>
    </Card>
  );
}

export function V2PerformanceRiskCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  const risk = snapshot?.riskAnalysis;
  if (!risk?.available) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>{DASHBOARD_COPY.riskMetricsTitle}</CardTitle>
        <CardDescription>{DASHBOARD_COPY.riskMetricsHint}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {risk.interpretation ? (
          <p className="text-muted-foreground">{risk.interpretation}</p>
        ) : null}
        <dl className="grid gap-2 md:grid-cols-3">
          <div className="flex justify-between gap-4 md:block">
            <dt className="text-muted-foreground">最大日次連敗</dt>
            <dd className="font-mono font-medium tabular-nums">
              {risk.maxLosingStreakDays ?? "—"} 日
            </dd>
          </div>
          <div className="flex justify-between gap-4 md:block">
            <dt className="text-muted-foreground">高配当依存（上位10%）</dt>
            <dd className="font-mono font-medium tabular-nums">
              {risk.highPayoutShareTopDecile != null
                ? formatPercent(risk.highPayoutShareTopDecile)
                : "—"}
            </dd>
          </div>
          <div className="flex justify-between gap-4 md:block">
            <dt className="text-muted-foreground">
              {DASHBOARD_COPY.profitFactor}
            </dt>
            <dd className="font-mono font-medium tabular-nums">
              {formatFloat(risk.profitFactor, 2)}
            </dd>
          </div>
        </dl>
      </CardContent>
    </Card>
  );
}

function CumulativeEquityChart({
  charts,
}: {
  charts: PerformanceForwardOpsCharts;
}) {
  return <CumulativeEquityRecharts charts={charts} />;
}

function MonthlyProfitChart({
  charts,
}: {
  charts: PerformanceForwardOpsCharts;
}) {
  return <MonthlyProfitRecharts charts={charts} />;
}

export function V2PerformancePresetStreakReferenceCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  const reference = snapshot?.presetStreakReference;
  if (!reference?.available) {
    return null;
  }

  const rows = reference.rows ?? [];
  if (rows.length === 0) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>{DASHBOARD_COPY.presetStreakTitle}</CardTitle>
        <CardDescription>{DASHBOARD_COPY.presetStreakHint}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {reference.note ? (
          <p className="text-muted-foreground text-xs">{reference.note}</p>
        ) : null}
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left">
                <th className="pr-4 pb-2 font-medium">
                  {DASHBOARD_COPY.presetNameColumn}
                </th>
                <th className="pr-4 pb-2 text-right font-medium">
                  {DASHBOARD_COPY.presetStreakMaxLoss}
                </th>
                <th className="pr-4 pb-2 text-right font-medium">
                  {DASHBOARD_COPY.presetStreakMaxLossRace}
                </th>
                <th className="pr-0 pb-2 text-right font-medium">
                  {DASHBOARD_COPY.longestSlumpDays}
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.key} className="border-b last:border-0">
                  <td className="py-2 pr-4 font-medium">{row.label}</td>
                  <td className="py-2 pr-4 text-right font-mono tabular-nums">
                    {row.maxLosingStreakBets ?? "—"}
                  </td>
                  <td className="py-2 pr-4 text-right font-mono tabular-nums">
                    {row.maxLosingStreakRaces ?? "—"}
                  </td>
                  <td className="py-2 pr-0 text-right font-mono tabular-nums">
                    {row.longestSlumpDays ?? "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}

export function V2PerformanceForwardOpsChartsCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  const charts = snapshot?.forwardOpsCharts;
  if (!charts?.available) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>{DASHBOARD_COPY.equityChartsTitle}</CardTitle>
        <CardDescription>{DASHBOARD_COPY.equityChartsHint}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <div>
          <p className="text-muted-foreground mb-2 text-xs">累積収支</p>
          <CumulativeEquityChart charts={charts} />
        </div>
        <div>
          <p className="text-muted-foreground mb-2 text-xs">月次収支</p>
          <MonthlyProfitChart charts={charts} />
        </div>
      </CardContent>
    </Card>
  );
}

export function V2PerformanceInterpretationCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  const interpretation = snapshot?.interpretation;
  if (!interpretation) {
    return null;
  }

  const entries = [
    { key: "model", label: "モデル" },
    { key: "conditional", label: "条件別" },
    { key: "risk", label: "リスク" },
  ] as const;

  const hasAny = entries.some((entry) => interpretation[entry.key]?.trim());
  if (!hasAny) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>{DASHBOARD_COPY.interpretationTitle}</CardTitle>
        <CardDescription>{DASHBOARD_COPY.interpretationHint}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        {entries.map((entry) =>
          interpretation[entry.key] ? (
            <p key={entry.key}>
              <span className="text-muted-foreground">{entry.label}: </span>
              {interpretation[entry.key]}
            </p>
          ) : null,
        )}
      </CardContent>
    </Card>
  );
}
