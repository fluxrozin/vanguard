"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { PerformanceForwardOpsCharts } from "@/lib/v2-performance-dashboard";

function formatYen(value: number): string {
  return value.toLocaleString("ja-JP");
}

export function CumulativeEquityRecharts({
  charts,
}: {
  charts: PerformanceForwardOpsCharts;
}) {
  const points = charts.cumulativeEquity ?? [];
  if (points.length < 2) {
    return (
      <p className="text-muted-foreground text-sm">
        累積収支データが不足している。
      </p>
    );
  }

  const data = points.map((point) => ({
    date: point.date.slice(5),
    cumulativeProfit: point.cumulativeProfit,
  }));

  return (
    <div className="bg-muted/30 h-52 w-full rounded border p-2">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart
          data={data}
          margin={{ top: 8, right: 8, left: 0, bottom: 0 }}
        >
          <CartesianGrid strokeDasharray="3 3" className="stroke-border/60" />
          <XAxis
            dataKey="date"
            tick={{ fontSize: 11 }}
            minTickGap={24}
            className="fill-muted-foreground"
          />
          <YAxis
            tick={{ fontSize: 11 }}
            tickFormatter={(value: number) => formatYen(value)}
            width={72}
            className="fill-muted-foreground"
          />
          <Tooltip
            formatter={(value: number) => [
              `${formatYen(value)} 円`,
              "累積収支",
            ]}
            labelFormatter={(label) => `日付: ${label}`}
          />
          <ReferenceLine
            y={0}
            className="stroke-border"
            strokeDasharray="4 4"
          />
          <Line
            type="monotone"
            dataKey="cumulativeProfit"
            stroke="hsl(var(--primary))"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function MonthlyProfitRecharts({
  charts,
}: {
  charts: PerformanceForwardOpsCharts;
}) {
  const rows = charts.monthlyProfit ?? [];
  if (rows.length === 0) {
    return (
      <p className="text-muted-foreground text-sm">月次収支データがない。</p>
    );
  }

  const data = rows.map((row) => ({
    month: row.month,
    profit: row.profit,
    fill:
      row.profit >= 0 ? "hsl(142 71% 45% / 0.75)" : "hsl(350 89% 60% / 0.75)",
  }));

  return (
    <div className="bg-muted/30 h-52 w-full rounded border p-2">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" className="stroke-border/60" />
          <XAxis
            dataKey="month"
            tick={{ fontSize: 11 }}
            className="fill-muted-foreground"
          />
          <YAxis
            tick={{ fontSize: 11 }}
            tickFormatter={(value: number) => formatYen(value)}
            width={72}
            className="fill-muted-foreground"
          />
          <Tooltip
            formatter={(value: number) => [
              `${value >= 0 ? "+" : ""}${formatYen(value)} 円`,
              "月次収支",
            ]}
            labelFormatter={(label) => `月: ${label}`}
          />
          <ReferenceLine
            y={0}
            className="stroke-border"
            strokeDasharray="4 4"
          />
          <Bar
            dataKey="profit"
            radius={[4, 4, 0, 0]}
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
