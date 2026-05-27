import type { PredictionVessel } from "@/lib/prediction-snapshot-client";

type V2Vessel = PredictionVessel;

export const V2_RACE_LIST_PATHS: Record<V2Vessel, string> = {
  pro: "/pro/races",
  play: "/play/races",
};

export function getV2RaceListPath(vessel: V2Vessel): string {
  return V2_RACE_LIST_PATHS[vessel];
}

export function isV2RaceDetailPath(pathname: string): boolean {
  return /^\/(?:pro|play)\/race\/[^/]+/.test(pathname);
}

export function detectV2VesselFromRaceDetailPath(
  pathname: string,
): V2Vessel | null {
  return vesselFromRaceDetailPath(pathname);
}

export function vesselFromRaceDetailPath(pathname: string): V2Vessel | null {
  if (pathname.startsWith("/play/race/")) return "play";
  if (pathname.startsWith("/pro/race/")) return "pro";
  return null;
}

/**
 * レース一覧 URL。`date` / `course` があればクエリに付与する。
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
