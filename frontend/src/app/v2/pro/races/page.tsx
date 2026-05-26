"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { V2RaceListPage } from "@/components/v2/v2-race-list-page";
import { Button } from "@/components/ui/button";
import { syncProSessionForRoute } from "@/lib/v2-route-guards";

export default function V2ProRacesPage() {
  const router = useRouter();

  useEffect(() => {
    syncProSessionForRoute(router);
  }, [router]);

  return (
    <div className="space-y-4">
      <V2RaceListPage
        title="レース一覧"
        description="予測したいレースを選ぶ。"
        sessionMode="pro"
        vessel="pro"
        buildRaceHref={(raceId, date, courseCd) => {
          const p = new URLSearchParams({ date, course: courseCd });
          return `/v2/pro/race/${raceId}?${p.toString()}`;
        }}
      />
      <div className="flex flex-wrap gap-2">
        <Button variant="outline" size="sm" asChild>
          <Link href="/v2/pro">ホームへ</Link>
        </Button>
      </div>
    </div>
  );
}
