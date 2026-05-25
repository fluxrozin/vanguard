"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import {
  fetchJobStatus,
  fetchLatestPrediction,
  fetchPlaySession,
  fetchPredictionByVersion,
  fetchRaceDetail,
  predictRace,
  refreshRaceData,
} from "@/lib/api-client";
import { getErrorMessage } from "@/lib/format-utils";
import {
  clearPredictionJobId,
  loadPredictionJobId,
  savePredictionJobId,
} from "@/lib/prediction-job";
import type {
  LatestPredictionResponse,
  PredictRaceRequestInput,
  RaceDetail,
  RefreshRaceResponse,
} from "@/lib/types";

const MAX_JOB_POLL_ATTEMPTS = 45;
const INITIAL_JOB_POLL_INTERVAL_MS = 500;
const MAX_JOB_POLL_INTERVAL_MS = 2000;

export interface UseV2RacePredictOptions {
  raceId: string;
  predictRequest: PredictRaceRequestInput;
  onPredictSuccess?: () => void;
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
  jobNotice: string | null;
  pendingJobId: string | null;
  onPredict: () => Promise<void>;
  replaceQueryParams: (updates: Record<string, string | null>) => void;
}

export function useV2RacePredict({
  raceId,
  predictRequest,
  onPredictSuccess,
}: UseV2RacePredictOptions): UseV2RacePredictResult {
  const router = useRouter();
  const searchParams = useSearchParams();
  const predictionVersionFromUrl = searchParams.get("pv");

  const [race, setRace] = useState<RaceDetail | null>(null);
  const [loading, setLoading] = useState(true);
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
  const [predictionQueryLoading, setPredictionQueryLoading] = useState(false);
  const [pendingJobId, setPendingJobId] = useState<string | null>(null);
  const [jobNotice, setJobNotice] = useState<string | null>(null);

  const pollingTokenRef = useRef(0);
  const activeJobIdRef = useRef<string | null>(null);
  const predictRequestRef = useRef(predictRequest);
  const onPredictSuccessRef = useRef(onPredictSuccess);

  useEffect(() => {
    predictRequestRef.current = predictRequest;
    onPredictSuccessRef.current = onPredictSuccess;
  }, [predictRequest, onPredictSuccess]);

  const predictionQueryKey = `${raceId}:${predictionVersionFromUrl ?? ""}`;
  const predictionCacheHit =
    predictionVersionFromUrl == null
      ? prediction?.race_id === raceId
      : prediction?.race_id === raceId &&
        prediction.prediction_version === predictionVersionFromUrl;
  const [syncedPredictionQueryKey, setSyncedPredictionQueryKey] =
    useState(predictionQueryKey);
  if (predictionQueryKey !== syncedPredictionQueryKey) {
    setSyncedPredictionQueryKey(predictionQueryKey);
    if (!predictionCacheHit) {
      setPredictionQueryLoading(true);
    }
  }
  if (predictionCacheHit && predictionQueryLoading) {
    setPredictionQueryLoading(false);
  }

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
      );
    },
    [router, searchParams],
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
            replaceQueryParams({
              pv: status.result.prediction_version,
              jid: null,
            });
            setPrediction({
              race_id: status.result.race_id,
              prediction_version: status.result.prediction_version,
              generated_at: status.result.generated_at,
              data_version: status.result.data_version,
              snapshot_at: status.result.snapshot_at,
              fallback_used: status.result.fallback_used,
              realtime_ml_diagnostics: status.result
                .realtime_ml_diagnostics ?? {
                attempted: false,
                success: false,
              },
              computed_minutes_before: status.result.computed_minutes_before,
              applied_minutes_before: status.result.applied_minutes_before,
              decision: status.result.decision,
              no_bet_reason_code: status.result.no_bet_reason_code,
              no_bet_reason_label: status.result.no_bet_reason_label,
              no_bet_next_action: status.result.no_bet_next_action,
              no_bet_reason_code_by_bet_type:
                status.result.no_bet_reason_code_by_bet_type,
              no_bet_reason_label_by_bet_type:
                status.result.no_bet_reason_label_by_bet_type,
              no_bet_next_action_by_bet_type:
                status.result.no_bet_next_action_by_bet_type,
              no_bet_status_by_bet_type:
                status.result.no_bet_status_by_bet_type,
              no_bet_reason: status.result.no_bet_reason,
              tickets: status.result.tickets,
              reference_tickets: status.result.reference_tickets,
              strategy_summary: status.result.strategy_summary,
              bet_recommendation_score: status.result.bet_recommendation_score,
              bet_recommendation_stars: status.result.bet_recommendation_stars,
              single_race_preset: status.result.single_race_preset ?? null,
              single_race_applied_options:
                status.result.single_race_applied_options ?? null,
              session_mode: status.result.session_mode ?? "pro",
              play_session_id: status.result.play_session_id ?? null,
              pro_race_tactic: status.result.pro_race_tactic ?? null,
            });
            setPredictionError(null);
            setJobNotice(null);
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
    [clearPendingJob, replaceQueryParams],
  );

  useEffect(
    () => () => {
      pollingTokenRef.current += 1;
      activeJobIdRef.current = null;
    },
    [],
  );

  const [loadedRaceId, setLoadedRaceId] = useState(raceId);
  if (raceId !== loadedRaceId) {
    setLoadedRaceId(raceId);
    setLoading(true);
    setError(null);
  }

  useEffect(() => {
    let canceled = false;
    void fetchRaceDetail(raceId)
      .then((data) => {
        if (!canceled) {
          setRace(data);
        }
      })
      .catch((e) => {
        if (!canceled) {
          setError(getErrorMessage(e, "データの取得に失敗しました"));
        }
      })
      .finally(() => {
        if (!canceled) {
          setLoading(false);
        }
      });
    return () => {
      canceled = true;
    };
  }, [raceId]);

  useEffect(() => {
    if (predictionCacheHit) {
      return;
    }
    let canceled = false;
    void (async () => {
      try {
        const loaded = predictionVersionFromUrl
          ? await fetchPredictionByVersion(raceId, predictionVersionFromUrl)
          : await fetchLatestPrediction(raceId);
        if (!canceled) {
          setPrediction(loaded);
          setPredictionError(null);
        }
      } catch (e) {
        if (predictionVersionFromUrl) {
          try {
            const latest = await fetchLatestPrediction(raceId);
            if (!canceled) {
              setPrediction(latest);
              setPredictionError(
                `指定バージョン(${predictionVersionFromUrl})が見つからないため最新予測を表示しました`,
              );
            }
            return;
          } catch {
            // latest 取得にも失敗した場合は下の共通処理に流す
          }
        }
        if (!canceled) {
          setPrediction(null);
          setPredictionError(
            getErrorMessage(e, "予測結果の取得に失敗しました"),
          );
        }
      } finally {
        if (!canceled) {
          setPredictionQueryLoading(false);
        }
      }
    })();
    return () => {
      canceled = true;
    };
  }, [raceId, predictionVersionFromUrl, predictionCacheHit]);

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
      const accepted = await predictRace(raceId, predictRequestRef.current);
      setPendingJob(accepted.job_id);
      await monitorPredictionJob(accepted.job_id, "new");
    } catch (e) {
      setPredictionError(getErrorMessage(e, "予測実行に失敗しました"));
      setPredicting(false);
    }
  }, [raceId, predicting, monitorPredictionJob, setPendingJob]);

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
    jobNotice,
    pendingJobId,
    onPredict,
    replaceQueryParams,
  };
}

/** PLAY セッション残額を取得する */
export function usePlaySessionBalance(playSessionId: string | undefined) {
  const [remaining, setRemaining] = useState<number | null>(null);
  const [loading, setLoading] = useState(Boolean(playSessionId));
  const [reloadToken, setReloadToken] = useState(0);

  const [syncedSessionId, setSyncedSessionId] = useState(playSessionId);
  if (playSessionId !== syncedSessionId) {
    setSyncedSessionId(playSessionId);
    if (!playSessionId) {
      setRemaining(null);
      setLoading(false);
    } else {
      setLoading(true);
    }
  }

  const reload = useCallback(() => {
    setLoading(true);
    setReloadToken((value) => value + 1);
  }, []);

  useEffect(() => {
    if (!playSessionId) {
      return;
    }
    let canceled = false;
    void fetchPlaySession(playSessionId)
      .then((record) => {
        if (!canceled) {
          setRemaining(record.remaining_budget_jpy);
        }
      })
      .catch(() => {
        if (!canceled) {
          setRemaining(null);
        }
      })
      .finally(() => {
        if (!canceled) {
          setLoading(false);
        }
      });
    return () => {
      canceled = true;
    };
  }, [playSessionId, reloadToken]);

  return { remaining, loading, reload };
}
