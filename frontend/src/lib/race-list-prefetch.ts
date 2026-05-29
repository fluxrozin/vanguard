import { format } from "date-fns";

import {
  fetchDefaultRaceDate,
  fetchRaceDates,
  fetchRacesByDate,
} from "@/lib/api-client";

/** レース一覧リンク hover 時に既定日付とレース一覧を先読みする。 */
export function prefetchRaceListData(): void {
  const reference = format(new Date(), "yyyy-MM-dd");
  void fetchDefaultRaceDate(reference).then((row) => {
    void fetchRacesByDate(row.race_date);
  });
  void fetchRaceDates();
}
