import type {
  ApiErrorDetail,
  JobStatusResponse,
  LatestPredictionResponse,
  PredictRaceAccepted,
  PredictRaceRequestInput,
  PredictRaceRequest,
  RaceDate,
  RaceDetail,
  RaceSummary,
  RefreshRaceResponse,
} from "./types";

const API_BASE =
  process.env.NODE_ENV === "production"
    ? (process.env.NEXT_PUBLIC_API_URL ?? "/api")
    : "/api";

type ApiErrorResponseBody =
  | { detail?: ApiErrorDetail | string }
  | {
      code?: string;
      message?: string;
      details?: Record<string, string | number | boolean | null>;
    };

function isApiErrorDetail(value: unknown): value is ApiErrorDetail {
  if (!value || typeof value !== "object") {
    return false;
  }
  const candidate = value as Partial<ApiErrorDetail>;
  return (
    typeof candidate.code === "string" && typeof candidate.message === "string"
  );
}

export class ApiClientError extends Error {
  readonly status: number;
  readonly statusText: string;
  readonly detail: ApiErrorDetail | null;

  constructor(params: {
    status: number;
    statusText: string;
    message: string;
    detail: ApiErrorDetail | null;
  }) {
    super(params.message);
    this.name = "ApiClientError";
    this.status = params.status;
    this.statusText = params.statusText;
    this.detail = params.detail;
  }
}

async function parseApiClientError(res: Response): Promise<ApiClientError> {
  let parsed: ApiErrorResponseBody | null = null;
  try {
    parsed = (await res.json()) as ApiErrorResponseBody;
  } catch {
    parsed = null;
  }

  const detailCandidate = parsed && "detail" in parsed ? parsed.detail : parsed;
  const detail = isApiErrorDetail(detailCandidate) ? detailCandidate : null;
  const message =
    detail?.message ?? `API error: ${res.status} ${res.statusText}`;
  return new ApiClientError({
    status: res.status,
    statusText: res.statusText,
    message,
    detail,
  });
}

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!res.ok) {
    throw await parseApiClientError(res);
  }
  return res.json() as Promise<T>;
}

async function postJson<TRequest, TResponse>(
  path: string,
  body: TRequest,
): Promise<TResponse> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    cache: "no-store",
    headers: {
      "content-type": "application/json",
      accept: "application/json",
    },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    throw await parseApiClientError(res);
  }
  return res.json() as Promise<TResponse>;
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

export function refreshRaceData(raceId: string): Promise<RefreshRaceResponse> {
  return postJson<Record<string, never>, RefreshRaceResponse>(
    `/races/${raceId}/refresh`,
    {},
  );
}

export function predictRace(
  raceId: string,
  req: PredictRaceRequestInput = {},
): Promise<PredictRaceAccepted> {
  const normalizedReq: PredictRaceRequest = {
    use_latest_data: req.use_latest_data ?? true,
    allow_fallback: req.allow_fallback ?? true,
    idempotency_key: req.idempotency_key ?? null,
  };
  return postJson<PredictRaceRequest, PredictRaceAccepted>(
    `/races/${raceId}/predict`,
    normalizedReq,
  );
}

export function fetchJobStatus(jobId: string): Promise<JobStatusResponse> {
  return fetchJson<JobStatusResponse>(`/jobs/${jobId}`);
}

export function fetchLatestPrediction(
  raceId: string,
): Promise<LatestPredictionResponse> {
  return fetchJson<LatestPredictionResponse>(
    `/races/${raceId}/prediction/latest`,
  );
}

export function fetchPredictionByVersion(
  raceId: string,
  predictionVersion: string,
): Promise<LatestPredictionResponse> {
  return fetchJson<LatestPredictionResponse>(
    `/races/${raceId}/prediction/${encodeURIComponent(predictionVersion)}`,
  );
}

/** 週次運用進捗（progress.json 要約） */
export interface WeeklyProgressSummary {
  generated_at?: string;
  cg1_target_n_bets?: number;
  cg1_cumulative_n_bets?: number;
  cg1_progress_rate?: number;
  latest_no_bet_rate?: number;
  latest_no_bet_reason_top?: string;
  latest_consecutive_no_bet_races?: number;
  latest_guardrail_triggered?: boolean;
  latest_guardrail_reasons?: string;
  latest_rollback_status?: string;
  latest_rollback_reason?: string;
}

export function fetchWeeklyProgress(): Promise<WeeklyProgressSummary> {
  return fetchJson<WeeklyProgressSummary>("/monitoring/weekly/progress");
}

/** 週次運用 latest は構造が可変のため Record で受け取る */
export function fetchWeeklyLatest(): Promise<Record<string, unknown>> {
  return fetchJson<Record<string, unknown>>("/monitoring/weekly/latest");
}

/** 週次パイプライン起動（要 API 側 VANGUARD_MONITORING_JOBS_ENABLED） */
export interface WeeklyPipelineJobRequestBody {
  week_label: string;
  run_config_path: string;
  confirmed_odds_source: string;
  count_for_cg1: boolean;
}

export interface WeeklyPipelineJobAcceptedBody {
  job_id: string;
}

export interface WeeklyPipelineMonitoringJobStatus {
  job_id: string;
  job_kind: "weekly_pipeline";
  status: "running" | "succeeded" | "failed";
  week_label: string;
  started_at: string;
  finished_at?: string | null;
  exit_code?: number | null;
  command: string[];
  log_tail?: string | null;
}

export function startWeeklyPipelineJob(
  body: WeeklyPipelineJobRequestBody,
): Promise<WeeklyPipelineJobAcceptedBody> {
  return postJson<WeeklyPipelineJobRequestBody, WeeklyPipelineJobAcceptedBody>(
    "/monitoring/jobs/weekly-pipeline",
    body,
  );
}

export function fetchWeeklyPipelineJobStatus(
  jobId: string,
): Promise<WeeklyPipelineMonitoringJobStatus> {
  return fetchJson<WeeklyPipelineMonitoringJobStatus>(
    `/monitoring/jobs/${encodeURIComponent(jobId)}`,
  );
}
