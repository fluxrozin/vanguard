"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { V2RaceListPage } from "@/components/v2/v2-race-list-page";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { usePlaySessionBalance } from "@/lib/use-v2-race-predict";
import { redirectUnlessPlaySession } from "@/lib/v2-route-guards";
import { useV2Session } from "@/lib/use-v2-session";

export default function V2PlayRacesPage() {
  const router = useRouter();
  const session = useV2Session();
  const playSessionId = session?.playSessionId;
  const { remaining, loading } = usePlaySessionBalance(playSessionId);

  useEffect(() => {
    redirectUnlessPlaySession(router);
  }, [router, session]);

  useEffect(() => {
    if (!loading && remaining != null && remaining <= 0) {
      router.replace("/v2/play");
    }
  }, [loading, remaining, router]);

  if (loading) {
    return <Skeleton className="h-40 w-full" />;
  }

  if (remaining != null && remaining <= 0) {
    return (
      <div className="space-y-4">
        <p className="text-sm font-medium text-amber-700">
          予算を使い切った。レース選択はできない。
        </p>
        <Button variant="outline" size="sm" asChild>
          <Link href="/v2/play">残額を確認</Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <V2RaceListPage
        title="レース選択"
        description="予測したいレースを選ぶ。"
        sessionMode="play"
        vessel="play"
        playSessionId={playSessionId}
        buildRaceHref={(raceId, date, courseCd) => {
          const p = new URLSearchParams({ date, course: courseCd });
          return `/v2/play/race/${raceId}?${p.toString()}`;
        }}
        headerExtra={
          remaining != null ? (
            <p className="bg-vg-play-subtle-bg border-vg-play-primary/30 inline-block rounded-md border px-3 py-1.5 text-sm">
              残額:{" "}
              <span className="text-vg-play-accent font-mono font-semibold tabular-nums">
                {remaining.toLocaleString("ja-JP")} 円
              </span>
            </p>
          ) : undefined
        }
      />
      <div className="flex flex-wrap gap-2">
        <Button variant="outline" size="sm" asChild>
          <Link href="/v2/play">残額を確認</Link>
        </Button>
      </div>
    </div>
  );
}
