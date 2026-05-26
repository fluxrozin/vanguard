"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Coins, Sparkles } from "lucide-react";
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
import { useV2Session } from "@/lib/use-v2-session";
import type { PlaySessionRecord } from "@/lib/types";

/**
 * Stage 3b §5.3: PLAY 設定はコーラル基調で initial_budget_jpy 等を読取専用表示する。
 * ポートフォリオ設定は本格運用専用である。
 */
export default function V2PlaySettingsPage() {
  const session = useV2Session();
  const playSessionId = session?.playSessionId;
  const [record, setRecord] = useState<PlaySessionRecord | null>(null);
  const [fetchResolved, setFetchResolved] = useState(false);

  useEffect(() => {
    if (!playSessionId) {
      return;
    }
    let cancelled = false;
    void fetchPlaySession(playSessionId)
      .then((data) => {
        if (!cancelled) {
          setRecord(data);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setRecord(null);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setFetchResolved(true);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [playSessionId]);

  const loading = useMemo(
    () => Boolean(playSessionId) && !fetchResolved,
    [playSessionId, fetchResolved],
  );

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <div className="bg-vg-play-subtle-bg md:border-vg-play-primary/30 -mx-4 px-4 py-5 md:mx-0 md:rounded-2xl md:border md:px-6">
        <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
          <Sparkles aria-hidden="true" className="text-vg-play-accent size-6" />
          設定
        </h1>
        <p className="text-muted-foreground mt-1 text-xs">
          遊びモードでは今日の予算だけを使う。詳細な調整は本格運用設定で行う。
        </p>
      </div>

      {loading ? (
        <Skeleton className="h-32 w-full" />
      ) : record ? (
        <Card className="border-vg-play-primary/30">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Coins
                aria-hidden="true"
                className="text-vg-play-accent size-5"
              />
              今日のセッション
            </CardTitle>
            <CardDescription>
              開始時予算と現在の残額（編集はできない）
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <p className="text-muted-foreground text-xs">開始時予算</p>
                <p className="font-mono text-2xl font-semibold tabular-nums">
                  {record.initial_budget_jpy.toLocaleString("ja-JP")} 円
                </p>
              </div>
              <div>
                <p className="text-muted-foreground text-xs">残額</p>
                <p className="text-vg-play-accent font-mono text-2xl font-semibold tabular-nums">
                  {record.remaining_budget_jpy.toLocaleString("ja-JP")} 円
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">セッション情報なし</CardTitle>
            <CardDescription>
              遊びモードがまだ開始されていない、または取得できなかった。
            </CardDescription>
          </CardHeader>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">利用できない</CardTitle>
          <CardDescription>
            ポートフォリオ設定は本格運用専用である。遊びモードでは今日の予算だけを使う。
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          <Button variant="play" size="sm" asChild>
            <Link href="/v2/play">残額へ戻る</Link>
          </Button>
          <Button variant="ghost" size="sm" asChild>
            <Link href="/v2/pro">本格ホームへ</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
