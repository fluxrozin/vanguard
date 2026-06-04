"use client";

import { usePathname, useSearchParams } from "next/navigation";
import { useMemo } from "react";
import { V2Nav } from "@/components/v2/v2-nav";
import {
  buildV2RaceListHref,
  getV2RaceListPath,
  isV2RaceDetailPath,
} from "@/lib/v2-race-list-href";

/**
 * 出馬表（レース詳細）表示中は、ナビの「レース一覧」リンクに date/course を引き継ぐ。
 */
export function V2NavWithRaceContext() {
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const racesHref = useMemo(() => {
    const listPath = getV2RaceListPath();
    if (!isV2RaceDetailPath(pathname)) {
      return listPath;
    }
    return buildV2RaceListHref({
      date: searchParams.get("date") ?? undefined,
      course: searchParams.get("course") ?? undefined,
    });
  }, [pathname, searchParams]);

  return <V2Nav racesHref={racesHref} />;
}
