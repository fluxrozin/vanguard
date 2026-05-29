import {
  deleteAllPlayPredictionSnapshots,
  deleteAllPredictionSnapshots,
  deletePlayPredictionSnapshot,
  deletePredictionSnapshot,
  fetchLatestPlayPrediction,
  fetchLatestPrediction,
  fetchPlayPredictionByVersion,
  fetchPlayPredictionSnapshots,
  fetchPredictionByVersion,
  fetchPredictionSnapshots,
  type ReadCacheOptions,
} from "@/lib/api-client";
import type {
  LatestPredictionResponse,
  PredictionSnapshotDeleteResponse,
  PredictionSnapshotListItem,
} from "@/lib/types";

export type PredictionVessel = "pro" | "play";

export interface PredictionSnapshotClient {
  fetchSnapshots(
    raceId: string,
    options?: ReadCacheOptions,
  ): Promise<PredictionSnapshotListItem[]>;
  fetchLatest(raceId: string): Promise<LatestPredictionResponse>;
  fetchByVersion(
    raceId: string,
    predictionVersion: string,
  ): Promise<LatestPredictionResponse>;
  deleteByVersion(
    raceId: string,
    predictionVersion: string,
  ): Promise<PredictionSnapshotDeleteResponse>;
  deleteAll(raceId: string): Promise<PredictionSnapshotDeleteResponse>;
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
      fetchSnapshots: (raceId, options) =>
        fetchPlayPredictionSnapshots(sessionId, raceId, options),
      fetchLatest: (raceId) => fetchLatestPlayPrediction(sessionId, raceId),
      fetchByVersion: (raceId, predictionVersion) =>
        fetchPlayPredictionByVersion(sessionId, raceId, predictionVersion),
      deleteByVersion: (raceId, predictionVersion) =>
        deletePlayPredictionSnapshot(sessionId, raceId, predictionVersion),
      deleteAll: (raceId) =>
        deleteAllPlayPredictionSnapshots(sessionId, raceId),
    };
  }
  return {
    fetchSnapshots: (raceId, options) =>
      fetchPredictionSnapshots(raceId, options),
    fetchLatest: fetchLatestPrediction,
    fetchByVersion: fetchPredictionByVersion,
    deleteByVersion: deletePredictionSnapshot,
    deleteAll: deleteAllPredictionSnapshots,
  };
}
