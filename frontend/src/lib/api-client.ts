import { format } from "date-fns";
import type {
  ApiErrorDetail,
  EvaluatePredictionRequest,
  EvaluatePredictionRequestInput,
  JobStatusResponse,
  LatestPredictionResponse,
  PlaySessionRecord,
  PlaySessionStartRequest,
  PlayRaceDecisionRequest,
  PortfolioBudgetSnapshot,
  PortfolioMutationCommitRequest,
  PortfolioMutationCommitResponse,
  PortfolioMutationPreviewRequest,
  PortfolioMutationPreviewResponse,
  PredictRaceAccepted,
  PredictRaceRequestInput,
  PredictRaceRequest,
  PredictionEvaluationResponse,
  RaceDate,
  RaceDetail,
  RaceSnapshotOddsByMinuteResponse,
  RaceSummary,
  RefreshRaceResponse,
  SingleRaceOptionPresetsResponse,
  SingleRaceUiOverridesEnvelope,
  PredictionSnapshotListItem,
  PredictionSnapshotDeleteResponse,
  ProAdoptedPredictionResponse,
  RaceOperationalStatusItem,
} from "./types";
import {
  fetchWithReadCache,
  invalidateReadCache,
  type ReadCacheOptions,
} from "./api-read-cache";

export type { ReadCacheOptions } from "./api-read-cache";

const API_BASE =
  process.env.NODE_ENV === "production"
    ? (process.env.NEXT_PUBLIC_API_URL ?? "/api")
    : "/api";

export const DEV_DEBUG_HEADER = "x-vanguard-dev-debug";

function isDevUiPath(): boolean {
  return (
    typeof window !== "undefined" &&
    window.location.pathname.startsWith("/dev/")
  );
}

function withDevDebugHeaders(init?: RequestInit): RequestInit {
  if (!isDevUiPath()) {
    return init ?? {};
  }
  const headers = new Headers(init?.headers ?? undefined);
  headers.set(DEV_DEBUG_HEADER, "1");
  return { ...init, headers };
}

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

export async function fetchJson<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    cache: "no-store",
    ...withDevDebugHeaders(init),
  });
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

async function putJson<TRequest, TResponse>(
  path: string,
  body: TRequest,
): Promise<TResponse> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "PUT",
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
  return fetchWithReadCache(
    "races:dates",
    () => fetchJson<RaceDate[]>("/races/dates"),
    { ttlMs: 120_000 },
  );
}

export function fetchDefaultRaceDate(reference?: string): Promise<RaceDate> {
  const ref = reference?.trim() || format(new Date(), "yyyy-MM-dd");
  const search = new URLSearchParams({ reference: ref });
  return fetchWithReadCache(
    `races:dates:default:${ref}`,
    () => fetchJson<RaceDate>(`/races/dates/default?${search.toString()}`),
    { ttlMs: 120_000 },
  );
}

export function fetchRacesByDate(
  date: string,
  init?: RequestInit,
): Promise<RaceSummary[]> {
  return fetchWithReadCache(
    `races:date:${date}`,
    () =>
      fetchJson<RaceSummary[]>(`/races?date=${encodeURIComponent(date)}`, init),
    { ttlMs: 120_000 },
  );
}

export function fetchRaceOperationalStatus(
  params: {
    date: string;
    sessionMode?: "pro" | "play";
    playSessionId?: string;
  },
  init?: RequestInit,
): Promise<RaceOperationalStatusItem[]> {
  const search = new URLSearchParams({ date: params.date });
  if (params.sessionMode) {
    search.set("session_mode", params.sessionMode);
  }
  if (params.playSessionId) {
    search.set("play_session_id", params.playSessionId);
  }
  return fetchJson<RaceOperationalStatusItem[]>(
    `/races/operational-status?${search.toString()}`,
    init,
  );
}

export function putProAdoptedPrediction(
  raceId: string,
  predictionVersion: string,
): Promise<ProAdoptedPredictionResponse> {
  invalidateRacePredictionCaches(raceId);
  return fetchJson<ProAdoptedPredictionResponse>(
    `/races/${raceId}/prediction/adopted`,
    {
      method: "PUT",
      headers: {
        "content-type": "application/json",
        accept: "application/json",
      },
      body: JSON.stringify({ prediction_version: predictionVersion }),
    },
  );
}

export function fetchRaceDetail(raceId: string): Promise<RaceDetail> {
  return fetchWithReadCache(
    `race:${raceId}`,
    () => fetchJson<RaceDetail>(`/races/${raceId}`),
    { ttlMs: 60_000 },
  );
}

export function fetchRaceSnapshotOddsByMinute(
  raceId: string,
): Promise<RaceSnapshotOddsByMinuteResponse> {
  return fetchJson<RaceSnapshotOddsByMinuteResponse>(
    `/races/${raceId}/snapshot-odds-by-minute`,
  );
}

export function invalidateRaceDetailCache(raceId: string): void {
  invalidateReadCache(`race:${raceId}`);
}

export function invalidateRacePredictionCaches(
  raceId: string,
  options?: { playSessionId?: string },
): void {
  invalidateReadCache(`snapshots:pro:${raceId}`);
  invalidateReadCache(`prediction:pro:${raceId}:`);
  if (options?.playSessionId) {
    invalidateReadCache(`snapshots:play:${options.playSessionId}:${raceId}`);
    invalidateReadCache(`prediction:play:${options.playSessionId}:${raceId}:`);
  }
}

export function refreshRaceData(raceId: string): Promise<RefreshRaceResponse> {
  invalidateRaceDetailCache(raceId);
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
    strategy_mode: req.strategy_mode ?? "long_horizon",
    session_mode: req.session_mode ?? "pro",
    play_session_id: req.play_session_id ?? null,
    pro_race_tactic: req.pro_race_tactic ?? null,
    play_race_stance: req.play_race_stance ?? null,
    single_race_overrides: req.single_race_overrides,
    single_race_preset: req.single_race_preset ?? null,
    idempotency_key: req.idempotency_key ?? null,
  };
  invalidateRaceDetailCache(raceId);
  invalidateRacePredictionCaches(raceId, {
    playSessionId: normalizedReq.play_session_id ?? undefined,
  });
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
  return fetchWithReadCache(
    `prediction:pro:${raceId}:latest`,
    () =>
      fetchJson<LatestPredictionResponse>(`/races/${raceId}/prediction/latest`),
    { ttlMs: 30_000 },
  );
}

export function fetchPredictionByVersion(
  raceId: string,
  predictionVersion: string,
): Promise<LatestPredictionResponse> {
  return fetchWithReadCache(
    `prediction:pro:${raceId}:${predictionVersion}`,
    () =>
      fetchJson<LatestPredictionResponse>(
        `/races/${raceId}/prediction/${encodeURIComponent(predictionVersion)}`,
      ),
    { ttlMs: 30_000 },
  );
}

export function fetchPredictionSnapshots(
  raceId: string,
  options: ReadCacheOptions = {},
): Promise<PredictionSnapshotListItem[]> {
  return fetchWithReadCache(
    `snapshots:pro:${raceId}`,
    () =>
      fetchJson<PredictionSnapshotListItem[]>(
        `/races/${raceId}/prediction/snapshots`,
      ),
    { ttlMs: 30_000, skipCacheWhenEmpty: true, ...options },
  );
}

export function deletePredictionSnapshot(
  raceId: string,
  predictionVersion: string,
): Promise<PredictionSnapshotDeleteResponse> {
  invalidateRacePredictionCaches(raceId);
  return postJson<Record<string, never>, PredictionSnapshotDeleteResponse>(
    `/races/${raceId}/prediction/${encodeURIComponent(predictionVersion)}/delete`,
    {},
  );
}

export function deleteAllPredictionSnapshots(
  raceId: string,
): Promise<PredictionSnapshotDeleteResponse> {
  invalidateRacePredictionCaches(raceId);
  return postJson<Record<string, never>, PredictionSnapshotDeleteResponse>(
    `/races/${raceId}/prediction/snapshots/delete`,
    {},
  );
}

export function fetchPlayPredictionSnapshots(
  sessionId: string,
  raceId: string,
  options: ReadCacheOptions = {},
): Promise<PredictionSnapshotListItem[]> {
  return fetchWithReadCache(
    `snapshots:play:${sessionId}:${raceId}`,
    () =>
      fetchJson<PredictionSnapshotListItem[]>(
        `/play/sessions/${encodeURIComponent(sessionId)}/races/${encodeURIComponent(raceId)}/prediction/snapshots`,
      ),
    { ttlMs: 30_000, skipCacheWhenEmpty: true, ...options },
  );
}

export function fetchLatestPlayPrediction(
  sessionId: string,
  raceId: string,
): Promise<LatestPredictionResponse> {
  return fetchWithReadCache(
    `prediction:play:${sessionId}:${raceId}:latest`,
    () =>
      fetchJson<LatestPredictionResponse>(
        `/play/sessions/${encodeURIComponent(sessionId)}/races/${encodeURIComponent(raceId)}/prediction/latest`,
      ),
    { ttlMs: 30_000 },
  );
}

export function fetchPlayPredictionByVersion(
  sessionId: string,
  raceId: string,
  predictionVersion: string,
): Promise<LatestPredictionResponse> {
  return fetchWithReadCache(
    `prediction:play:${sessionId}:${raceId}:${predictionVersion}`,
    () =>
      fetchJson<LatestPredictionResponse>(
        `/play/sessions/${encodeURIComponent(sessionId)}/races/${encodeURIComponent(raceId)}/prediction/${encodeURIComponent(predictionVersion)}`,
      ),
    { ttlMs: 30_000 },
  );
}

export function deletePlayPredictionSnapshot(
  sessionId: string,
  raceId: string,
  predictionVersion: string,
): Promise<PredictionSnapshotDeleteResponse> {
  invalidateRacePredictionCaches(raceId, { playSessionId: sessionId });
  return postJson<Record<string, never>, PredictionSnapshotDeleteResponse>(
    `/play/sessions/${encodeURIComponent(sessionId)}/races/${encodeURIComponent(raceId)}/prediction/${encodeURIComponent(predictionVersion)}/delete`,
    {},
  );
}

export function deleteAllPlayPredictionSnapshots(
  sessionId: string,
  raceId: string,
): Promise<PredictionSnapshotDeleteResponse> {
  invalidateRacePredictionCaches(raceId, { playSessionId: sessionId });
  return postJson<Record<string, never>, PredictionSnapshotDeleteResponse>(
    `/play/sessions/${encodeURIComponent(sessionId)}/races/${encodeURIComponent(raceId)}/prediction/snapshots/delete`,
    {},
  );
}

export function evaluatePrediction(
  raceId: string,
  req: EvaluatePredictionRequestInput = {},
): Promise<PredictionEvaluationResponse> {
  const body: EvaluatePredictionRequest = {
    prediction_version: req.prediction_version ?? null,
  };
  return postJson<EvaluatePredictionRequest, PredictionEvaluationResponse>(
    `/races/${raceId}/prediction/evaluate`,
    body,
  );
}

async function fetchStoredEvaluationAtPath(
  path: string,
): Promise<PredictionEvaluationResponse | null> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (res.status === 404) {
    return null;
  }
  if (!res.ok) {
    throw await parseApiClientError(res);
  }
  return res.json() as Promise<PredictionEvaluationResponse>;
}

/** PRO: ディスク保存済み評価があれば返す。無い場合は null (404 をエラーにしない)。 */
export async function fetchStoredPredictionEvaluation(
  raceId: string,
  predictionVersion: string,
): Promise<PredictionEvaluationResponse | null> {
  return fetchStoredEvaluationAtPath(
    `/races/${raceId}/prediction/${encodeURIComponent(predictionVersion)}/evaluation`,
  );
}

/** PLAY: ディスク保存済み評価があれば返す。無い場合は null (404 をエラーにしない)。 */
export async function fetchStoredPlayPredictionEvaluation(
  sessionId: string,
  raceId: string,
  predictionVersion: string,
): Promise<PredictionEvaluationResponse | null> {
  return fetchStoredEvaluationAtPath(
    `/play/sessions/${encodeURIComponent(sessionId)}/races/${encodeURIComponent(raceId)}/prediction/${encodeURIComponent(predictionVersion)}/evaluation`,
  );
}

export function fetchSingleRaceOptionPresets(): Promise<SingleRaceOptionPresetsResponse> {
  return fetchJson<SingleRaceOptionPresetsResponse>(
    "/predictions/single-race-options",
  );
}

export function fetchSingleRaceUiOverridesEnvelope(): Promise<SingleRaceUiOverridesEnvelope> {
  return fetchJson<SingleRaceUiOverridesEnvelope>(
    "/predictions/single-race-ui-overrides",
  );
}

export function putSingleRaceUiOverrides(
  body: SingleRaceOptionPresetsResponse,
): Promise<SingleRaceUiOverridesEnvelope> {
  return putJson<
    SingleRaceOptionPresetsResponse,
    SingleRaceUiOverridesEnvelope
  >("/predictions/single-race-ui-overrides", body);
}

/** ローリング安定性モニタの結果 */
export interface RollingStability {
  rolling_8w_available: boolean;
  rolling_8w_n_weeks?: number;
  rolling_8w_mean_roi?: number;
  rolling_8w_sharpe?: number;
  rolling_8w_warn?: boolean;
  rolling_8w_warn_reasons?: string[];
}

export interface BetTypeMetrics {
  n_bets: number;
  roi: number;
  hit_rate: number;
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
  rolling_stability?: RollingStability | null;
  latest_metrics_by_bet_type?: Record<string, BetTypeMetrics> | null;
}

export interface WeeklyRecentActionRow {
  week_label?: string | null;
  action?: string | null;
  reason?: string | null;
  recommended_bet_size_scale?: number | null;
  guardrail_triggered?: boolean;
  guardrail_reasons?: string | null;
}

export interface WeeklyRecentActionsResponse {
  generated_at?: string;
  rows: WeeklyRecentActionRow[];
}

export interface WeeklyRollingHistoryRow {
  week_label?: string | null;
  n_bets: number;
  roi_proxy_corrected: number;
  max_drawdown: number;
}

export interface WeeklyRollingHistoryCards {
  rolling_8w_sharpe?: number | null;
  rolling_8w_sharpe_diff_prev?: number | null;
  rolling_8w_mean_roi?: number | null;
  rolling_8w_mean_roi_diff_prev?: number | null;
  latest_week_roi?: number | null;
  latest_week_roi_diff_prev?: number | null;
}

export interface WeeklyRollingHistoryResponse {
  generated_at?: string;
  cards: WeeklyRollingHistoryCards;
  rows: WeeklyRollingHistoryRow[];
}

export function fetchWeeklyProgress(): Promise<WeeklyProgressSummary> {
  return fetchJson<WeeklyProgressSummary>("/monitoring/weekly/progress");
}

export function fetchWeeklyRecentActions(): Promise<WeeklyRecentActionsResponse> {
  return fetchJson<WeeklyRecentActionsResponse>(
    "/monitoring/weekly/recent-actions",
  );
}

export function fetchWeeklyRollingHistory(): Promise<WeeklyRollingHistoryResponse> {
  return fetchJson<WeeklyRollingHistoryResponse>(
    "/monitoring/weekly/rolling-history",
  );
}

/** 週次運用 latest は構造が可変のため Record で受け取る */
export function fetchWeeklyLatest(): Promise<Record<string, unknown>> {
  return fetchJson<Record<string, unknown>>("/monitoring/weekly/latest");
}

/** 性能ダッシュボード集約 JSON（Perf-2） */
export function fetchPerformanceDashboard(): Promise<Record<string, unknown>> {
  return fetchJson<Record<string, unknown>>("/monitoring/performance");
}

export function startPlaySession(
  body: PlaySessionStartRequest,
): Promise<PlaySessionRecord> {
  return postJson<PlaySessionStartRequest, PlaySessionRecord>(
    "/play/sessions",
    body,
  );
}

export function fetchPlaySession(
  sessionId: string,
): Promise<PlaySessionRecord> {
  return fetchWithReadCache(
    `play-session:${sessionId}`,
    () =>
      fetchJson<PlaySessionRecord>(
        `/play/sessions/${encodeURIComponent(sessionId)}`,
      ),
    { ttlMs: 15_000 },
  );
}

export function invalidatePlaySessionCache(sessionId: string): void {
  invalidateReadCache(`play-session:${sessionId}`);
}

export function commitPlayPurchase(
  sessionId: string,
  body: PlayRaceDecisionRequest,
): Promise<PlaySessionRecord> {
  invalidatePlaySessionCache(sessionId);
  return postJson<PlayRaceDecisionRequest, PlaySessionRecord>(
    `/play/sessions/${encodeURIComponent(sessionId)}/purchase`,
    body,
  );
}

export function passPlayRace(
  sessionId: string,
  body: PlayRaceDecisionRequest,
): Promise<PlaySessionRecord> {
  invalidatePlaySessionCache(sessionId);
  return postJson<PlayRaceDecisionRequest, PlaySessionRecord>(
    `/play/sessions/${encodeURIComponent(sessionId)}/pass`,
    body,
  );
}

export function fetchPortfolioBudget(): Promise<PortfolioBudgetSnapshot> {
  return fetchWithReadCache(
    "portfolio:budget",
    () => fetchJson<PortfolioBudgetSnapshot>("/portfolio/budget"),
    { ttlMs: 60_000 },
  );
}

export function previewPortfolioMutation(
  body: PortfolioMutationPreviewRequest,
): Promise<PortfolioMutationPreviewResponse> {
  return postJson<
    PortfolioMutationPreviewRequest,
    PortfolioMutationPreviewResponse
  >("/portfolio/mutation/preview", body);
}

export function commitPortfolioMutation(
  body: PortfolioMutationCommitRequest,
): Promise<PortfolioMutationCommitResponse> {
  invalidateReadCache("portfolio:budget");
  return postJson<
    PortfolioMutationCommitRequest,
    PortfolioMutationCommitResponse
  >("/portfolio/mutation/commit", body);
}
