"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Sparkles, Wallet } from "lucide-react";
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
      {/* Stage 3b §5.3: PLAY ハブはコーラル基調ヘッダ帯 + 残額 text-3xl */}
      <div className="bg-vg-play-subtle-bg md:border-vg-play-primary/30 -mx-4 px-4 py-5 md:mx-0 md:rounded-2xl md:border md:px-6">
        <h1 className="text-vg-play-on-primary flex items-center gap-2 text-2xl font-bold tracking-tight">
          <Sparkles aria-hidden="true" className="text-vg-play-accent size-6" />
          遊びモード
        </h1>
        <p className="text-muted-foreground mt-1 text-xs">
          遊びモードの記録は本格運用の成績には含まれない。
        </p>
      </div>

      {error && (
        <p className="text-destructive text-sm">
          残額を取得できなかった。時間をおいて再度お試しください。
        </p>
      )}

      {record && (
        <Card className="border-vg-play-primary/30">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Wallet
                aria-hidden="true"
                className="text-vg-play-accent size-5"
              />
              残額
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <p className="text-vg-play-accent font-mono text-3xl font-semibold tabular-nums">
              {record.remaining_budget_jpy.toLocaleString("ja-JP")} 円
            </p>
            <p className="text-muted-foreground font-mono text-sm tabular-nums">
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
          <Button variant="play" size="sm" asChild>
            <Link href="/v2/play/races">レース選択</Link>
          </Button>
        )}
      </div>
    </div>
  );
}
