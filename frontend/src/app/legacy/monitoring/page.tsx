"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { V2BetTypeMetricsCard } from "@/components/v2/v2-bet-type-metrics-card";
import { V2Cg1ProgressDetailCard } from "@/components/v2/v2-cg1-progress-detail-card";
import { V2RollingStabilityCard } from "@/components/v2/v2-rolling-stability-card";
import { V2WeeklyRecentActionsCard } from "@/components/v2/v2-weekly-recent-actions-card";
import {
  fetchWeeklyRecentActions,
  fetchWeeklyLatest,
  fetchWeeklyProgress,
  fetchWeeklyRollingHistory,
  type WeeklyRecentActionRow,
  type WeeklyRollingHistoryCards,
  type WeeklyRollingHistoryRow,
  type WeeklyProgressSummary,
} from "@/lib/api-client";
import { resolveMetricsByBetType } from "@/lib/v2-weekly-performance";
import { parseCg1WeeklyIncrement } from "@/lib/v2-weekly-monitoring-display";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

function latestWeekLabel(
  latest: Record<string, unknown> | null,
): string | null {
  if (
    latest &&
    "week_label" in latest &&
    typeof latest.week_label === "string"
  ) {
    return latest.week_label;
  }
  return null;
}

export default function MonitoringPage() {
  const [progress, setProgress] = useState<WeeklyProgressSummary | null>(null);
  const [latest, setLatest] = useState<Record<string, unknown> | null>(null);
  const [recentActions, setRecentActions] = useState<WeeklyRecentActionRow[]>(
    [],
  );
  const [rollingCards, setRollingCards] =
    useState<WeeklyRollingHistoryCards | null>(null);
  const [rollingRows, setRollingRows] = useState<WeeklyRollingHistoryRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(() => {
    setLoading(true);
    setError(null);
    void Promise.all([
      fetchWeeklyProgress(),
      fetchWeeklyLatest(),
      fetchWeeklyRecentActions(),
      fetchWeeklyRollingHistory(),
    ])
      .then(([p, l, ra, rh]) => {
        setProgress(p);
        setLatest(l);
        setRecentActions(ra.rows ?? []);
        setRollingCards(rh.cards ?? null);
        setRollingRows(rh.rows ?? []);
      })
      .catch((e) => {
        setError(e instanceof Error ? e.message : "データの取得に失敗した");
        setProgress(null);
        setLatest(null);
        setRecentActions([]);
        setRollingCards(null);
        setRollingRows([]);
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
      fetchWeeklyRollingHistory(),
    ])
      .then(([p, l, ra, rh]) => {
        if (canceled) {
          return;
        }
        setProgress(p);
        setLatest(l);
        setRecentActions(ra.rows ?? []);
        setRollingCards(rh.cards ?? null);
        setRollingRows(rh.rows ?? []);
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

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-4">
          <Link
            href="/legacy"
            className="text-muted-foreground hover:text-foreground transition-colors"
          >
            ← トップ
          </Link>
        </div>
        <h1 className="text-2xl font-bold">週次運用状況</h1>
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-32 w-full" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-4">
          <Link
            href="/legacy"
            className="text-muted-foreground hover:text-foreground transition-colors"
          >
            ← トップ
          </Link>
        </div>
        <h1 className="text-2xl font-bold">週次運用状況</h1>
        <Card className="border-destructive">
          <CardContent className="pt-6">
            <p className="text-destructive">{error}</p>
            <p className="text-muted-foreground mt-2 text-sm">
              週次パイプラインは CLI（
              <code className="bg-muted rounded px-1">
                uv run task analysis:run-weekly-pipeline
              </code>
              ）で実行する。本ページは artifacts/monitoring/mvp_weekly
              の内容を表示する。
            </p>
            <button
              type="button"
              onClick={reload}
              className="text-primary mt-4 text-sm hover:underline"
            >
              再読み込み
            </button>
          </CardContent>
        </Card>
      </div>
    );
  }

  const metricsByBetType = resolveMetricsByBetType(
    progress?.latest_metrics_by_bet_type as
      | Record<string, unknown>
      | null
      | undefined,
    latest?.metrics_by_bet_type as Record<string, unknown> | null | undefined,
  );

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Link
          href="/legacy"
          className="text-muted-foreground hover:text-foreground transition-colors"
        >
          ← トップ
        </Link>
      </div>
      <h1 className="text-2xl font-bold">週次運用状況</h1>

      <V2Cg1ProgressDetailCard
        progress={progress}
        weeklyIncrement={parseCg1WeeklyIncrement(latest)}
      />

      <V2WeeklyRecentActionsCard
        rows={recentActions}
        latestWeekLabel={latestWeekLabel(latest)}
      />

      <V2RollingStabilityCard
        stability={progress?.rolling_stability ?? null}
        cards={rollingCards}
        rows={rollingRows}
      />

      <V2BetTypeMetricsCard metrics={metricsByBetType} />
    </div>
  );
}
