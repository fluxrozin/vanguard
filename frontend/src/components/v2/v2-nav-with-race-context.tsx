"use client";

import { usePathname, useSearchParams } from "next/navigation";
import { useMemo } from "react";
import { V2Nav } from "@/components/v2/v2-nav";
import {
  buildV2RaceListHref,
  detectV2VesselFromRaceDetailPath,
  getV2RaceListPath,
  isV2RaceDetailPath,
} from "@/lib/v2-race-list-href";

type Vessel = "pro" | "play";

interface V2NavWithRaceContextProps {
  vessel: Vessel;
}

/**
 * 出馬表（レース詳細）表示中は、ナビの「レース一覧」リンクに date/course を引き継ぐ。
 */
export function V2NavWithRaceContext({ vessel }: V2NavWithRaceContextProps) {
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const racesHref = useMemo(() => {
    const listPath = getV2RaceListPath(vessel);
    if (!isV2RaceDetailPath(pathname)) {
      return listPath;
    }
    const detailVessel = detectV2VesselFromRaceDetailPath(pathname);
    if (detailVessel !== vessel) {
      return listPath;
    }
    return buildV2RaceListHref(vessel, {
      date: searchParams.get("date") ?? undefined,
      course: searchParams.get("course") ?? undefined,
    });
  }, [pathname, searchParams, vessel]);

  return <V2Nav vessel={vessel} racesHref={racesHref} />;
}
