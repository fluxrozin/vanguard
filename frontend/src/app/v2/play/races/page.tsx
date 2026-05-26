"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { V2RaceListPage } from "@/components/v2/v2-race-list-page";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useV2PlaySession } from "@/lib/v2-play-session-context";
import {
  redirectUnlessPlaySession,
  returnToProHome,
} from "@/lib/v2-route-guards";
import { useV2Session } from "@/lib/use-v2-session";

export default function V2PlayRacesPage() {
  const router = useRouter();
  const session = useV2Session();
  const playSessionId = session?.playSessionId;
  const { remaining, loading } = useV2PlaySession();

  useEffect(() => {
    redirectUnlessPlaySession(router);
  }, [router, session]);

  if (loading) {
    return <Skeleton className="h-40 w-full" />;
  }

  if (remaining != null && remaining <= 0) {
    return (
      <div className="space-y-4 px-4 md:px-0">
        <p className="text-sm font-medium text-amber-700">
          予算を使い切った。レース選択はできない。
        </p>
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={() => returnToProHome(router)}
        >
          本格運用に戻る
        </Button>
      </div>
    );
  }

  return (
    <V2RaceListPage
      title="レース選択"
      description="予測したいレースを選ぶ。"
      sessionMode="play"
      playSessionId={playSessionId}
      buildRaceHref={(raceId, date, courseCd) => {
        const p = new URLSearchParams({ date, course: courseCd });
        return `/v2/play/race/${raceId}?${p.toString()}`;
      }}
    />
  );
}
