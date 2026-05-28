"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { V2BetTypeMetricsCard } from "@/components/v2/v2-bet-type-metrics-card";
import { V2RollingStabilityCard } from "@/components/v2/v2-rolling-stability-card";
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
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

function formatRecommendation(action: string, reason?: string): string {
  const labels: Record<string, string> = {
    continue: "継続",
    stop: "停止",
    reduce: "減額",
  };
  const label = labels[action] ?? action;
  return reason ? `${label}（${reason}）` : label;
}

function actionToneClass(action?: string | null): string {
  if (action === "continue") {
    return "bg-emerald-100 text-emerald-800";
  }
  if (action === "reduce") {
    return "bg-amber-100 text-amber-800";
  }
  if (action === "stop") {
    return "bg-red-100 text-red-800";
  }
  return "bg-muted text-muted-foreground";
}

function toNumber(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === "string") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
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

  const latestNBets =
    latest && "n_bets" in latest ? toNumber(latest.n_bets) : null;
  const latestCg1Eligible =
    latest &&
    "cg1_count_eligible" in latest &&
    typeof latest.cg1_count_eligible === "boolean"
      ? latest.cg1_count_eligible
      : null;
  const latestIncrement =
    latestCg1Eligible === true && latestNBets != null
      ? Math.max(0, Math.trunc(latestNBets))
      : 0;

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

      <Card>
        <CardHeader>
          <CardTitle>Conditional Go #1（件数蓄積）達成度</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <p className="text-muted-foreground text-sm">
            累積 n_bets の達成状況（CG-1）
          </p>
          <p className="text-muted-foreground text-sm">
            累積件数: {progress?.cg1_cumulative_n_bets ?? "-"} /{" "}
            {progress?.cg1_target_n_bets ?? "-"}（目標）
          </p>
          {latestNBets != null && latestCg1Eligible != null && (
            <p className="text-sm">
              今週増分: +{latestIncrement}
              {latestCg1Eligible ? "（加算対象）" : "（加算対象外）"}
            </p>
          )}
          {progress?.cg1_progress_rate != null && (
            <p className="text-sm">
              達成率: {(progress.cg1_progress_rate * 100).toFixed(1)}%
            </p>
          )}
          {progress?.generated_at && (
            <p className="text-muted-foreground text-xs">
              更新: {progress.generated_at}
            </p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>推奨アクション推移（直近5週）</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {recentActions.length === 0 ? (
            <p className="text-muted-foreground">データなし</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-left">
                    <th className="pr-4 pb-2 font-medium">週</th>
                    <th className="pr-4 pb-2 font-medium">推奨アクション</th>
                    <th className="pr-4 pb-2 text-right font-medium">
                      bet_size_scale
                    </th>
                    <th className="pb-2 font-medium">ガードレール</th>
                  </tr>
                </thead>
                <tbody>
                  {recentActions.map((row, index) => (
                    <tr
                      key={`${row.week_label ?? "unknown"}-${index}`}
                      className="border-b last:border-0"
                    >
                      <td className="py-1.5 pr-4 tabular-nums">
                        {row.week_label ?? "-"}
                      </td>
                      <td className="py-1.5 pr-4">
                        <span
                          className={`inline-flex rounded px-2 py-0.5 text-xs font-medium ${actionToneClass(row.action)}`}
                        >
                          {formatRecommendation(
                            row.action ?? "不明",
                            row.reason ?? undefined,
                          )}
                        </span>
                      </td>
                      <td className="py-1.5 pr-4 text-right tabular-nums">
                        {row.recommended_bet_size_scale != null
                          ? row.recommended_bet_size_scale
                          : "—"}
                      </td>
                      <td
                        className={`py-1.5 ${
                          row.guardrail_triggered
                            ? "text-amber-600"
                            : "text-muted-foreground"
                        }`}
                      >
                        {row.guardrail_triggered
                          ? `発動: ${row.guardrail_reasons ?? ""}`
                          : "なし"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {latest &&
            "week_label" in latest &&
            latest.week_label != null &&
            typeof latest.week_label === "string" && (
              <p className="text-muted-foreground text-xs">
                対象週: {latest.week_label}
              </p>
            )}
        </CardContent>
      </Card>

      <V2RollingStabilityCard
        stability={progress?.rolling_stability ?? null}
        cards={rollingCards}
        rows={rollingRows}
      />

      <V2BetTypeMetricsCard metrics={metricsByBetType} />
    </div>
  );
}
