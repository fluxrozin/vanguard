const PREDICTION_JOB_KEY_PREFIX = "vanguard:predict-job:";

function buildKey(raceId: string): string {
  return `${PREDICTION_JOB_KEY_PREFIX}${raceId}`;
}

export function savePredictionJobId(raceId: string, jobId: string): void {
  if (typeof window === "undefined") {
    return;
  }
  window.localStorage.setItem(buildKey(raceId), jobId);
}

export function loadPredictionJobId(raceId: string): string | null {
  if (typeof window === "undefined") {
    return null;
  }
  return window.localStorage.getItem(buildKey(raceId));
}

export function clearPredictionJobId(raceId: string): void {
  if (typeof window === "undefined") {
    return;
  }
  window.localStorage.removeItem(buildKey(raceId));
}
