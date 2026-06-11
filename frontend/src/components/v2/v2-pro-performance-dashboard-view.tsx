"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import { DevInternalMetricsPanel } from "@/components/v2/dev-internal-metrics-panel";
import { DevWeeklyNoBetDrilldown } from "@/components/v2/dev-weekly-no-bet-drilldown";
import { LabeledJsonBlock } from "@/components/v2/labeled-json-view";
import { ShrinkPhaseIndicator } from "@/components/v2/shrink-phase-indicator";
import { V2DevDashboardOpsSection } from "@/components/v2/v2-dev-dashboard-ops-section";
import { V2AutoHaltCard } from "@/components/v2/v2-auto-halt-card";
import { V2BreakerStateBanner } from "@/components/v2/v2-breaker-state-banner";
import { V2BreakerStatePanel } from "@/components/v2/v2-breaker-state-panel";
import { V2BetTypeMetricsCard } from "@/components/v2/v2-bet-type-metrics-card";
import { V2DoctrineAlignmentPanel } from "@/components/v2/v2-doctrine-alignment-panel";
import { V2HitRateContextCard } from "@/components/v2/v2-hit-rate-context-card";
import {
  V2PerformanceAuditCard,
  V2PerformanceBaselineCard,
  V2PerformanceRankByCard,
} from "@/components/v2/v2-performance-analysis-cards";
import {
  V2PerformanceConditionalCard,
  V2PerformanceForwardOpsChartsCard,
  V2PerformancePresetStreakReferenceCard,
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
  fetchBreakerState,
  fetchPerformanceDashboard,
  fetchWeeklyLatest,
  fetchWeeklyProgress,
  fetchWeeklyRecentActions,
  fetchWeeklyRollingHistory,
  type WeeklyProgressSummary,
  type WeeklyRecentActionRow,
  type WeeklyRollingHistoryCards,
  type WeeklyRollingHistoryRow,
} from "@/lib/api-client";
import {
  parseAutoHaltFromLatest,
  parseHitRateContextFromLatest,
} from "@/lib/v2-monitoring";
import { parseDoctrineAlignmentFromLatest } from "@/lib/v2-doctrine-alignment";
import {
  monitorOnlyBreakerPlaceholder,
  type BreakerStateResponse,
} from "@/lib/v2-circuit-breaker-state";
import { parsePerformanceDashboard } from "@/lib/v2-performance-dashboard";
import {
  parseWeeklyTraceabilityFromLatest,
  resolveMetricsByBetType,
  type BetTypeMetricsRow,
} from "@/lib/v2-weekly-performance";

import {
  DASHBOARD_COPY,
  DASHBOARD_SECTIONS,
  isDashboardSection,
  type DashboardSectionId,
} from "@/constants/dashboard-ui-labels";

function toStringField(
  record: Record<string, unknown> | null,
  key: string,
): string | null {
  if (!record) {
    return null;
  }
  const value = record[key];
  return typeof value === "string" ? value : null;
}

function toBooleanField(
  record: Record<string, unknown> | null,
  key: string,
): boolean {
  if (!record) {
    return false;
  }
  return record[key] === true;
}

export { isDashboardSection as isPerformanceSection };

export interface V2ProPerformanceDashboardViewProps {
  /** Dev: 券種別収支列・生 JSON パネル */
  showExpandedMetrics?: boolean;
  /** Dev 統合: 採用目標 KPI・縮退フェーズ・直近推奨アクション */
  showDevOpsPanels?: boolean;
  /** URL クエリ等からの初期タブ（親で key を付けて remount する） */
  initialSection?: DashboardSectionId;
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
  showDevOpsPanels = false,
  initialSection = "weekly",
  title = DASHBOARD_COPY.pageTitle,
  description = DASHBOARD_COPY.performancePageDescription,
}: V2ProPerformanceDashboardViewProps) {
  const [progress, setProgress] = useState<WeeklyProgressSummary | null>(null);
  const [latest, setLatest] = useState<Record<string, unknown> | null>(null);
  const [recentActions, setRecentActions] = useState<WeeklyRecentActionRow[]>(
    [],
  );
  const [performanceRaw, setPerformanceRaw] = useState<Record<
    string,
    unknown
  > | null>(null);
  const [performanceError, setPerformanceError] = useState<string | null>(null);
  const [rollingCards, setRollingCards] =
    useState<WeeklyRollingHistoryCards | null>(null);
  const [rollingRows, setRollingRows] = useState<WeeklyRollingHistoryRow[]>([]);
  const [breakerState, setBreakerState] = useState<BreakerStateResponse | null>(
    null,
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [section, setSection] = useState<DashboardSectionId>(initialSection);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    setPerformanceError(null);

    try {
      const [p, l, rh, actions, performanceResult, breakerRaw] =
        await Promise.all([
          fetchWeeklyProgress(),
          fetchWeeklyLatest(),
          fetchWeeklyRollingHistory(),
          showDevOpsPanels
            ? fetchWeeklyRecentActions()
            : Promise.resolve({ rows: [] as WeeklyRecentActionRow[] }),
          fetchPerformanceDashboard().then(
            (data) => ({ ok: true as const, data }),
            (e: unknown) => ({
              ok: false as const,
              message:
                e instanceof Error
                  ? e.message
                  : DASHBOARD_COPY.performanceLoadFailed,
            }),
          ),
          fetchBreakerState().catch(() => null),
        ]);

      setProgress(p);
      setLatest(l);
      setRecentActions(actions.rows ?? []);
      setRollingCards(rh.cards ?? null);
      setRollingRows(rh.rows ?? []);
      setBreakerState(breakerRaw);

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
      setRecentActions([]);
      setRollingCards(null);
      setRollingRows([]);
      setPerformanceRaw(null);
      setBreakerState(null);
    } finally {
      setLoading(false);
    }
  }, [showDevOpsPanels]);

  useEffect(() => {
    let canceled = false;
    void (async () => {
      setLoading(true);
      setError(null);
      setPerformanceError(null);
      try {
        const [p, l, rh, actions, performanceResult, breakerRaw] =
          await Promise.all([
            fetchWeeklyProgress(),
            fetchWeeklyLatest(),
            fetchWeeklyRollingHistory(),
            showDevOpsPanels
              ? fetchWeeklyRecentActions()
              : Promise.resolve({ rows: [] as WeeklyRecentActionRow[] }),
            fetchPerformanceDashboard().then(
              (data) => ({ ok: true as const, data }),
              (e: unknown) => ({
                ok: false as const,
                message:
                  e instanceof Error
                    ? e.message
                    : DASHBOARD_COPY.performanceLoadFailed,
              }),
            ),
            fetchBreakerState().catch(() => null),
          ]);
        if (canceled) {
          return;
        }
        setProgress(p);
        setLatest(l);
        setRecentActions(actions.rows ?? []);
        setRollingCards(rh.cards ?? null);
        setRollingRows(rh.rows ?? []);
        setBreakerState(breakerRaw);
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
  }, [showDevOpsPanels]);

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
  const doctrineAlignment = parseDoctrineAlignmentFromLatest(latest);

  const recentRow = recentActions[0] ?? null;
  const shrinkInput = {
    recommendedAction:
      recentRow?.action ?? toStringField(latest, "recommended_action"),
    rollbackReason:
      recentRow?.reason ??
      progress?.latest_rollback_reason ??
      toStringField(latest, "rollback_reason"),
    guardrailTriggered:
      recentRow?.guardrail_triggered ??
      progress?.latest_guardrail_triggered ??
      toBooleanField(latest, "guardrail_triggered"),
  };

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
        <div className="flex flex-wrap items-center gap-3">
          {showDevOpsPanels ? (
            <ShrinkPhaseIndicator input={shrinkInput} className="text-sm" />
          ) : null}
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => void loadAll()}
          >
            {DASHBOARD_COPY.reload}
          </Button>
        </div>
      </div>

      <div className="space-y-4 px-4 md:px-0">
        <V2BreakerStateBanner
          snapshot={
            breakerState ??
            monitorOnlyBreakerPlaceholder(
              error
                ? "ブレーカー状態の取得に失敗しました（monitor_only 表示を継続）"
                : "ブレーカー状態を読み込み中です",
            )
          }
        />
        {breakerState ? <V2BreakerStatePanel snapshot={breakerState} /> : null}
      </div>

      <div className="flex flex-wrap gap-2 px-4 md:px-0">
        {DASHBOARD_SECTIONS.map((item) => (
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
              {DASHBOARD_COPY.weeklyPipelineHint}
              {showExpandedMetrics ? (
                <> 運用成績タブは {DASHBOARD_COPY.performanceBuildHint}</>
              ) : null}
            </p>
          </CardContent>
        </Card>
      ) : null}

      {!error && section === "weekly" ? (
        <>
          {showDevOpsPanels ? (
            <V2DevDashboardOpsSection
              progress={progress}
              latest={latest}
              recentActions={recentActions}
            />
          ) : null}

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

          <div className="px-4 md:px-0" id="doctrine-alignment">
            <V2DoctrineAlignmentPanel
              snapshot={doctrineAlignment}
              latest={latest}
              embedded={!showExpandedMetrics}
            />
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
            <div className="space-y-4 px-4 md:px-0">
              <DevWeeklyNoBetDrilldown
                weekLabel={
                  latest && typeof latest.week_label === "string"
                    ? latest.week_label
                    : null
                }
              />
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
                  {DASHBOARD_COPY.performanceBuildHint}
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
              <V2PerformancePresetStreakReferenceCard snapshot={performance} />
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
                title="券種別成績（運用実績・横断）"
                description={DASHBOARD_COPY.forwardOpsBetTypeDesc}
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
                <CardTitle>
                  {DASHBOARD_SECTIONS[4]?.label ?? "集計の根拠"}
                </CardTitle>
                <CardDescription>
                  {DASHBOARD_COPY.auditEmptyHint}
                </CardDescription>
              </CardHeader>
            </Card>
          )}
          {showExpandedMetrics && performanceRaw ? (
            <Card variant="edge" className="mt-6">
              <CardHeader>
                <CardTitle>{DASHBOARD_COPY.rawJsonTitle}</CardTitle>
              </CardHeader>
              <CardContent>
                <LabeledJsonBlock value={performanceRaw} />
              </CardContent>
            </Card>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
