"use client";

import { useEffect } from "react";
import { V2RaceListPage } from "@/components/v2/v2-race-list-page";
import { syncProSessionForRoute } from "@/lib/v2-route-guards";

export default function V2ProRacesPage() {
  useEffect(() => {
    syncProSessionForRoute();
  }, []);

  return (
    <V2RaceListPage
      title="レース一覧"
      description="予測したいレースを選ぶ。"
      buildRaceHref={(raceId, date, courseCd) => {
        const p = new URLSearchParams({ date, course: courseCd });
        return `/pro/race/${raceId}?${p.toString()}`;
      }}
    />
  );
}
