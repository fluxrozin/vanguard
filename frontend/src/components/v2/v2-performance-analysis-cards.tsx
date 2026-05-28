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
  PerformanceBaselineRow,
  PerformanceDashboardSnapshot,
  PerformanceRankByRow,
} from "@/lib/v2-performance-dashboard";
import { useSortableTable } from "@/lib/sortable-table";
import { formatPercent } from "@/lib/v2-weekly-performance";

function RankByTable({ rows }: { rows: PerformanceRankByRow[] }) {
  const getValue = useCallback((row: PerformanceRankByRow, sortKey: string) => {
    switch (sortKey) {
      case "rank":
        return row.rank;
      case "nRaces":
        return row.nRaces;
      case "winRate":
        return row.winRate;
      default:
        return null;
    }
  }, []);

  const { sortedRows, sortKey, sortDirection, requestSort } = useSortableTable(
    rows,
    getValue,
  );

  if (rows.length === 0) {
    return (
      <p className="text-muted-foreground text-sm">予測順位別集計がない。</p>
    );
  }

  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-b text-left">
          <SortableTableHeader
            label="予測順位"
            sortKey="rank"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            align="left"
          />
          <SortableTableHeader
            label="対象レース"
            sortKey="nRaces"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
          />
          <SortableTableHeader
            label="勝率"
            sortKey="winRate"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            className="pr-0"
          />
        </tr>
      </thead>
      <tbody>
        {sortedRows.map((row) => (
          <tr key={row.rank} className="border-b last:border-0">
            <td className="py-2 pr-4">{row.rank} 位</td>
            <td className="py-2 pr-4 text-right">{row.nRaces}</td>
            <td className="py-2 text-right">{formatPercent(row.winRate)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function BaselineTable({ rows }: { rows: PerformanceBaselineRow[] }) {
  const getValue = useCallback(
    (row: PerformanceBaselineRow, sortKey: string) => {
      switch (sortKey) {
        case "winRate":
          return row.winRate;
        case "top3ContainsWinnerRate":
          return row.top3ContainsWinnerRate;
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

  if (rows.length === 0) {
    return (
      <p className="text-muted-foreground text-sm">ベースライン比較がない。</p>
    );
  }

  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-b text-left">
          <th className="pr-4 pb-2 font-medium">ベースライン</th>
          <SortableTableHeader
            label="1位勝率"
            sortKey="winRate"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
          />
          <SortableTableHeader
            label="上位3内に勝ち馬"
            sortKey="top3ContainsWinnerRate"
            activeSortKey={sortKey}
            sortDirection={sortDirection}
            onSort={requestSort}
            className="pr-0"
          />
        </tr>
      </thead>
      <tbody>
        {sortedRows.map((row) => (
          <tr key={row.key} className="border-b last:border-0">
            <td className="py-2 pr-4">{row.label}</td>
            <td className="py-2 pr-4 text-right">
              {formatPercent(row.winRate)}
            </td>
            <td className="py-2 text-right">
              {formatPercent(row.top3ContainsWinnerRate)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function V2PerformanceRankByCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  if (!snapshot) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>予測順位別成績</CardTitle>
        <CardDescription>{DASHBOARD_COPY.rankByHint}</CardDescription>
      </CardHeader>
      <CardContent>
        {snapshot.rankByAvailable ? (
          <RankByTable rows={snapshot.rankByRows} />
        ) : (
          <p className="text-muted-foreground text-sm">
            {snapshot.rankByReason ?? DASHBOARD_COPY.rankByUnavailable}
          </p>
        )}
      </CardContent>
    </Card>
  );
}

export function V2PerformanceBaselineCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  if (!snapshot) {
    return null;
  }

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>人気順・オッズ順との比較</CardTitle>
        <CardDescription>
          モデル1位 vs 人気1位（低オッズ）の勝率・上位3内勝ち馬含有率
        </CardDescription>
      </CardHeader>
      <CardContent>
        {snapshot.baselineAvailable ? (
          <BaselineTable rows={snapshot.baselineRows} />
        ) : (
          <p className="text-muted-foreground text-sm">
            {snapshot.baselineReason ?? DASHBOARD_COPY.baselineUnavailable}
          </p>
        )}
      </CardContent>
    </Card>
  );
}

export function V2PerformanceAuditCard({
  snapshot,
}: {
  snapshot: PerformanceDashboardSnapshot | null;
}) {
  if (!snapshot) {
    return null;
  }

  const audit = snapshot.audit;

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>{DASHBOARD_COPY.auditDataSourceTitle}</CardTitle>
        <CardDescription>
          生成: {snapshot.generatedAt ?? "—"} / 進捗ファイル:{" "}
          {audit.sourceProgressPath ?? "—"}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <p>
          {DASHBOARD_COPY.auditPortfolioFiles}:{" "}
          {audit.nPortfolioFilesLoaded ?? 0} ファイル（
          {audit.portfolioBetsPaths.length} {DASHBOARD_COPY.auditPathsSuffix}）
        </p>
        <p>
          {DASHBOARD_COPY.auditPredictionsFiles}:{" "}
          {audit.nPredictionsFilesLoaded ?? 0} ファイル（
          {audit.predictionsPaths.length} {DASHBOARD_COPY.auditPathsSuffix}）
        </p>
        {audit.portfolioBetsPaths.length > 0 ? (
          <details>
            <summary className="cursor-pointer">
              {DASHBOARD_COPY.auditPortfolioPaths}
            </summary>
            <ul className="text-muted-foreground mt-2 list-inside list-disc text-xs">
              {audit.portfolioBetsPaths.map((path) => (
                <li key={path}>{path}</li>
              ))}
            </ul>
          </details>
        ) : null}
      </CardContent>
    </Card>
  );
}
