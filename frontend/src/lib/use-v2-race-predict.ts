"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import {
  ApiClientError,
  fetchJobStatus,
  fetchPlaySession,
  fetchRaceDetail,
  fetchStoredPlayPredictionEvaluation,
  fetchStoredPredictionEvaluation,
  invalidatePlaySessionCache,
  invalidateRacePredictionCaches,
  predictRace,
  putProAdoptedPrediction,
  refreshRaceData,
} from "@/lib/api-client";
import { getErrorMessage } from "@/lib/format-utils";
import {
  clearPredictionJobId,
  loadPredictionJobId,
  savePredictionJobId,
} from "@/lib/prediction-job";
import {
  captureScrollPosition,
  restoreScrollPositionAfterUpdate,
} from "@/lib/preserve-scroll-position";
import { mapPredictionResultToLatestResponse } from "@/lib/prediction-result-mapper";
import {
  mapLatestPredictionToSnapshotListItem,
  mergePredictionSnapshotRows,
} from "@/lib/prediction-snapshot-list-mapper";
import {
  createPredictionSnapshotClient,
  type PredictionSnapshotClient,
  type PredictionVessel,
} from "@/lib/prediction-snapshot-client";
import type {
  LatestPredictionResponse,
  PlaySessionRecord,
  PredictRaceRequestInput,
  PredictionEvaluationResponse,
  PredictionSnapshotListItem,
  RaceDetail,
  RefreshRaceResponse,
} from "@/lib/types";

const MAX_JOB_POLL_ATTEMPTS = 45;
const INITIAL_JOB_POLL_INTERVAL_MS = 500;
const MAX_JOB_POLL_INTERVAL_MS = 2000;

function isPredictionNotFoundError(error: unknown): boolean {
  return error instanceof ApiClientError && error.status === 404;
}

function shouldPreservePredictionOnSnapshotReload(
  current: LatestPredictionResponse | null,
  raceId: string,
): boolean {
  return current?.race_id === raceId;
}

async function restoreLatestPredictionFromServer(
  snapshotClient: PredictionSnapshotClient,
  raceId: string,
): Promise<LatestPredictionResponse | null> {
  try {
    const latest = await snapshotClient.fetchLatest(raceId);
    return latest.race_id === raceId ? latest : null;
  } catch (error) {
    if (isPredictionNotFoundError(error)) {
      return null;
    }
    throw error;
  }
}

export interface UseV2RacePredictOptions {
  raceId: string;
  vessel: PredictionVessel;
  playSessionId?: string;
  predictRequest: PredictRaceRequestInput;
  /** 予測実行直前に `pro_race_tactic` を上書きする（UI 表示と API 送信の同期用） */
  resolveProRaceTactic?: () => PredictRaceRequestInput["pro_race_tactic"];
  onPredictSuccess?: () => void;
  onSnapshotsMutated?: () => void;
  /** PRO: 出馬表のみ明示選択時は予測本文を取得しない */
  preferRaceCardOnly?: boolean;
}

export interface UseV2RacePredictResult {
  race: RaceDetail | null;
  loading: boolean;
  error: string | null;
  refreshInfo: RefreshRaceResponse | null;
  refreshError: string | null;
  predicting: boolean;
  prediction: LatestPredictionResponse | null;
  predictionError: string | null;
  predictionQueryLoading: boolean;
  predictionSnapshots: PredictionSnapshotListItem[];
  snapshotsLoading: boolean;
  jobNotice: string | null;
  pendingJobId: string | null;
  onPredict: () => Promise<void>;
  selectPredictionVersion: (predictionVersion: string | null) => void;
  reloadPredictionSnapshots: () => void;
  deleteSelectedSnapshot: () => Promise<void>;
  deleteAllSnapshots: () => Promise<void>;
  snapshotsDeleting: boolean;
  snapshotsDeleteError: string | null;
  adoptPredictionVersion: (predictionVersion: string) => Promise<void>;
  adoptingPrediction: boolean;
  adoptPredictionError: string | null;
  defaultSnapshotVersion: string | null;
  replaceQueryParams: (updates: Record<string, string | null>) => void;
  predictionEvaluation: PredictionEvaluationResponse | null;
  predictionEvaluationLoading: boolean;
  predictionEvaluationError: string | null;
}

export function useV2RacePredict({
  raceId,
  vessel,
  playSessionId,
  predictRequest,
  resolveProRaceTactic,
  onPredictSuccess,
  onSnapshotsMutated,
  preferRaceCardOnly = false,
}: UseV2RacePredictOptions): UseV2RacePredictResult {
  const snapshotScopeKey = `${vessel}:${playSessionId ?? ""}:${raceId}`;

  const router = useRouter();
  const searchParams = useSearchParams();
  const predictionVersionFromUrl = searchParams.get("pv");
  const pollingTokenRef = useRef(0);
  const activeJobIdRef = useRef<string | null>(null);
  const recentlyDeletedVersionsRef = useRef(new Set<string>());
  const snapshotScopeTrackRef = useRef(snapshotScopeKey);

  const snapshotClient = useMemo((): PredictionSnapshotClient | null => {
    if (vessel === "play" && !playSessionId) {
      return null;
    }
    return createPredictionSnapshotClient(vessel, playSessionId);
  }, [vessel, playSessionId]);

  const [race, setRace] = useState<RaceDetail | null>(null);
  const [loadedRaceId, setLoadedRaceId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshInfo, setRefreshInfo] = useState<RefreshRaceResponse | null>(
    null,
  );
  const [refreshError, setRefreshError] = useState<string | null>(null);
  const [predicting, setPredicting] = useState(false);
  const [prediction, setPrediction] = useState<LatestPredictionResponse | null>(
    null,
  );
  const [predictionError, setPredictionError] = useState<string | null>(null);
  const [resolvedPredictionKey, setResolvedPredictionKey] = useState<
    string | null
  >(null);
  const [predictionSnapshots, setPredictionSnapshots] = useState<
    PredictionSnapshotListItem[]
  >([]);
  const predictionSnapshotsRef = useRef(predictionSnapshots);
  const [snapshotsReloadToken, setSnapshotsReloadToken] = useState(0);
  const [snapshotsLoadedKey, setSnapshotsLoadedKey] = useState<string | null>(
    null,
  );
  const [pendingJobId, setPendingJobId] = useState<string | null>(null);
  const [jobNotice, setJobNotice] = useState<string | null>(null);
  const [snapshotsDeleting, setSnapshotsDeleting] = useState(false);
  const [snapshotsDeleteError, setSnapshotsDeleteError] = useState<
    string | null
  >(null);
  const [adoptingPrediction, setAdoptingPrediction] = useState(false);
  const [adoptPredictionError, setAdoptPredictionError] = useState<
    string | null
  >(null);
  const [predictionEvaluation, setPredictionEvaluation] =
    useState<PredictionEvaluationResponse | null>(null);
  const [predictionEvaluationLoading, setPredictionEvaluationLoading] =
    useState(false);
  const [predictionEvaluationError, setPredictionEvaluationError] = useState<
    string | null
  >(null);

  const predictRequestRef = useRef(predictRequest);
  const resolveProRaceTacticRef = useRef(resolveProRaceTactic);
  const onPredictSuccessRef = useRef(onPredictSuccess);
  const onSnapshotsMutatedRef = useRef(onSnapshotsMutated);

  useEffect(() => {
    predictRequestRef.current = predictRequest;
    resolveProRaceTacticRef.current = resolveProRaceTactic;
    onPredictSuccessRef.current = onPredictSuccess;
    onSnapshotsMutatedRef.current = onSnapshotsMutated;
  }, [
    predictRequest,
    resolveProRaceTactic,
    onPredictSuccess,
    onSnapshotsMutated,
  ]);

  useEffect(() => {
    predictionSnapshotsRef.current = predictionSnapshots;
  }, [predictionSnapshots]);

  const predictionQueryKey = `${snapshotScopeKey}:${predictionVersionFromUrl ?? ""}`;
  const latestSnapshotVersion =
    predictionSnapshots[0]?.prediction_version ?? null;
  const adoptedSnapshotVersion = useMemo(() => {
    const adoptedRow = predictionSnapshots.find((row) => row.is_adopted);
    return adoptedRow?.prediction_version ?? null;
  }, [predictionSnapshots]);
  const latestAutoSnapshotVersion = useMemo(() => {
    const autoRow = predictionSnapshots.find(
      (row) => row.prediction_source === "auto",
    );
    return autoRow?.prediction_version ?? null;
  }, [predictionSnapshots]);
  const defaultSnapshotVersion =
    vessel === "pro"
      ? (adoptedSnapshotVersion ?? latestAutoSnapshotVersion)
      : latestSnapshotVersion;
  const snapshotsSettled = snapshotsLoadedKey === snapshotScopeKey;
  const snapshotsEmpty = snapshotsSettled && predictionSnapshots.length === 0;
  const predictionCacheHit = (() => {
    if (preferRaceCardOnly) {
      return prediction == null || prediction.race_id !== raceId;
    }
    if (snapshotsEmpty) {
      if (prediction != null && prediction.race_id === raceId) {
        return true;
      }
      return prediction == null;
    }
    if (prediction?.race_id !== raceId) {
      return false;
    }
    if (
      !predictionSnapshots.some(
        (row) => row.prediction_version === prediction.prediction_version,
      )
    ) {
      if (
        predictionVersionFromUrl == null ||
        prediction.prediction_version === predictionVersionFromUrl
      ) {
        return true;
      }
    }
    if (predictionVersionFromUrl == null) {
      if (!snapshotsSettled) {
        return (
          defaultSnapshotVersion == null ||
          prediction.prediction_version === defaultSnapshotVersion
        );
      }
      return (
        defaultSnapshotVersion != null &&
        prediction.prediction_version === defaultSnapshotVersion
      );
    }
    return prediction.prediction_version === predictionVersionFromUrl;
  })();
  const loading = loadedRaceId !== raceId;
  const predictionQueryLoading =
    !predictionCacheHit && resolvedPredictionKey !== predictionQueryKey;
  const snapshotsLoading = snapshotsLoadedKey !== snapshotScopeKey;

  const reloadSnapshots = useCallback(() => {
    invalidateRacePredictionCaches(raceId, { playSessionId });
    setSnapshotsLoadedKey(null);
    setSnapshotsReloadToken((value) => value + 1);
  }, [playSessionId, raceId]);

  const replaceQueryParams = useCallback(
    (updates: Record<string, string | null>): void => {
      const nextParams = new URLSearchParams(searchParams.toString());
      for (const [key, value] of Object.entries(updates)) {
        if (value === null) {
          nextParams.delete(key);
        } else {
          nextParams.set(key, value);
        }
      }
      const query = nextParams.toString();
      router.replace(
        query
          ? `${window.location.pathname}?${query}`
          : window.location.pathname,
        { scroll: false },
      );
    },
    [router, searchParams],
  );

  const markSnapshotsDeleted = useCallback(
    (deletedVersions: string[]) => {
      const deletedSet = new Set(deletedVersions);
      for (const version of deletedVersions) {
        recentlyDeletedVersionsRef.current.add(version);
      }
      setPredictionSnapshots((rows) => {
        const next = rows.filter(
          (row) => !deletedSet.has(row.prediction_version),
        );
        if (next.length === 0) {
          setPrediction(null);
          setPredictionError(null);
          setResolvedPredictionKey(`${snapshotScopeKey}:`);
        }
        return next;
      });
    },
    [snapshotScopeKey],
  );

  const resetPredictionAfterDelete = useCallback(
    (deletedVersions: string[]) => {
      const deletedSet = new Set(deletedVersions);
      const viewingVersion =
        predictionVersionFromUrl ?? prediction?.prediction_version ?? null;
      if (viewingVersion == null || !deletedSet.has(viewingVersion)) {
        return;
      }
      replaceQueryParams({ pv: null });
      setPredictionError(null);
      // 表示中のカードは維持し、最新取得完了まで opacity で待つ（レイアウトシフト抑制）
      setResolvedPredictionKey(null);
    },
    [
      prediction?.prediction_version,
      predictionVersionFromUrl,
      replaceQueryParams,
    ],
  );

  const runWithScrollPreserved = useCallback(
    async (action: () => Promise<void>): Promise<void> => {
      const scrollSnapshot = captureScrollPosition();
      try {
        await action();
      } finally {
        restoreScrollPositionAfterUpdate(scrollSnapshot);
      }
    },
    [],
  );

  const deleteSelectedSnapshot = useCallback(async (): Promise<void> => {
    if (!snapshotClient) {
      return;
    }
    const version =
      predictionVersionFromUrl ?? predictionSnapshots[0]?.prediction_version;
    if (!version) {
      return;
    }
    await runWithScrollPreserved(async () => {
      setSnapshotsDeleting(true);
      setSnapshotsDeleteError(null);
      try {
        const result = await snapshotClient.deleteByVersion(raceId, version);
        markSnapshotsDeleted(result.deleted_versions);
        resetPredictionAfterDelete(result.deleted_versions);
        reloadSnapshots();
        onSnapshotsMutatedRef.current?.();
      } catch (e) {
        setSnapshotsDeleteError(
          getErrorMessage(e, "予測履歴の削除に失敗しました"),
        );
      } finally {
        setSnapshotsDeleting(false);
      }
    });
  }, [
    predictionVersionFromUrl,
    predictionSnapshots,
    raceId,
    reloadSnapshots,
    markSnapshotsDeleted,
    resetPredictionAfterDelete,
    runWithScrollPreserved,
    snapshotClient,
  ]);

  const deleteAllSnapshots = useCallback(async (): Promise<void> => {
    if (!snapshotClient) {
      return;
    }
    await runWithScrollPreserved(async () => {
      setSnapshotsDeleting(true);
      setSnapshotsDeleteError(null);
      try {
        await snapshotClient.deleteAll(raceId);
        for (const row of predictionSnapshots) {
          recentlyDeletedVersionsRef.current.add(row.prediction_version);
        }
        setPredictionSnapshots([]);
        setSnapshotsLoadedKey(snapshotScopeKey);
        replaceQueryParams({ pv: null });
        setPrediction(null);
        setPredictionError(null);
        setResolvedPredictionKey(`${snapshotScopeKey}:`);
        reloadSnapshots();
        onSnapshotsMutatedRef.current?.();
      } catch (e) {
        setSnapshotsDeleteError(
          getErrorMessage(e, "予測履歴の一括削除に失敗しました"),
        );
      } finally {
        setSnapshotsDeleting(false);
      }
    });
  }, [
    raceId,
    predictionSnapshots,
    reloadSnapshots,
    replaceQueryParams,
    runWithScrollPreserved,
    snapshotClient,
    snapshotScopeKey,
  ]);

  const adoptPredictionVersion = useCallback(
    async (predictionVersion: string): Promise<void> => {
      if (vessel !== "pro") {
        return;
      }
      setAdoptingPrediction(true);
      setAdoptPredictionError(null);
      try {
        await putProAdoptedPrediction(raceId, predictionVersion);
        reloadSnapshots();
        if (
          predictionVersionFromUrl == null ||
          predictionVersionFromUrl === predictionVersion
        ) {
          setResolvedPredictionKey(null);
        }
        onSnapshotsMutatedRef.current?.();
      } catch (e) {
        setAdoptPredictionError(
          getErrorMessage(e, "採用予測の更新に失敗しました"),
        );
      } finally {
        setAdoptingPrediction(false);
      }
    },
    [predictionVersionFromUrl, raceId, reloadSnapshots, vessel],
  );

  const selectPredictionVersion = useCallback(
    (predictionVersion: string | null): void => {
      replaceQueryParams({ pv: predictionVersion });
    },
    [replaceQueryParams],
  );

  const clearPendingJob = useCallback((): void => {
    clearPredictionJobId(raceId);
    setPendingJobId(null);
    replaceQueryParams({ jid: null });
  }, [raceId, replaceQueryParams]);

  const setPendingJob = useCallback(
    (jobId: string): void => {
      savePredictionJobId(raceId, jobId);
      setPendingJobId(jobId);
      replaceQueryParams({ jid: jobId });
    },
    [raceId, replaceQueryParams],
  );

  const monitorPredictionJob = useCallback(
    async (jobId: string, source: "new" | "resume"): Promise<void> => {
      if (activeJobIdRef.current === jobId) return;
      activeJobIdRef.current = jobId;
      const token = ++pollingTokenRef.current;
      setPredicting(true);
      setPendingJobId(jobId);
      setJobNotice(
        source === "resume" ? "前回ジョブを復元して監視中である" : null,
      );

      let intervalMs = INITIAL_JOB_POLL_INTERVAL_MS;
      try {
        for (
          let attempts = 0;
          attempts < MAX_JOB_POLL_ATTEMPTS;
          attempts += 1
        ) {
          if (token !== pollingTokenRef.current) return;
          const status = await fetchJobStatus(jobId);
          if (status.status === "succeeded" && status.result) {
            clearPendingJob();
            const latest = mapPredictionResultToLatestResponse(status.result);
            replaceQueryParams({
              pv: latest.prediction_version,
              jid: null,
            });
            setPrediction(latest);
            setPredictionSnapshots((rows) =>
              mergePredictionSnapshotRows(
                [mapLatestPredictionToSnapshotListItem(latest)],
                rows,
              ),
            );
            setResolvedPredictionKey(
              `${snapshotScopeKey}:${latest.prediction_version}`,
            );
            setPredictionError(null);
            setJobNotice(null);
            reloadSnapshots();
            onPredictSuccessRef.current?.();
            return;
          }
          if (status.status === "failed" || status.status === "canceled") {
            clearPendingJob();
            throw new Error(
              status.error?.message ?? "予測ジョブが失敗しました",
            );
          }
          await new Promise((resolve) => setTimeout(resolve, intervalMs));
          intervalMs = Math.min(intervalMs * 2, MAX_JOB_POLL_INTERVAL_MS);
        }
        setPredictionError(
          "予測ジョブは継続中の可能性がある。ページ再訪時に結果を復元できる。",
        );
        setJobNotice("ジョブ監視を一時停止した。後で再訪すれば再開できる。");
      } finally {
        if (token === pollingTokenRef.current) {
          setPredicting(false);
        }
        if (activeJobIdRef.current === jobId) {
          activeJobIdRef.current = null;
        }
      }
    },
    [clearPendingJob, replaceQueryParams, reloadSnapshots, snapshotScopeKey],
  );

  useEffect(() => {
    if (snapshotScopeTrackRef.current !== snapshotScopeKey) {
      snapshotScopeTrackRef.current = snapshotScopeKey;
      recentlyDeletedVersionsRef.current = new Set();
    }
  }, [snapshotScopeKey]);

  useEffect(
    () => () => {
      pollingTokenRef.current += 1;
      activeJobIdRef.current = null;
    },
    [],
  );

  useEffect(() => {
    let canceled = false;
    void fetchRaceDetail(raceId)
      .then((data) => {
        if (!canceled) {
          setRace(data);
          setError(null);
        }
      })
      .catch((e) => {
        if (!canceled) {
          setError(getErrorMessage(e, "データの取得に失敗しました"));
        }
      })
      .finally(() => {
        if (!canceled) {
          setLoadedRaceId(raceId);
        }
      });
    return () => {
      canceled = true;
    };
  }, [raceId]);

  useEffect(() => {
    if (!snapshotClient) {
      return;
    }
    let canceled = false;
    const bypassCache = snapshotsReloadToken > 0;
    const applyLatestPrediction = (latest: LatestPredictionResponse): void => {
      setPrediction(latest);
      setPredictionSnapshots([mapLatestPredictionToSnapshotListItem(latest)]);
      setResolvedPredictionKey(
        `${snapshotScopeKey}:${latest.prediction_version}`,
      );
      setPredictionError(null);
    };
    const clearPredictionState = (): void => {
      setPrediction((currentPrediction) =>
        shouldPreservePredictionOnSnapshotReload(currentPrediction, raceId)
          ? currentPrediction
          : null,
      );
      setPredictionError(null);
      setResolvedPredictionKey(`${snapshotScopeKey}:`);
    };
    void snapshotClient
      .fetchSnapshots(raceId, bypassCache ? { bypass: true } : undefined)
      .then(async (rows) => {
        if (canceled) {
          return;
        }
        const merged =
          rows.length > 0
            ? rows
            : mergePredictionSnapshotRows(rows, predictionSnapshotsRef.current);
        setPredictionSnapshots(merged);
        if (merged.length > 0) {
          return;
        }
        // スナップショット一覧が空なら latest も存在しない。404 を避けるため latest は呼ばない。
        clearPredictionState();
      })
      .catch(async () => {
        if (canceled) {
          return;
        }
        setPredictionSnapshots([]);
        try {
          const latest = await restoreLatestPredictionFromServer(
            snapshotClient,
            raceId,
          );
          if (canceled) {
            return;
          }
          if (latest != null) {
            applyLatestPrediction(latest);
            return;
          }
        } catch (e) {
          if (!canceled) {
            setPredictionError(
              getErrorMessage(e, "予測結果の取得に失敗しました"),
            );
          }
          return;
        }
        clearPredictionState();
      })
      .finally(() => {
        if (!canceled) {
          setSnapshotsLoadedKey(snapshotScopeKey);
        }
      });
    return () => {
      canceled = true;
    };
  }, [
    raceId,
    vessel,
    playSessionId,
    snapshotClient,
    snapshotScopeKey,
    snapshotsReloadToken,
  ]);

  useEffect(() => {
    if (!snapshotClient) {
      return;
    }
    if (predictionCacheHit) {
      return;
    }
    // 履歴一覧確定前に latest を叩くと全削除直後などで 404 になる
    if (predictionVersionFromUrl == null && !snapshotsSettled) {
      return;
    }
    if (snapshotsEmpty) {
      return;
    }

    let canceled = false;
    void (async () => {
      const requestedVersion = preferRaceCardOnly
        ? null
        : (predictionVersionFromUrl ?? defaultSnapshotVersion);
      let targetVersion = requestedVersion;
      if (targetVersion == null) {
        if (!canceled) {
          setPrediction(null);
          setPredictionError(null);
          setResolvedPredictionKey(predictionQueryKey);
        }
        return;
      }
      if (recentlyDeletedVersionsRef.current.has(targetVersion)) {
        targetVersion = defaultSnapshotVersion;
      } else if (
        snapshotsSettled &&
        !predictionSnapshots.some(
          (row) => row.prediction_version === targetVersion,
        )
      ) {
        if (
          prediction?.prediction_version === targetVersion &&
          prediction.race_id === raceId
        ) {
          if (!canceled) {
            setResolvedPredictionKey(predictionQueryKey);
          }
          return;
        }
        targetVersion = defaultSnapshotVersion;
      }
      if (targetVersion == null) {
        if (!canceled) {
          setPrediction(null);
          setPredictionError(null);
          setResolvedPredictionKey(predictionQueryKey);
        }
        return;
      }
      if (
        requestedVersion != null &&
        targetVersion !== requestedVersion &&
        predictionVersionFromUrl != null
      ) {
        replaceQueryParams({ pv: null });
      }
      try {
        const loaded = await snapshotClient.fetchByVersion(
          raceId,
          targetVersion,
        );
        if (!canceled) {
          setPrediction(loaded);
          setPredictionError(null);
        }
      } catch (e) {
        if (!canceled) {
          setPrediction(null);
          setPredictionError(
            isPredictionNotFoundError(e)
              ? null
              : getErrorMessage(e, "予測結果の取得に失敗しました"),
          );
        }
      } finally {
        if (!canceled) {
          setResolvedPredictionKey(predictionQueryKey);
        }
      }
    })();
    return () => {
      canceled = true;
    };
  }, [
    raceId,
    vessel,
    playSessionId,
    predictionVersionFromUrl,
    predictionCacheHit,
    predictionQueryKey,
    predictionSnapshots,
    replaceQueryParams,
    snapshotClient,
    snapshotsSettled,
    snapshotsEmpty,
    defaultSnapshotVersion,
    preferRaceCardOnly,
    prediction,
  ]);

  useEffect(() => {
    if (predictionQueryLoading) {
      return;
    }
    if (!predictionCacheHit) {
      return;
    }
    if (
      prediction == null ||
      prediction.race_id !== raceId ||
      prediction.decision !== "BET" ||
      prediction.tickets.length === 0
    ) {
      return;
    }
    const syncedWithUrl =
      predictionVersionFromUrl == null ||
      prediction.prediction_version === predictionVersionFromUrl;
    if (!syncedWithUrl) {
      return;
    }

    // 結果未確定時は評価スナップショットが存在しないため API を呼ばない（404 のコンソールノイズ回避）
    if (!race?.result_confirmed) {
      return;
    }

    let canceled = false;

    const fetchEvaluation =
      vessel === "play" && playSessionId
        ? fetchStoredPlayPredictionEvaluation(
            playSessionId,
            raceId,
            prediction.prediction_version,
          )
        : fetchStoredPredictionEvaluation(
            raceId,
            prediction.prediction_version,
          );

    void (async () => {
      setPredictionEvaluationLoading(true);
      setPredictionEvaluationError(null);
      try {
        const stored = await fetchEvaluation;
        if (!canceled) {
          setPredictionEvaluation(stored);
        }
      } catch (e) {
        if (!canceled) {
          setPredictionEvaluation(null);
          setPredictionEvaluationError(
            getErrorMessage(e, "保存済み評価の取得に失敗しました"),
          );
        }
      } finally {
        if (!canceled) {
          setPredictionEvaluationLoading(false);
        }
      }
    })();

    return () => {
      canceled = true;
    };
  }, [
    raceId,
    vessel,
    playSessionId,
    race?.result_confirmed,
    prediction,
    predictionVersionFromUrl,
    predictionCacheHit,
    predictionQueryLoading,
  ]);

  useEffect(() => {
    const jobIdFromQuery = searchParams.get("jid");
    const jobIdFromStorage = loadPredictionJobId(raceId);
    const restoredJobId = jobIdFromQuery ?? jobIdFromStorage;
    if (!restoredJobId) return;
    if (!jobIdFromQuery) {
      replaceQueryParams({ jid: restoredJobId });
    }
    if (activeJobIdRef.current === restoredJobId) return;
    void monitorPredictionJob(restoredJobId, "resume");
  }, [raceId, searchParams, monitorPredictionJob, replaceQueryParams]);

  const onPredict = useCallback(async (): Promise<void> => {
    if (predicting) return;
    setPredicting(true);
    setPredictionError(null);
    setRefreshError(null);
    setJobNotice(null);
    try {
      try {
        const info = await refreshRaceData(raceId);
        setRefreshInfo(info);
        const data = await fetchRaceDetail(raceId);
        setRace(data);
      } catch (e) {
        setRefreshError(
          getErrorMessage(
            e,
            "最新データの取得に失敗したため、既存データで予測を継続しました",
          ),
        );
      }
      const baseRequest = predictRequestRef.current;
      const resolvedTactic = resolveProRaceTacticRef.current?.();
      const accepted = await predictRace(raceId, {
        ...baseRequest,
        ...(resolvedTactic
          ? {
              pro_race_tactic: resolvedTactic,
              strategy_mode: "single_race_opt" as const,
            }
          : resolvedTactic === null
            ? { strategy_mode: "long_horizon" as const }
            : {}),
      });
      setPendingJob(accepted.job_id);
      await monitorPredictionJob(accepted.job_id, "new");
    } catch (e) {
      setPredictionError(getErrorMessage(e, "予測実行に失敗しました"));
      setPredicting(false);
    }
  }, [raceId, predicting, monitorPredictionJob, setPendingJob]);

  const evaluationVersionMatch =
    predictionEvaluation?.prediction_version === prediction?.prediction_version;

  return {
    race,
    loading,
    error,
    refreshInfo,
    refreshError,
    predicting,
    prediction,
    predictionError,
    predictionQueryLoading,
    predictionSnapshots,
    snapshotsLoading,
    jobNotice,
    pendingJobId,
    onPredict,
    selectPredictionVersion,
    reloadPredictionSnapshots: reloadSnapshots,
    deleteSelectedSnapshot,
    deleteAllSnapshots,
    snapshotsDeleting,
    snapshotsDeleteError,
    adoptPredictionVersion,
    adoptingPrediction,
    adoptPredictionError,
    defaultSnapshotVersion,
    replaceQueryParams,
    predictionEvaluation:
      race?.result_confirmed && evaluationVersionMatch
        ? predictionEvaluation
        : null,
    predictionEvaluationLoading: race?.result_confirmed
      ? predictionEvaluationLoading
      : false,
    predictionEvaluationError: race?.result_confirmed
      ? predictionEvaluationError
      : null,
  };
}

/** PLAY セッション状態（残額・レース確定状態）を取得する */
export function usePlaySessionRecord(playSessionId: string | undefined) {
  const [reloadToken, setReloadToken] = useState(0);
  const [snapshot, setSnapshot] = useState<{
    sessionId: string;
    token: number;
    record: PlaySessionRecord | null;
  } | null>(null);

  const reload = useCallback(() => {
    if (playSessionId) {
      invalidatePlaySessionCache(playSessionId);
    }
    setReloadToken((value) => value + 1);
  }, [playSessionId]);

  useEffect(() => {
    if (!playSessionId) {
      return;
    }
    let canceled = false;
    void fetchPlaySession(playSessionId)
      .then((record) => {
        if (!canceled) {
          setSnapshot({
            sessionId: playSessionId,
            token: reloadToken,
            record,
          });
        }
      })
      .catch(() => {
        if (!canceled) {
          setSnapshot({
            sessionId: playSessionId,
            token: reloadToken,
            record: null,
          });
        }
      });
    return () => {
      canceled = true;
    };
  }, [playSessionId, reloadToken]);

  const record =
    snapshot != null && snapshot.sessionId === playSessionId
      ? snapshot.record
      : null;
  const remaining = record?.remaining_budget_jpy ?? null;
  const loading =
    playSessionId != null &&
    (snapshot == null ||
      snapshot.sessionId !== playSessionId ||
      snapshot.token !== reloadToken);

  return { record, remaining, loading, reload };
}

/** PLAY セッション残額を取得する */
export function usePlaySessionBalance(playSessionId: string | undefined) {
  const { remaining, loading, reload } = usePlaySessionRecord(playSessionId);
  return { remaining, loading, reload };
}
