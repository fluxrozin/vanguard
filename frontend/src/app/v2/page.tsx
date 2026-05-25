"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { startPlaySession } from "@/lib/api-client";
import {
  clearV2Session,
  declarePlaySession,
  declareProSession,
  readV2Session,
  type V2SessionState,
} from "@/lib/v2-session";

export default function V2ModeSelectionPage() {
  const router = useRouter();
  const [session, setSession] = useState<V2SessionState | null>(() =>
    typeof window === "undefined" ? null : readV2Session(),
  );
  const [playBudget, setPlayBudget] = useState("5000");
  const [playLoading, setPlayLoading] = useState(false);
  const [playError, setPlayError] = useState<string | null>(null);

  const handlePro = useCallback(() => {
    const next = declareProSession();
    setSession(next);
    router.push("/v2/pro");
  }, [router]);

  const handlePlayStart = useCallback(() => {
    const budget = Number.parseInt(playBudget, 10);
    if (!Number.isFinite(budget) || budget < 100) {
      setPlayError("予算は 100 円以上の整数で入力すること");
      return;
    }
    setPlayLoading(true);
    setPlayError(null);
    void startPlaySession({ initial_budget_jpy: budget })
      .then((record) => {
        const next = declarePlaySession(record.session_id);
        setSession(next);
        router.push("/v2/play");
      })
      .catch((e) => {
        setPlayError(
          e instanceof Error ? e.message : "PLAY セッション開始に失敗した",
        );
      })
      .finally(() => {
        setPlayLoading(false);
      });
  }, [playBudget, router]);

  const handleClearSession = useCallback(() => {
    clearV2Session();
    setSession(null);
    setPlayError(null);
  }, []);

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="space-y-2">
        <h1 className="text-2xl font-bold tracking-tight">セッション宣言</h1>
        <p className="text-muted-foreground text-sm">
          本日の運用意図を PRO（本格）または
          PLAY（使い切り）で宣言する。セッション中の vessel 切替は原則禁止（次回
          Stage 2 で確認モーダルを実装）。
        </p>
      </div>

      {session && (
        <Card className="border-primary/30">
          <CardHeader className="pb-2">
            <CardTitle className="text-base">宣言済みセッション</CardTitle>
            <CardDescription>
              {session.vessel === "pro"
                ? "PRO 本格モード"
                : `PLAY（session: ${session.playSessionId ?? "—"}）`}
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" onClick={handleClearSession}>
              宣言を解除
            </Button>
            {session.vessel === "pro" ? (
              <Button size="sm" asChild>
                <Link href="/v2/pro">PRO ダッシュボードへ</Link>
              </Button>
            ) : (
              <Button size="sm" asChild>
                <Link href="/v2/play">PLAY へ</Link>
              </Button>
            )}
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>PRO</CardTitle>
            <CardDescription>
              週次サマリ・採用ゲート・本格統計。内部数値は隠し、理由ラベルのみ表示する。
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button className="w-full" onClick={handlePro}>
              PRO で開始
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>PLAY</CardTitle>
            <CardDescription>
              今日の使い切り予算のみ。残額 0
              で自動終了（レース画面は続きで実装）。
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <label className="block text-sm">
              <span className="text-muted-foreground mb-1 block">
                今日の総額（円）
              </span>
              <input
                type="number"
                min={100}
                step={100}
                value={playBudget}
                onChange={(e) => setPlayBudget(e.target.value)}
                className="border-input bg-background w-full rounded-md border px-3 py-2 text-sm"
              />
            </label>
            {playError && (
              <p className="text-destructive text-sm">{playError}</p>
            )}
            <Button
              className="w-full"
              variant="secondary"
              disabled={playLoading}
              onClick={handlePlayStart}
            >
              {playLoading ? "開始中…" : "PLAY で開始"}
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
