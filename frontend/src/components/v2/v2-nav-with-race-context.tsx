"use client";

import { usePathname, useSearchParams } from "next/navigation";
import { useMemo } from "react";
import { V2Nav } from "@/components/v2/v2-nav";
import { useRaceListContext } from "@/lib/race-list-context";
import {
  buildV2RaceListHref,
  getV2RaceListPath,
  isV2RaceDetailPath,
} from "@/lib/v2-race-list-href";

/**
 * 出馬表（レース詳細）表示中は、ナビの「レース一覧」リンクに date/course を引き継ぐ。
 * 他画面から戻る場合は sessionStorage に保持した直近の一覧コンテキストを使う。
 */
export function V2NavWithRaceContext() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const persistedContext = useRaceListContext();

  const racesHref = useMemo(() => {
    const listPath = getV2RaceListPath();
    const date = searchParams.get("date")?.trim();
    const course = searchParams.get("course")?.trim();

    if (date) {
      return buildV2RaceListHref({ date, course: course || undefined });
    }

    if (isV2RaceDetailPath(pathname)) {
      return buildV2RaceListHref({
        course: course || undefined,
      });
    }

    if (persistedContext) {
      return buildV2RaceListHref(persistedContext);
    }

    return listPath;
  }, [pathname, searchParams, persistedContext]);

  return <V2Nav racesHref={racesHref} />;
}
