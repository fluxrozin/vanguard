import { format } from "date-fns";

import {
  fetchDefaultRaceDate,
  fetchRaceDates,
  fetchRacesByDate,
} from "@/lib/api-client";

let warmScheduled = false;

/**
 * レース一覧表示に必要な API を先読みする。
 * レイアウト初回マウントとナビ hover で共有し、read cache の inflight dedupe で重複取得を抑える。
 */
export function warmRaceListCache(): void {
  if (warmScheduled) {
    return;
  }
  warmScheduled = true;

  const reference = format(new Date(), "yyyy-MM-dd");
  void fetchRaceDates();
  void fetchDefaultRaceDate(reference).then((row) => {
    void fetchRacesByDate(row.race_date);
  });
}
