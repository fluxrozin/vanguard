import type { RaceDate, RaceDetail, RaceSummary } from "./types";

const API_BASE =
  process.env.NODE_ENV === "production"
    ? (process.env.NEXT_PUBLIC_API_URL ?? "/api")
    : "/api";

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export function fetchRaceDates(): Promise<RaceDate[]> {
  return fetchJson<RaceDate[]>("/races/dates");
}

export function fetchRacesByDate(date: string): Promise<RaceSummary[]> {
  return fetchJson<RaceSummary[]>(`/races?date=${date}`);
}

export function fetchRaceDetail(raceId: string): Promise<RaceDetail> {
  return fetchJson<RaceDetail>(`/races/${raceId}`);
}
