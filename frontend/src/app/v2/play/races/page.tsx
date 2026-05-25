"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { V2RaceListPage } from "@/components/v2/v2-race-list-page";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { usePlaySessionBalance } from "@/lib/use-v2-race-predict";
import { useV2Session } from "@/lib/use-v2-session";

export default function V2PlayRacesPage() {
  const router = useRouter();
  const session = useV2Session();
  const playSessionId = session?.playSessionId;
  const { remaining, loading } = usePlaySessionBalance(playSessionId);

  useEffect(() => {
    if (!session || session.vessel !== "play" || !session.playSessionId) {
      router.replace("/v2");
    }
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
          残額 0 —
          次レースへ進めない。セッション終了またはリチャージが必要である。
        </p>
        <Button variant="outline" size="sm" asChild>
          <Link href="/v2/play">PLAY セッションへ</Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <V2RaceListPage
        title="PLAY レース選択"
        description="使い切りセッション中のレース選択。残額 0 で自動終了する。"
        buildRaceHref={(raceId, date, courseCd) => {
          const p = new URLSearchParams({ date, course: courseCd });
          return `/v2/play/race/${raceId}?${p.toString()}`;
        }}
        headerExtra={
          remaining != null ? (
            <p className="text-sm tabular-nums">
              残額:{" "}
              <span className="font-semibold">
                {remaining.toLocaleString("ja-JP")} 円
              </span>
            </p>
          ) : undefined
        }
      />
      <div className="flex flex-wrap gap-2">
        <Button variant="outline" size="sm" asChild>
          <Link href="/v2/play">PLAY セッション</Link>
        </Button>
      </div>
    </div>
  );
}
