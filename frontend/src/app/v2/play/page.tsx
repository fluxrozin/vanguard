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
import { clearV2Session, readV2Session } from "@/lib/v2-session";

export default function V2PlayHubPage() {
  const router = useRouter();
  const [record, setRecord] = useState<PlaySessionRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const session = readV2Session();
    if (!session || session.vessel !== "play" || !session.playSessionId) {
      router.replace("/v2");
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
      .catch((e) => {
        if (!canceled) {
          setError(e instanceof Error ? e.message : "セッション取得に失敗した");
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
      <h1 className="text-2xl font-bold tracking-tight">PLAY セッション</h1>

      {error && <p className="text-destructive text-sm">{error}</p>}

      {record && (
        <Card>
          <CardHeader>
            <CardTitle>残額</CardTitle>
            <CardDescription>
              内部 1 レース予算は非表示。残額 0 で次レースへ進めない（終了 or
              リチャージは続きで実装）。
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <p className="text-3xl font-semibold tabular-nums">
              {record.remaining_budget_jpy.toLocaleString("ja-JP")} 円
            </p>
            <p className="text-muted-foreground text-sm">
              開始予算: {record.initial_budget_jpy.toLocaleString("ja-JP")} 円
            </p>
            {ended && (
              <p className="text-sm font-medium text-amber-700">
                残額 0 — セッション終了。次レースへ進めない。
              </p>
            )}
          </CardContent>
        </Card>
      )}

      {ended && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">セッション終了</CardTitle>
            <CardDescription>
              残額 0 のため PLAY セッションは終了した。モード選択へ戻り PRO
              または新しい PLAY を宣言できる。
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            <Button
              variant="default"
              size="sm"
              onClick={() => {
                clearV2Session();
                router.replace("/v2");
              }}
            >
              モード選択へ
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
        <Button variant="ghost" size="sm" asChild>
          <Link href="/v2">モード選択へ</Link>
        </Button>
      </div>
    </div>
  );
}
