type V2Vessel = "pro" | "play";

const RACES_PATH: Record<V2Vessel, string> = {
  pro: "/v2/pro/races",
  play: "/v2/play/races",
};

export function getV2RaceListPath(vessel: V2Vessel): string {
  return RACES_PATH[vessel];
}

export function isV2RaceDetailPath(pathname: string): boolean {
  return /^\/v2\/(?:pro|play)\/race\/[^/]+/.test(pathname);
}

export function detectV2VesselFromRaceDetailPath(
  pathname: string,
): V2Vessel | null {
  if (pathname.startsWith("/v2/play/race/")) return "play";
  if (pathname.startsWith("/v2/pro/race/")) return "pro";
  return null;
}

/**
 * v2 レース一覧 URL。`date` / `course` があればクエリに付与する。
 */
export function buildV2RaceListHref(
  vessel: V2Vessel,
  options?: { date?: string; course?: string },
): string {
  const base = getV2RaceListPath(vessel);
  const p = new URLSearchParams();
  const date = options?.date?.trim();
  const course = options?.course?.trim();
  if (date) p.set("date", date);
  if (course) p.set("course", course);
  const query = p.toString();
  return query ? `${base}?${query}` : base;
}

export function vesselFromRaceBasePath(raceBasePath: string): V2Vessel {
  return raceBasePath.includes("/play/") ? "play" : "pro";
}
