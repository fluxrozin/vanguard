"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { V2RaceListPage } from "@/components/v2/v2-race-list-page";
import { Button } from "@/components/ui/button";
import { readV2Session } from "@/lib/v2-session";

export default function V2ProRacesPage() {
  const router = useRouter();

  useEffect(() => {
    const session = readV2Session();
    if (!session || session.vessel !== "pro") {
      router.replace("/v2");
    }
  }, [router]);

  return (
    <div className="space-y-4">
      <V2RaceListPage
        title="PRO レース一覧"
        description="本格モードのレース選択。理由ラベルのみ表示する 3 層 UX へ進む。"
        buildRaceHref={(raceId, date, courseCd) => {
          const p = new URLSearchParams({ date, course: courseCd });
          return `/v2/pro/race/${raceId}?${p.toString()}`;
        }}
      />
      <div className="flex flex-wrap gap-2">
        <Button variant="outline" size="sm" asChild>
          <Link href="/v2/pro">PRO ダッシュボード</Link>
        </Button>
      </div>
    </div>
  );
}
