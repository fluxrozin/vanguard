"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import { DevInternalMetricsPanel } from "@/components/v2/dev-internal-metrics-panel";
import { V2AutoHaltCard } from "@/components/v2/v2-auto-halt-card";
import { V2BetTypeMetricsCard } from "@/components/v2/v2-bet-type-metrics-card";
import { V2HitRateContextCard } from "@/components/v2/v2-hit-rate-context-card";
import {
  V2PerformanceAuditCard,
  V2PerformanceBaselineCard,
  V2PerformanceRankByCard,
} from "@/components/v2/v2-performance-analysis-cards";
import {
  V2PerformanceConditionalCard,
  V2PerformanceForwardOpsChartsCard,
  V2PerformanceInterpretationCard,
  V2PerformanceModelMetricsCard,
  V2PerformanceRiskCard,
} from "@/components/v2/v2-performance-perf4-cards";
import {
  V2PerformancePresetComparisonCard,
  V2PerformanceSummaryCard,
} from "@/components/v2/v2-performance-forward-ops-cards";
import { V2RollingStabilityCard } from "@/components/v2/v2-rolling-stability-card";
import { V2WeeklyTraceabilityCard } from "@/components/v2/v2-weekly-traceability-card";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import {
  fetchPerformanceDashboard,
  fetchWeeklyLatest,
  fetchWeeklyProgress,
  fetchWeeklyRollingHistory,
  type WeeklyProgressSummary,
  type WeeklyRollingHistoryCards,
  type WeeklyRollingHistoryRow,
} from "@/lib/api-client";
import {
  parseAutoHaltFromLatest,
  parseHitRateContextFromLatest,
} from "@/lib/v2-monitoring";
import { parsePerformanceDashboard } from "@/lib/v2-performance-dashboard";
import {
  parseWeeklyTraceabilityFromLatest,
  resolveMetricsByBetType,
  type BetTypeMetricsRow,
} from "@/lib/v2-weekly-performance";

type PerformanceSection =
  | "weekly"
  | "forward_ops"
  | "model"
  | "analysis"
  | "audit";

const SECTIONS: { id: PerformanceSection; label: string }[] = [
  { id: "weekly", label: "週次運用" },
  { id: "forward_ops", label: "Forward Ops" },
  { id: "model", label: "モデル性能" },
  { id: "analysis", label: "順位・ベースライン" },
  { id: "audit", label: "監査" },
];

export interface V2ProPerformanceDashboardViewProps {
  /** Dev: 券種別収支列・生 JSON パネル */
  showExpandedMetrics?: boolean;
  title?: string;
  description?: string;
}

function resolveForwardOpsBetTypes(
  raw: Record<string, unknown> | null,
): Record<string, BetTypeMetricsRow> {
  if (
    !raw?.metrics_by_bet_type ||
    typeof raw.metrics_by_bet_type !== "object"
  ) {
    return {};
  }
  const source = raw.metrics_by_bet_type as Record<string, unknown>;
  const result: Record<string, BetTypeMetricsRow> = {};
  for (const [key, value] of Object.entries(source)) {
    if (!value || typeof value !== "object") {
      continue;
    }
    const row = value as Record<string, unknown>;
    result[key] = {
      n_bets: Number(row.n_bets ?? 0),
      roi: Number(row.roi ?? 0),
      hit_rate: Number(row.hit_rate ?? 0),
      n_hits: Number(row.n_hits ?? 0),
      total_bet: Number(row.total_bet ?? 0),
      total_return: Number(row.total_return ?? 0),
      total_profit: Number(row.total_profit ?? 0),
    };
  }
  return result;
}

export function V2ProPerformanceDashboardView({
  showExpandedMetrics = false,
  title = "性能ダッシュボード",
  description = "週次運用 + Forward Ops 横断集計（mvp_weekly / performance_dashboard.json）",
}: V2ProPerformanceDashboardViewProps) {
  const [progress, setProgress] = useState<WeeklyProgressSummary | null>(null);
  const [latest, setLatest] = useState<Record<string, unknown> | null>(null);
  const [performanceRaw, setPerformanceRaw] = useState<Record<
    string,
    unknown
  > | null>(null);
  const [performanceError, setPerformanceError] = useState<string | null>(null);
  const [rollingCards, setRollingCards] =
    useState<WeeklyRollingHistoryCards | null>(null);
  const [rollingRows, setRollingRows] = useState<WeeklyRollingHistoryRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [section, setSection] = useState<PerformanceSection>("weekly");

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    setPerformanceError(null);

    try {
      const [p, l, rh, performanceResult] = await Promise.all([
        fetchWeeklyProgress(),
        fetchWeeklyLatest(),
        fetchWeeklyRollingHistory(),
        fetchPerformanceDashboard().then(
          (data) => ({ ok: true as const, data }),
          (e: unknown) => ({
            ok: false as const,
            message:
              e instanceof Error ? e.message : "性能集約の取得に失敗した",
          }),
        ),
      ]);

      setProgress(p);
      setLatest(l);
      setRollingCards(rh.cards ?? null);
      setRollingRows(rh.rows ?? []);

      if (performanceResult.ok) {
        setPerformanceRaw(performanceResult.data);
      } else {
        setPerformanceRaw(null);
        setPerformanceError(performanceResult.message);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "データの取得に失敗した");
      setProgress(null);
      setLatest(null);
      setRollingCards(null);
      setRollingRows([]);
      setPerformanceRaw(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let canceled = false;
    void (async () => {
      setLoading(true);
      setError(null);
      setPerformanceError(null);
      try {
        const [p, l, rh, performanceResult] = await Promise.all([
          fetchWeeklyProgress(),
          fetchWeeklyLatest(),
          fetchWeeklyRollingHistory(),
          fetchPerformanceDashboard().then(
            (data) => ({ ok: true as const, data }),
            (e: unknown) => ({
              ok: false as const,
              message:
                e instanceof Error ? e.message : "性能集約の取得に失敗した",
            }),
          ),
        ]);
        if (canceled) {
          return;
        }
        setProgress(p);
        setLatest(l);
        setRollingCards(rh.cards ?? null);
        setRollingRows(rh.rows ?? []);
        if (performanceResult.ok) {
          setPerformanceRaw(performanceResult.data);
        } else {
          setPerformanceRaw(null);
          setPerformanceError(performanceResult.message);
        }
      } catch (e) {
        if (canceled) {
          return;
        }
        setError(e instanceof Error ? e.message : "データの取得に失敗した");
      } finally {
        if (!canceled) {
          setLoading(false);
        }
      }
    })();
    return () => {
      canceled = true;
    };
  }, []);

  const performance = useMemo(
    () => parsePerformanceDashboard(performanceRaw),
    [performanceRaw],
  );
  const forwardOpsBetTypes = useMemo(
    () => resolveForwardOpsBetTypes(performanceRaw),
    [performanceRaw],
  );

  const traceability = parseWeeklyTraceabilityFromLatest(latest);
  const metricsByBetType = resolveMetricsByBetType(
    progress?.latest_metrics_by_bet_type as
      | Record<string, unknown>
      | null
      | undefined,
    latest?.metrics_by_bet_type as Record<string, unknown> | null | undefined,
  );
  const autoHalt = parseAutoHaltFromLatest(latest);
  const hitRateContext = parseHitRateContextFromLatest(latest);

  if (loading) {
    return (
      <div className="space-y-6 px-4 md:px-0">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4 px-4 md:px-0">
        <div className="space-y-1">
          <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
          <p className="text-muted-foreground text-sm">{description}</p>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => void loadAll()}
        >
          再読込
        </Button>
      </div>

      <div className="flex flex-wrap gap-2 px-4 md:px-0">
        {SECTIONS.map((item) => (
          <Button
            key={item.id}
            type="button"
            size="sm"
            variant={section === item.id ? "default" : "outline"}
            onClick={() => setSection(item.id)}
          >
            {item.label}
          </Button>
        ))}
      </div>

      {error ? (
        <Card variant="edge" className="border-destructive mx-4 md:mx-0">
          <CardContent className="pt-6">
            <p className="text-destructive text-sm">{error}</p>
            <p className="text-muted-foreground mt-2 text-sm">
              週次パイプラインは CLI（
              <code className="bg-muted rounded px-1">
                uv run task analysis:run-weekly-pipeline
              </code>
              ）で実行する。Forward Ops 集計は{" "}
              <code className="bg-muted rounded px-1">
                uv run task analysis:build-performance-dashboard
              </code>
              である。
            </p>
          </CardContent>
        </Card>
      ) : null}

      {!error && section === "weekly" ? (
        <>
          <div className="px-4 md:px-0">
            <V2WeeklyTraceabilityCard
              snapshot={traceability}
              generatedAt={progress?.generated_at}
            />
          </div>

          <div className="grid grid-cols-1 gap-0 px-4 md:grid-cols-2 md:gap-6 md:px-0">
            <V2HitRateContextCard
              snapshot={hitRateContext}
              showRawValues={showExpandedMetrics}
            />
            <V2AutoHaltCard snapshot={autoHalt} />
          </div>

          <div className="px-4 md:px-0">
            <V2BetTypeMetricsCard
              metrics={metricsByBetType}
              showExpandedColumns={showExpandedMetrics}
            />
          </div>

          <div className="px-4 md:px-0">
            <V2RollingStabilityCard
              stability={progress?.rolling_stability ?? null}
              cards={rollingCards}
              rows={rollingRows}
            />
          </div>

          {showExpandedMetrics ? (
            <div className="px-4 md:px-0">
              <DevInternalMetricsPanel monitoringLatest={latest} />
            </div>
          ) : null}
        </>
      ) : null}

      {!error && section === "forward_ops" ? (
        <div className="space-y-6 px-4 md:px-0">
          {performanceError ? (
            <Card variant="edge" className="border-destructive">
              <CardContent className="pt-6">
                <p className="text-destructive text-sm">{performanceError}</p>
                <p className="text-muted-foreground mt-2 text-sm">
                  <code className="bg-muted rounded px-1">
                    uv run task analysis:build-performance-dashboard
                  </code>
                  を実行して artifacts/monitoring/performance_dashboard.json
                  を生成する。
                </p>
              </CardContent>
            </Card>
          ) : (
            <>
              <V2PerformanceSummaryCard snapshot={performance} />
              <V2PerformancePresetComparisonCard
                snapshot={performance}
                showExpandedMetrics={showExpandedMetrics}
              />
              <V2PerformanceConditionalCard
                snapshot={performance}
                showExpandedMetrics={showExpandedMetrics}
              />
              <V2PerformanceRiskCard snapshot={performance} />
              <V2PerformanceForwardOpsChartsCard snapshot={performance} />
              <V2PerformanceInterpretationCard snapshot={performance} />
              <V2BetTypeMetricsCard
                metrics={forwardOpsBetTypes}
                showExpandedColumns={showExpandedMetrics}
                title="券種別成績（Forward Ops 横断）"
                description="CG1 対象週の portfolio_bets を横断集計した券種別 ROI。"
              />
            </>
          )}
        </div>
      ) : null}

      {!error && section === "model" ? (
        <div className="space-y-6 px-4 md:px-0">
          {performanceError ? (
            <Card variant="edge" className="border-destructive">
              <CardContent className="pt-6">
                <p className="text-destructive text-sm">{performanceError}</p>
              </CardContent>
            </Card>
          ) : (
            <V2PerformanceModelMetricsCard snapshot={performance} />
          )}
        </div>
      ) : null}

      {!error && section === "analysis" ? (
        <div className="grid grid-cols-1 gap-6 px-4 md:grid-cols-2 md:px-0">
          <V2PerformanceRankByCard snapshot={performance} />
          <V2PerformanceBaselineCard snapshot={performance} />
        </div>
      ) : null}

      {!error && section === "audit" ? (
        <div className="px-4 md:px-0">
          {performance ? (
            <V2PerformanceAuditCard snapshot={performance} />
          ) : (
            <Card variant="edge">
              <CardHeader>
                <CardTitle>監査</CardTitle>
                <CardDescription>
                  performance_dashboard.json が未生成である。
                </CardDescription>
              </CardHeader>
            </Card>
          )}
          {showExpandedMetrics && performanceRaw ? (
            <Card variant="edge" className="mt-6">
              <CardHeader>
                <CardTitle>生 JSON（performance）</CardTitle>
              </CardHeader>
              <CardContent>
                <pre className="bg-muted max-h-96 overflow-auto rounded p-3 text-xs">
                  {JSON.stringify(performanceRaw, null, 2)}
                </pre>
              </CardContent>
            </Card>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
