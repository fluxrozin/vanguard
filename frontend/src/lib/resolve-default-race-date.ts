import { format, isValid, parseISO, startOfDay } from "date-fns";

/** URL の `date` クエリを解釈する。無効・未指定時は null。 */
export function parseRaceDateQueryParam(params: {
  get(name: string): string | null;
}): Date | null {
  const queryDate = params.get("date");
  if (!queryDate) {
    return null;
  }
  const parsed = parseISO(queryDate);
  if (!isValid(parsed)) {
    return null;
  }
  return startOfDay(parsed);
}

/**
 * 出馬表 UI に表示可能な出走馬データがある開催日から、既定表示日を決める。
 * 基準日以降で最も近い日を優先し、なければ基準日より前で最も近い日を返す。
 */
export function resolveDefaultRaceDate(
  availableDates: readonly string[],
  referenceDate: Date = new Date(),
): Date {
  const ref = startOfDay(referenceDate);
  const refStr = format(ref, "yyyy-MM-dd");

  if (availableDates.length === 0) {
    return ref;
  }

  const sorted = [...availableDates].sort();

  const nearestOnOrAfter = sorted.find((d) => d >= refStr);
  if (nearestOnOrAfter) {
    return parseISO(nearestOnOrAfter);
  }

  const nearestBefore = sorted.filter((d) => d < refStr).at(-1);
  if (nearestBefore) {
    return parseISO(nearestBefore);
  }

  return ref;
}
