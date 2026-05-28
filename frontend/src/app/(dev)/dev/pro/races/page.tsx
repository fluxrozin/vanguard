"use client";

import Link from "next/link";

import { V2RaceListPage } from "@/components/v2/v2-race-list-page";
import { Button } from "@/components/ui/button";

export default function DevProRacesPage() {
  return (
    <div className="space-y-4">
      <V2RaceListPage
        title="レース一覧（Dev）"
        description="Dev 用レース一覧。mutation はレース詳細では不可。"
        sessionMode="pro"
        buildRaceHref={(raceId, date, courseCd) => {
          const p = new URLSearchParams({ date, course: courseCd });
          return `/dev/pro/race/${raceId}?${p.toString()}`;
        }}
      />
      <div className="flex flex-wrap gap-2 px-4 md:px-0">
        <Button variant="outline" size="sm" asChild>
          <Link href="/dev/pro">ダッシュボードへ</Link>
        </Button>
      </div>
    </div>
  );
}
