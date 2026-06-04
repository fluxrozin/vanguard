import {
  deleteAllPredictionSnapshots,
  deletePredictionSnapshot,
  fetchLatestPrediction,
  fetchPredictionByVersion,
  fetchPredictionSnapshots,
  type ReadCacheOptions,
} from "@/lib/api-client";
import type {
  LatestPredictionResponse,
  PredictionSnapshotDeleteResponse,
  PredictionSnapshotListItem,
} from "@/lib/types";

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

export function createPredictionSnapshotClient(): PredictionSnapshotClient {
  return {
    fetchSnapshots: (raceId, options) =>
      fetchPredictionSnapshots(raceId, options),
    fetchLatest: fetchLatestPrediction,
    fetchByVersion: fetchPredictionByVersion,
    deleteByVersion: deletePredictionSnapshot,
    deleteAll: deleteAllPredictionSnapshots,
  };
}
