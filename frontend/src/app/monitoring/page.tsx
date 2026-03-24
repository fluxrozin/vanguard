"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  fetchWeeklyLatest,
  fetchWeeklyProgress,
  type WeeklyProgressSummary,
} from "@/lib/api-client";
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

export default function MonitoringPage() {
  const [progress, setProgress] = useState<WeeklyProgressSummary | null>(null);
  const [latest, setLatest] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [p, l] = await Promise.all([
        fetchWeeklyProgress(),
        fetchWeeklyLatest(),
      ]);
      setProgress(p);
      setLatest(l);
    } catch (e) {
      setError(e instanceof Error ? e.message : "データの取得に失敗した");
      setProgress(null);
      setLatest(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-4">
          <Link
            href="/"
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
            href="/"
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
              onClick={load}
              className="text-primary mt-4 text-sm hover:underline"
            >
              再読み込み
            </button>
          </CardContent>
        </Card>
      </div>
    );
  }

  const opRec =
    latest && "operation_recommendation" in latest
      ? (latest.operation_recommendation as {
          action?: string;
          reason?: string;
          recommended_bet_size_scale?: number;
        })
      : null;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Link
          href="/"
          className="text-muted-foreground hover:text-foreground transition-colors"
        >
          ← トップ
        </Link>
      </div>
      <h1 className="text-2xl font-bold">週次運用状況</h1>

      <Card>
        <CardHeader>
          <CardTitle>CG1 進捗</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <p className="text-muted-foreground text-sm">
            累積件数: {progress?.cg1_cumulative_n_bets ?? "-"} /{" "}
            {progress?.cg1_target_n_bets ?? "-"}（目標）
          </p>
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
          <CardTitle>直近の推奨アクション</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {opRec ? (
            <>
              <p>
                {formatRecommendation(
                  opRec.action ?? "",
                  opRec.reason ?? undefined,
                )}
              </p>
              {opRec.recommended_bet_size_scale != null && (
                <p className="text-muted-foreground text-sm">
                  推奨 bet_size_scale: {opRec.recommended_bet_size_scale}
                </p>
              )}
            </>
          ) : progress ? (
            <>
              <p>
                {formatRecommendation(
                  progress.latest_rollback_status ?? "不明",
                  progress.latest_rollback_reason ?? undefined,
                )}
              </p>
              {progress.latest_guardrail_triggered && (
                <p className="text-sm text-amber-600">
                  ガードレール発動: {progress.latest_guardrail_reasons ?? ""}
                </p>
              )}
            </>
          ) : (
            <p className="text-muted-foreground">データなし</p>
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

      <Card>
        <CardHeader>
          <CardTitle>補足</CardTitle>
        </CardHeader>
        <CardContent className="text-muted-foreground space-y-2 text-sm">
          <p>
            週次パイプライン・shadow 監査の実行は CLI を正本とする。手順は
            <code className="bg-muted rounded px-1">
              docs/analysis/operations-guide.md
            </code>
            を参照する。
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
