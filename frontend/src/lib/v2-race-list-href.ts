export const V2_RACE_LIST_PATH = "/pro/races";

export function getV2RaceListPath(): string {
  return V2_RACE_LIST_PATH;
}

export function isV2RaceDetailPath(pathname: string): boolean {
  return /^\/pro\/race\/[^/]+/.test(pathname);
}

/**
 * レース一覧 URL。`date` / `course` があればクエリに付与する。
 */
export function buildV2RaceListHref(options?: {
  date?: string;
  course?: string;
}): string {
  const p = new URLSearchParams();
  const date = options?.date?.trim();
  const course = options?.course?.trim();
  if (date) p.set("date", date);
  if (course) p.set("course", course);
  const query = p.toString();
  return query ? `${V2_RACE_LIST_PATH}?${query}` : V2_RACE_LIST_PATH;
}
