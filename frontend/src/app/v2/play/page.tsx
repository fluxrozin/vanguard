"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { fetchPlaySession } from "@/lib/api-client";
import type { PlaySessionRecord } from "@/lib/types";
import {
  redirectUnlessPlaySession,
  returnToProHome,
} from "@/lib/v2-route-guards";
import { readV2Session } from "@/lib/v2-session";

export default function V2PlayHubPage() {
  const router = useRouter();
  const [record, setRecord] = useState<PlaySessionRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!redirectUnlessPlaySession(router)) {
      return;
    }
    const session = readV2Session();
    if (!session?.playSessionId) {
      return;
    }
    let canceled = false;
    void fetchPlaySession(session.playSessionId)
      .then((data) => {
        if (!canceled) {
          setRecord(data);
          setError(null);
        }
      })
      .catch(() => {
        if (!canceled) {
          setError("残額を取得できなかった");
          setRecord(null);
        }
      })
      .finally(() => {
        if (!canceled) {
          setLoading(false);
        }
      });
    return () => {
      canceled = true;
    };
  }, [router]);

  if (loading) {
    return <Skeleton className="h-40 w-full max-w-lg" />;
  }

  const ended = record != null && record.remaining_budget_jpy <= 0;

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <h1 className="text-2xl font-bold tracking-tight">遊びモード</h1>

      {error && (
        <p className="text-destructive text-sm">
          残額を取得できなかった。時間をおいて再度お試しください。
        </p>
      )}

      {record && (
        <Card>
          <CardHeader>
            <CardTitle>残額</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <p className="text-3xl font-semibold tabular-nums">
              {record.remaining_budget_jpy.toLocaleString("ja-JP")} 円
            </p>
            <p className="text-muted-foreground text-sm">
              開始時: {record.initial_budget_jpy.toLocaleString("ja-JP")} 円
            </p>
            {ended && (
              <p className="text-sm font-medium text-amber-700">
                予算を使い切った。レース選択はできない。
              </p>
            )}
          </CardContent>
        </Card>
      )}

      {ended && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">今日の遊びは終了</CardTitle>
            <CardDescription>
              残額が 0
              円になった。本格運用に戻るか、本格ホームから新しい予算で遊びモードを始められる。
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button
              variant="default"
              size="sm"
              onClick={() => returnToProHome(router)}
            >
              本格運用に戻る
            </Button>
          </CardContent>
        </Card>
      )}

      <div className="flex flex-wrap gap-2">
        {!ended && (
          <Button variant="default" size="sm" asChild>
            <Link href="/v2/play/races">レース選択</Link>
          </Button>
        )}
      </div>
    </div>
  );
}
