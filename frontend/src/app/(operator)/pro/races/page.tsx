"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { V2RaceListPage } from "@/components/v2/v2-race-list-page";
import { syncProSessionForRoute } from "@/lib/v2-route-guards";

export default function V2ProRacesPage() {
  const router = useRouter();

  useEffect(() => {
    syncProSessionForRoute(router);
  }, [router]);

  return (
    <V2RaceListPage
      title="レース一覧"
      description="予測したいレースを選ぶ。"
      sessionMode="pro"
      buildRaceHref={(raceId, date, courseCd) => {
        const p = new URLSearchParams({ date, course: courseCd });
        return `/pro/race/${raceId}?${p.toString()}`;
      }}
    />
  );
}
