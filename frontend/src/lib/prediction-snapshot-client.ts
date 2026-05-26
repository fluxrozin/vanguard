import {
  fetchLatestPlayPrediction,
  fetchLatestPrediction,
  fetchPlayPredictionByVersion,
  fetchPlayPredictionSnapshots,
  fetchPredictionByVersion,
  fetchPredictionSnapshots,
} from "@/lib/api-client";
import type {
  LatestPredictionResponse,
  PredictionSnapshotListItem,
} from "@/lib/types";

export type PredictionVessel = "pro" | "play";

export interface PredictionSnapshotClient {
  fetchSnapshots(raceId: string): Promise<PredictionSnapshotListItem[]>;
  fetchLatest(raceId: string): Promise<LatestPredictionResponse>;
  fetchByVersion(
    raceId: string,
    predictionVersion: string,
  ): Promise<LatestPredictionResponse>;
}

export function createPredictionSnapshotClient(
  vessel: PredictionVessel,
  playSessionId?: string,
): PredictionSnapshotClient {
  if (vessel === "play") {
    if (!playSessionId) {
      throw new Error("PLAY 予測履歴には playSessionId が必要である");
    }
    const sessionId = playSessionId;
    return {
      fetchSnapshots: (raceId) =>
        fetchPlayPredictionSnapshots(sessionId, raceId),
      fetchLatest: (raceId) => fetchLatestPlayPrediction(sessionId, raceId),
      fetchByVersion: (raceId, predictionVersion) =>
        fetchPlayPredictionByVersion(sessionId, raceId, predictionVersion),
    };
  }
  return {
    fetchSnapshots: fetchPredictionSnapshots,
    fetchLatest: fetchLatestPrediction,
    fetchByVersion: fetchPredictionByVersion,
  };
}
