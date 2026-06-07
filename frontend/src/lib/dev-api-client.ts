"use client";

import type {
  DayDevInvestigationReportResponse,
  DevPredictDryRunRequest,
  DevPredictDryRunResponse,
  DevRaceSummaryResponse,
  RaceDevInspectionResponse,
  WeeklyNoBetDrilldownResponse,
} from "@/lib/dev-inspection-types";
import { DEV_DEBUG_HEADER } from "@/lib/api-client";

const API_BASE =
  process.env.NODE_ENV === "production"
    ? (process.env.NEXT_PUBLIC_API_URL ?? "/api")
    : "/api";

function devFetchInit(init?: RequestInit): RequestInit {
  const headers = new Headers(init?.headers ?? undefined);
  headers.set(DEV_DEBUG_HEADER, "1");
  return { ...init, headers };
}

async function devFetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, devFetchInit(init));
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Dev API error ${res.status}`);
  }
  return (await res.json()) as T;
}

export interface FetchRaceDevInspectionOptions {
  /** 未指定時は API が最新予測を採用する */
  predictionVersion?: string | null;
}

export function fetchRaceDevInspection(
  raceId: string,
  options?: FetchRaceDevInspectionOptions,
): Promise<RaceDevInspectionResponse> {
  const version = options?.predictionVersion?.trim();
  const query = version
    ? `?prediction_version=${encodeURIComponent(version)}`
    : "";
  return devFetchJson<RaceDevInspectionResponse>(
    `/dev/races/${encodeURIComponent(raceId)}/inspection${query}`,
  );
}

export function postRacePredictDryRun(
  raceId: string,
  body: DevPredictDryRunRequest,
): Promise<DevPredictDryRunResponse> {
  return devFetchJson<DevPredictDryRunResponse>(
    `/dev/races/${encodeURIComponent(raceId)}/predict-dry-run`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    },
  );
}

export function fetchDevRaceSummaries(
  date: string,
): Promise<DevRaceSummaryResponse> {
  return devFetchJson<DevRaceSummaryResponse>(
    `/dev/races/summary?date=${encodeURIComponent(date)}`,
  );
}

export function fetchDayDevInvestigationReport(
  date: string,
): Promise<DayDevInvestigationReportResponse> {
  return devFetchJson<DayDevInvestigationReportResponse>(
    `/dev/races/investigation-report?date=${encodeURIComponent(date)}`,
  );
}

export function fetchWeeklyNoBetDrilldown(
  weekLabel: string,
): Promise<WeeklyNoBetDrilldownResponse> {
  return devFetchJson<WeeklyNoBetDrilldownResponse>(
    `/dev/monitoring/weekly-no-bet-races?week_label=${encodeURIComponent(weekLabel)}`,
  );
}

export async function copyInvestigationBundle(
  bundle: Record<string, unknown>,
): Promise<void> {
  await navigator.clipboard.writeText(JSON.stringify(bundle, null, 2));
}
