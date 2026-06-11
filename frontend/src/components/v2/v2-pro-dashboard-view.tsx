"use client";

import { useCallback, useEffect, useState } from "react";

import { DevInternalMetricsPanel } from "@/components/v2/dev-internal-metrics-panel";
import { V2AutoHaltCard } from "@/components/v2/v2-auto-halt-card";
import { V2BreakerStateBanner } from "@/components/v2/v2-breaker-state-banner";
import { V2BreakerStatePanel } from "@/components/v2/v2-breaker-state-panel";
import { V2DiscretionaryBudgetCard } from "@/components/v2/v2-discretionary-budget-card";
import { V2DoctrineAlignmentPanel } from "@/components/v2/v2-doctrine-alignment-panel";
import { V2HitRateContextCard } from "@/components/v2/v2-hit-rate-context-card";
import { V2PerformanceProSummaryCard } from "@/components/v2/v2-performance-pro-summary-card";
import { ShrinkPhaseIndicator } from "@/components/v2/shrink-phase-indicator";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import { resolveRollbackStatusLabel } from "@/constants/no-bet-labels";
import { formatRecommendedAction } from "@/lib/v2-weekly-monitoring-display";
import {
  fetchBreakerState,
  fetchDiscretionaryBudget,
  fetchPerformanceDashboard,
  fetchWeeklyLatest,
  fetchWeeklyProgress,
  fetchWeeklyRecentActions,
  type DiscretionaryBudgetSnapshot,
  type WeeklyProgressSummary,
  type WeeklyRecentActionRow,
} from "@/lib/api-client";
import { parseDoctrineAlignmentFromLatest } from "@/lib/v2-doctrine-alignment";
import { parsePerformanceDashboard } from "@/lib/v2-performance-dashboard";
import {
  parseAutoHaltFromLatest,
  parseHitRateContextFromLatest,
} from "@/lib/v2-monitoring";
import {
  monitorOnlyBreakerPlaceholder,
  type BreakerStateResponse,
} from "@/lib/v2-circuit-breaker-state";
import { syncProSessionForRoute } from "@/lib/v2-route-guards";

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

interface KpiTileProps {
  label: string;
  value: string;
  hint?: string;
}

function KpiTile({ label, value, hint }: KpiTileProps) {
  return (
    <Card variant="edge">
      <CardHeader className="pb-2">
        <CardDescription>{label}</CardDescription>
      </CardHeader>
      <CardContent>
        <p className="text-vg-pro-primary font-numeric text-3xl font-semibold tabular-nums">
          {value}
        </p>
        {hint ? (
          <p className="text-muted-foreground mt-1 text-xs">{hint}</p>
        ) : null}
      </CardContent>
    </Card>
  );
}

function formatRate(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return `${(value * 100).toFixed(1)}%`;
}

function formatCount(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return value.toLocaleString("ja-JP");
}

export interface V2ProDashboardViewProps {
  readOnly?: boolean;
  showInternalMetrics?: boolean;
  title?: string;
  description?: string;
}

export function V2ProDashboardView({
  readOnly = false,
  showInternalMetrics = false,
  title = DASHBOARD_COPY.pageTitle,
  description = DASHBOARD_COPY.proPageDescription,
}: V2ProDashboardViewProps) {
  const [progress, setProgress] = useState<WeeklyProgressSummary | null>(null);
  const [latest, setLatest] = useState<Record<string, unknown> | null>(null);
  const [recentRow, setRecentRow] = useState<WeeklyRecentActionRow | null>(
    null,
  );
  const [performanceProSummary, setPerformanceProSummary] =
    useState<ReturnType<typeof parsePerformanceDashboard>>(null);
  const [discretionaryBudget, setDiscretionaryBudget] =
    useState<DiscretionaryBudgetSnapshot | null>(null);
  const [breakerState, setBreakerState] = useState<BreakerStateResponse | null>(
    null,
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!readOnly) {
      syncProSessionForRoute();
    }
  }, [readOnly]);

  const reload = useCallback(() => {
    setLoading(true);
    setError(null);
    void Promise.all([
      fetchWeeklyProgress(),
      fetchWeeklyLatest(),
      fetchWeeklyRecentActions(),
      fetchPerformanceDashboard().catch(() => null),
      fetchBreakerState().catch(() => null),
    ])
      .then(async ([p, l, actions, performanceRaw, breakerRaw]) => {
        setProgress(p);
        setLatest(l);
        setRecentRow(actions.rows?.[0] ?? null);
        setBreakerState(breakerRaw);
        setPerformanceProSummary(
          performanceRaw ? parsePerformanceDashboard(performanceRaw) : null,
        );
        const weekLabel = actions.rows?.[0]?.week_label ?? undefined;
        if (weekLabel) {
          try {
            setDiscretionaryBudget(await fetchDiscretionaryBudget(weekLabel));
          } catch {
            setDiscretionaryBudget(null);
          }
        } else {
          setDiscretionaryBudget(null);
        }
      })
      .catch((e) => {
        setError(e instanceof Error ? e.message : "データの取得に失敗した");
        setProgress(null);
        setLatest(null);
        setRecentRow(null);
        setPerformanceProSummary(null);
        setDiscretionaryBudget(null);
        setBreakerState(null);
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  useEffect(() => {
    let canceled = false;
    void Promise.all([
      fetchWeeklyProgress(),
      fetchWeeklyLatest(),
      fetchWeeklyRecentActions(),
      fetchPerformanceDashboard().catch(() => null),
      fetchBreakerState().catch(() => null),
    ])
      .then(async ([p, l, actions, performanceRaw, breakerRaw]) => {
        if (canceled) {
          return;
        }
        setProgress(p);
        setLatest(l);
        setRecentRow(actions.rows?.[0] ?? null);
        setBreakerState(breakerRaw);
        setPerformanceProSummary(
          performanceRaw ? parsePerformanceDashboard(performanceRaw) : null,
        );
        const weekLabel = actions.rows?.[0]?.week_label ?? undefined;
        if (weekLabel) {
          try {
            const discretionary = await fetchDiscretionaryBudget(weekLabel);
            if (!canceled) {
              setDiscretionaryBudget(discretionary);
            }
          } catch {
            if (!canceled) {
              setDiscretionaryBudget(null);
            }
          }
        } else if (!canceled) {
          setDiscretionaryBudget(null);
        }
      })
      .catch((e) => {
        if (canceled) {
          return;
        }
        setError(e instanceof Error ? e.message : "データの取得に失敗した");
      })
      .finally(() => {
        if (!canceled) {
          setLoading(false);
        }
      });
    return () => {
      canceled = true;
    };
  }, []);

  const autoHalt = parseAutoHaltFromLatest(latest);
  const hitRateContext = parseHitRateContextFromLatest(latest);
  const doctrineAlignment = parseDoctrineAlignmentFromLatest(latest);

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
      <div className="space-y-6">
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
        <ShrinkPhaseIndicator input={shrinkInput} className="text-sm" />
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

      {error && (
        <Card variant="edge" className="border-destructive">
          <CardContent className="pt-6">
            <p className="text-destructive text-sm">{error}</p>
            <Button
              type="button"
              variant="link"
              className="mt-2 h-auto p-0"
              onClick={reload}
            >
              再読み込み
            </Button>
          </CardContent>
        </Card>
      )}

      {!showInternalMetrics && performanceProSummary?.proSummary ? (
        <div className="px-4 md:px-0">
          <V2PerformanceProSummaryCard
            snapshot={performanceProSummary.proSummary}
          />
        </div>
      ) : null}

      <div className="grid grid-cols-1 gap-0 md:grid-cols-3 md:gap-6">
        <KpiTile
          label={DASHBOARD_COPY.cumulativeBets}
          value={formatCount(progress?.cg1_cumulative_n_bets)}
          hint={
            progress?.cg1_target_n_bets != null
              ? `目標 ${formatCount(progress.cg1_target_n_bets)} 件`
              : undefined
          }
        />
        <KpiTile
          label={DASHBOARD_COPY.adoptionGateProgress}
          value={formatRate(progress?.cg1_progress_rate)}
        />
        <KpiTile
          label={DASHBOARD_COPY.recentNoBetRate}
          value={formatRate(progress?.latest_no_bet_rate)}
          hint={
            progress?.latest_rollback_status
              ? `${DASHBOARD_COPY.rollbackStatusPrefix}: ${resolveRollbackStatusLabel(progress.latest_rollback_status)}`
              : DASHBOARD_COPY.recentNoBetRateHint
          }
        />
      </div>

      <div className="grid grid-cols-1 gap-0 md:grid-cols-2 md:gap-6 lg:grid-cols-2">
        <V2AutoHaltCard snapshot={autoHalt} />
        <V2DiscretionaryBudgetCard snapshot={discretionaryBudget} />
        <V2HitRateContextCard
          snapshot={hitRateContext}
          showRawValues={showInternalMetrics}
        />
      </div>

      <div className="px-4 md:px-0" id="doctrine-alignment">
        <V2DoctrineAlignmentPanel
          snapshot={doctrineAlignment}
          latest={latest}
          embedded
        />
      </div>

      {showInternalMetrics ? (
        <div className="px-4 md:px-0">
          <DevInternalMetricsPanel monitoringLatest={latest} />
        </div>
      ) : null}

      <Card variant="edge">
        <CardHeader>
          <CardTitle>
            {DASHBOARD_COPY.proDashboardWeeklyGoalTitle}（
            {DASHBOARD_COPY.adoptionGateTarget}）
          </CardTitle>
          <CardDescription>
            {DASHBOARD_COPY.weeklySummaryCardDesc}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          {progress?.generated_at && (
            <p className="text-muted-foreground font-numeric text-xs tabular-nums">
              {DASHBOARD_COPY.progressUpdatedShort}: {progress.generated_at}
            </p>
          )}
        </CardContent>
      </Card>

      <Card variant="edge">
        <CardHeader>
          <CardTitle>{DASHBOARD_COPY.recentWeekActionTitle}</CardTitle>
        </CardHeader>
        <CardContent className="text-sm">
          {recentRow ? (
            <p>
              <span className="font-numeric tabular-nums">
                {recentRow.week_label ?? "—"}
              </span>
              :{" "}
              {formatRecommendedAction(
                recentRow.action ?? "",
                recentRow.reason ?? undefined,
              )}
            </p>
          ) : (
            <p className="text-muted-foreground">{DASHBOARD_COPY.dataNone}</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
