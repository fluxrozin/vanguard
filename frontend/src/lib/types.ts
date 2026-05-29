import type { components, paths } from "./types.generated";

type Schemas = components["schemas"];
type ApiPaths = paths;

type RaceDatesResponse =
  ApiPaths["/api/races/dates"]["get"]["responses"][200]["content"]["application/json"];
type RacesResponse =
  ApiPaths["/api/races"]["get"]["responses"][200]["content"]["application/json"];
type RaceDetailResponse =
  ApiPaths["/api/races/{race_id}"]["get"]["responses"][200]["content"]["application/json"];
type RefreshRaceResponse200 =
  ApiPaths["/api/races/{race_id}/refresh"]["post"]["responses"][200]["content"]["application/json"];
type PredictRaceRequestBody =
  ApiPaths["/api/races/{race_id}/predict"]["post"]["requestBody"]["content"]["application/json"];
type PredictRaceAccepted202 =
  ApiPaths["/api/races/{race_id}/predict"]["post"]["responses"][202]["content"]["application/json"];
type JobStatusResponse200 =
  ApiPaths["/api/jobs/{job_id}"]["get"]["responses"][200]["content"]["application/json"];
type LatestPredictionResponse200 =
  ApiPaths["/api/races/{race_id}/prediction/latest"]["get"]["responses"][200]["content"]["application/json"];
type PredictionByVersionResponse200 =
  ApiPaths["/api/races/{race_id}/prediction/{prediction_version}"]["get"]["responses"][200]["content"]["application/json"];
type PredictionSnapshotsResponse200 =
  ApiPaths["/api/races/{race_id}/prediction/snapshots"]["get"]["responses"][200]["content"]["application/json"];
type PredictionEvaluationResponse200 =
  ApiPaths["/api/races/{race_id}/prediction/evaluate"]["post"]["responses"][200]["content"]["application/json"];
type SingleRaceOptionPresetsResponse200 =
  ApiPaths["/api/predictions/single-race-options"]["get"]["responses"][200]["content"]["application/json"];
type SingleRaceUiOverridesEnvelope200 =
  ApiPaths["/api/predictions/single-race-ui-overrides"]["get"]["responses"][200]["content"]["application/json"];

export type RaceDate = RaceDatesResponse[number];
export type RaceSummary = RacesResponse[number];
export type RaceEntry = Schemas["RaceEntry"];
export type RaceDetail = RaceDetailResponse;
export type RaceSnapshotOddsByMinuteResponse =
  Schemas["RaceSnapshotOddsByMinuteResponse"];
export type RefreshRaceResponse = RefreshRaceResponse200;
export type PredictRaceRequest = PredictRaceRequestBody;
export type PredictRaceRequestInput = Partial<PredictRaceRequest>;

export type PredictRaceAccepted = PredictRaceAccepted202;
export type PredictionTicket = Schemas["PredictionTicket"];
export type EntryHorseDevMetrics = Schemas["EntryHorseDevMetrics"];
export type PredictionStrategySummary = Schemas["PredictionStrategySummary"];
export type PredictionResultPayload = Schemas["PredictionResultPayload"];
export type ApiErrorDetail = Schemas["ApiErrorDetail"];
export type JobStatusResponse = JobStatusResponse200;
export type LatestPredictionResponse = LatestPredictionResponse200;
export type PredictionByVersionResponse = PredictionByVersionResponse200;
export type PredictionSnapshotListItem = PredictionSnapshotsResponse200[number];
export interface PredictionSnapshotDeleteResponse {
  race_id: string;
  deleted_count: number;
  deleted_versions: string[];
}
export type PredictionEvaluationResponse = PredictionEvaluationResponse200;
export type EvaluatePredictionRequest = Schemas["EvaluatePredictionRequest"];
export type EvaluatePredictionRequestInput = Partial<EvaluatePredictionRequest>;
export type SingleRaceOptionPresetsResponse =
  SingleRaceOptionPresetsResponse200;
export type SingleRaceOptionPreset = Schemas["SingleRaceOptionPreset"];
export type SingleRaceUiOverridesEnvelope = SingleRaceUiOverridesEnvelope200;

type PlaySessionStartBody =
  ApiPaths["/api/play/sessions"]["post"]["requestBody"]["content"]["application/json"];
type PlaySessionRecord200 =
  ApiPaths["/api/play/sessions"]["post"]["responses"][201]["content"]["application/json"];
type PlaySessionFetch200 =
  ApiPaths["/api/play/sessions/{session_id}"]["get"]["responses"][200]["content"]["application/json"];
type PortfolioBudget200 =
  ApiPaths["/api/portfolio/budget"]["get"]["responses"][200]["content"]["application/json"];
type PortfolioMutationPreviewBody =
  ApiPaths["/api/portfolio/mutation/preview"]["post"]["requestBody"]["content"]["application/json"];
type PortfolioMutationPreview200 =
  ApiPaths["/api/portfolio/mutation/preview"]["post"]["responses"][200]["content"]["application/json"];
type PortfolioMutationCommitBody =
  ApiPaths["/api/portfolio/mutation/commit"]["post"]["requestBody"]["content"]["application/json"];
type PortfolioMutationCommit200 =
  ApiPaths["/api/portfolio/mutation/commit"]["post"]["responses"][200]["content"]["application/json"];

export type SessionMode = Schemas["PredictRaceRequest"]["session_mode"];
export type PlaySessionStartRequest = PlaySessionStartBody;
export type PlaySessionRecord = PlaySessionRecord200 | PlaySessionFetch200;
export type PlayRaceDecision = Schemas["PlayRaceDecision"];
export type PlayRaceDecisionRequest = Schemas["PlayRaceDecisionRequest"];
export type PortfolioBudgetSnapshot = PortfolioBudget200;
export type PortfolioMutationPreviewRequest = PortfolioMutationPreviewBody;
export type PortfolioMutationPreviewResponse = PortfolioMutationPreview200;
export type PortfolioMutationCommitRequest = PortfolioMutationCommitBody;
export type PortfolioMutationCommitResponse = PortfolioMutationCommit200;
export type PortfolioMutationKind =
  PortfolioMutationPreviewRequest["mutation_kind"];

export interface ProAdoptedPredictionResponse {
  race_id: string;
  prediction_version: string;
  adopted_at: string;
  source: "auto" | "manual";
}

export interface RaceOperationalStatusItem {
  race_id: string;
  has_prediction: boolean;
  snapshot_count: number;
  adopted_prediction_version?: string | null;
  purchase_status?: "pending" | "committed" | "passed" | null;
  purchase_prediction_version?: string | null;
  evaluation_outcome?: "hit" | "miss" | null;
}
