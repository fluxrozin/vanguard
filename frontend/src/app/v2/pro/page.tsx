"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { V2AutoHaltCard } from "@/components/v2/v2-auto-halt-card";
import { V2HitRateContextCard } from "@/components/v2/v2-hit-rate-context-card";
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
import {
  fetchWeeklyLatest,
  fetchWeeklyProgress,
  fetchWeeklyRecentActions,
  type WeeklyProgressSummary,
  type WeeklyRecentActionRow,
} from "@/lib/api-client";
import { PlayModeStartDialog } from "@/components/v2/play-mode-start-dialog";
import {
  parseAutoHaltFromLatest,
  parseHitRateContextFromLatest,
} from "@/lib/v2-monitoring";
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

export default function V2ProDashboardPage() {
  const router = useRouter();
  const [progress, setProgress] = useState<WeeklyProgressSummary | null>(null);
  const [latest, setLatest] = useState<Record<string, unknown> | null>(null);
  const [recentRow, setRecentRow] = useState<WeeklyRecentActionRow | null>(
    null,
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    syncProSessionForRoute(router);
  }, [router]);

  const reload = useCallback(() => {
    setLoading(true);
    setError(null);
    void Promise.all([
      fetchWeeklyProgress(),
      fetchWeeklyLatest(),
      fetchWeeklyRecentActions(),
    ])
      .then(([p, l, actions]) => {
        setProgress(p);
        setLatest(l);
        setRecentRow(actions.rows?.[0] ?? null);
      })
      .catch((e) => {
        setError(e instanceof Error ? e.message : "データの取得に失敗した");
        setProgress(null);
        setLatest(null);
        setRecentRow(null);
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
    ])
      .then(([p, l, actions]) => {
        if (canceled) {
          return;
        }
        setProgress(p);
        setLatest(l);
        setRecentRow(actions.rows?.[0] ?? null);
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
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <h1 className="text-2xl font-bold tracking-tight">本格ホーム</h1>
          <p className="text-muted-foreground text-sm">
            週次サマリと shrink フェーズ（数値は非表示・フェーズ名のみ）
          </p>
        </div>
        <ShrinkPhaseIndicator input={shrinkInput} className="text-sm" />
      </div>

      {error && (
        <Card className="border-destructive">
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

      <V2AutoHaltCard snapshot={autoHalt} />

      <V2HitRateContextCard snapshot={hitRateContext} />

      <Card>
        <CardHeader>
          <CardTitle>週次サマリ（CG-1）</CardTitle>
          <CardDescription>
            旧 /monitoring の PRO 向け要約。詳細は Stage 2 続きで拡張する。
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <p>
            累積 n_bets: {progress?.cg1_cumulative_n_bets ?? "—"} /{" "}
            {progress?.cg1_target_n_bets ?? "—"}
          </p>
          {progress?.cg1_progress_rate != null && (
            <p>達成率: {(progress.cg1_progress_rate * 100).toFixed(1)}%</p>
          )}
          {progress?.latest_no_bet_rate != null && (
            <p>
              直近見送り率: {(progress.latest_no_bet_rate * 100).toFixed(1)}%
            </p>
          )}
          {progress?.latest_rollback_status && (
            <p>ロールバック状態: {progress.latest_rollback_status}</p>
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
          <CardTitle>直近週の推奨アクション</CardTitle>
        </CardHeader>
        <CardContent className="text-sm">
          {recentRow ? (
            <p>
              {recentRow.week_label ?? "—"}: {recentRow.action ?? "—"}
              {recentRow.reason ? `（${recentRow.reason}）` : ""}
            </p>
          ) : (
            <p className="text-muted-foreground">データなし</p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>導線</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          <Button variant="default" size="sm" asChild>
            <Link href="/v2/pro/races">レース一覧</Link>
          </Button>
          <Button variant="outline" size="sm" asChild>
            <Link href="/v2/pro/settings">設定</Link>
          </Button>
          <PlayModeStartDialog />
        </CardContent>
      </Card>
    </div>
  );
}
