"use client";

import { V2RaceListPage } from "@/components/v2/v2-race-list-page";

export default function DevProRacesPage() {
  return (
    <V2RaceListPage
      title="レース一覧（Dev）"
      description="Dev 用レース一覧。mutation はレース詳細では不可。"
      sessionMode="pro"
      showDevFilters
      buildRaceHref={(raceId, date, courseCd) => {
        const p = new URLSearchParams({ date, course: courseCd });
        return `/dev/pro/race/${raceId}?${p.toString()}`;
      }}
    />
  );
}
