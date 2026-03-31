"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RaceCardTable } from "@/components/race-card-table";
import { PredictionResultCard } from "@/components/prediction-result-card";
import {
  fetchJobStatus,
  fetchLatestPrediction,
  fetchPredictionByVersion,
  fetchRaceDetail,
  predictRace,
  refreshRaceData,
} from "@/lib/api-client";
import {
  formatJstTimestamp,
  formatDataVersionTimestamp,
  formatLastUpdatedText,
  getErrorMessage,
  gradeColors,
} from "@/lib/format-utils";
import type {
  LatestPredictionResponse,
  RaceDetail,
  RefreshRaceResponse,
} from "@/lib/types";
import {
  clearPredictionJobId,
  loadPredictionJobId,
  savePredictionJobId,
} from "@/lib/prediction-job";

const MAX_JOB_POLL_ATTEMPTS = 45;
const INITIAL_JOB_POLL_INTERVAL_MS = 500;
const MAX_JOB_POLL_INTERVAL_MS = 2000;
type StrategyMode = "long_horizon" | "single_race_opt";

export default function RaceDetailPage() {
  const params = useParams<{ raceId: string }>();
  const router = useRouter();
  const searchParams = useSearchParams();
  const raceId = params.raceId;
  const backDate = searchParams.get("date") ?? "";
  const backCourse = searchParams.get("course") ?? "";
  const predictionVersionFromUrl = searchParams.get("pv");
  const backHref = (() => {
    const p = new URLSearchParams();
    if (backDate) p.set("date", backDate);
    if (backCourse) p.set("course", backCourse);
    const query = p.toString();
    return query ? `/?${query}` : "/";
  })();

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
  const [pendingJobId, setPendingJobId] = useState<string | null>(null);
  const [jobNotice, setJobNotice] = useState<string | null>(null);
  const [strategyMode, setStrategyMode] =
    useState<StrategyMode>("long_horizon");
  const pollingTokenRef = useRef(0);
  const activeJobIdRef = useRef<string | null>(null);

  const loadDetail = useCallback(async (id: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchRaceDetail(id);
      setRace(data);
    } catch (e) {
      setError(getErrorMessage(e, "データの取得に失敗しました"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (raceId) loadDetail(raceId);
  }, [raceId, loadDetail]);

  useEffect(
    () => () => {
      pollingTokenRef.current += 1;
      activeJobIdRef.current = null;
    },
    [],
  );

  useEffect(() => {
    let canceled = false;
    async function loadPredictionByQuery(
      id: string,
      predictionVersion: string | null,
    ): Promise<void> {
      try {
        const loaded = predictionVersion
          ? await fetchPredictionByVersion(id, predictionVersion)
          : await fetchLatestPrediction(id);
        if (!canceled) {
          setPrediction(loaded);
          setPredictionError(null);
        }
      } catch (e) {
        if (predictionVersion) {
          try {
            const latest = await fetchLatestPrediction(id);
            if (!canceled) {
              setPrediction(latest);
              setPredictionError(
                `指定バージョン(${predictionVersion})が見つからないため最新予測を表示しました`,
              );
            }
            return;
          } catch {
            // latest 取得にも失敗した場合は下の共通処理に流す。
          }
        }
        if (!canceled) {
          setPrediction(null);
          setPredictionError(
            getErrorMessage(e, "予測結果の取得に失敗しました"),
          );
        }
      }
    }
    if (raceId) {
      loadPredictionByQuery(raceId, predictionVersionFromUrl);
    }
    return () => {
      canceled = true;
    };
  }, [raceId, predictionVersionFromUrl]);

  const replaceQueryParams = useCallback(
    (updates: Record<string, string | null>): void => {
      if (!raceId) return;
      const nextParams = new URLSearchParams(searchParams.toString());
      for (const [key, value] of Object.entries(updates)) {
        if (value === null) {
          nextParams.delete(key);
        } else {
          nextParams.set(key, value);
        }
      }
      const query = nextParams.toString();
      router.replace(query ? `/race/${raceId}?${query}` : `/race/${raceId}`);
    },
    [raceId, router, searchParams],
  );

  const setPendingJob = useCallback(
    (jobId: string): void => {
      if (!raceId) return;
      savePredictionJobId(raceId, jobId);
      setPendingJobId(jobId);
      replaceQueryParams({ jid: jobId });
    },
    [raceId, replaceQueryParams],
  );

  const clearPendingJob = useCallback((): void => {
    if (!raceId) return;
    clearPredictionJobId(raceId);
    setPendingJobId(null);
    replaceQueryParams({ jid: null });
  }, [raceId, replaceQueryParams]);

  const monitorPredictionJob = useCallback(
    async (jobId: string, source: "new" | "resume"): Promise<void> => {
      if (!raceId) return;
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
        for (let attempts = 0; attempts < MAX_JOB_POLL_ATTEMPTS; attempts += 1) {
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
              no_bet_status_by_bet_type: status.result.no_bet_status_by_bet_type,
              no_bet_reason: status.result.no_bet_reason,
              tickets: status.result.tickets,
              reference_tickets: status.result.reference_tickets,
              strategy_summary: status.result.strategy_summary,
            });
            setPredictionError(null);
            setJobNotice(null);
            return;
          }
          if (status.status === "failed" || status.status === "canceled") {
            clearPendingJob();
            throw new Error(status.error?.message ?? "予測ジョブが失敗しました");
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
    [raceId, clearPendingJob, replaceQueryParams],
  );

  useEffect(() => {
    if (!raceId) return;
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
    if (!raceId) return;
    if (predicting) return;
    setPredicting(true);
    setPredictionError(null);
    setRefreshError(null);
    setJobNotice(null);
    try {
      try {
        const info = await refreshRaceData(raceId);
        setRefreshInfo(info);
        await loadDetail(raceId);
      } catch (e) {
        setRefreshError(
          getErrorMessage(
            e,
            "最新データの取得に失敗したため、既存データで予測を継続しました",
          ),
        );
      }
      const accepted = await predictRace(raceId, {
        use_latest_data: true,
        allow_fallback: true,
        strategy_mode: strategyMode,
      });
      setPendingJob(accepted.job_id);
      await monitorPredictionJob(accepted.job_id, "new");
    } catch (e) {
      setPredictionError(getErrorMessage(e, "予測実行に失敗しました"));
      setPredicting(false);
    }
  }, [raceId, loadDetail, predicting, monitorPredictionJob, setPendingJob]);

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="space-y-4">
        <Link href={backHref}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="mr-2 h-4 w-4" />
            レース一覧に戻る
          </Button>
        </Link>
        <div className="border-destructive/50 bg-destructive/10 text-destructive rounded-lg border p-4 text-sm">
          {error}
        </div>
      </div>
    );
  }

  if (!race) return null;

  return (
    <div className="space-y-6">
      <Link href={backHref} className="mb-4 inline-block">
        <Button variant="ghost" size="sm">
          <ArrowLeft className="mr-2 h-4 w-4" />
          レース一覧に戻る
        </Button>
      </Link>

      <Card>
        <CardHeader>
          <CardTitle className="flex flex-wrap items-center gap-3">
            <span className="bg-muted text-foreground inline-flex h-9 min-w-14 shrink-0 items-center justify-center rounded-md border px-2 text-sm font-semibold">
              {race.race_number}R
            </span>
            <span className="text-xl">{race.race_name}</span>
            {race.grade && (
              <Badge
                className={gradeColors[race.grade] ?? "bg-gray-500 text-white"}
              >
                {race.grade}
              </Badge>
            )}
          </CardTitle>
        </CardHeader>
        <CardContent className="text-muted-foreground flex flex-wrap gap-x-4 gap-y-1 text-sm">
          <span>{race.course_name}</span>
          <span>
            {race.track_type}
            {race.distance}m
          </span>
          <span>{race.track_condition}</span>
          <span>{race.weather}</span>
          <span>{race.starter_count}頭</span>
          <span>{race.race_date}</span>
          <span>
            最終更新: {formatLastUpdatedText(race)}
            {race.db_timestamp_source ? ` (${race.db_timestamp_source})` : ""}
          </span>
        </CardContent>
      </Card>

      <div>
        <h3 className="mb-3 text-lg font-semibold">出馬表</h3>
        <RaceCardTable entries={race.entries} />
      </div>

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">予測実行</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="space-y-1">
            <p className="text-muted-foreground text-xs font-medium">モード</p>
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant={strategyMode === "long_horizon" ? "default" : "outline"}
                size="sm"
                onClick={() => setStrategyMode("long_horizon")}
                disabled={predicting}
              >
                長期運用
              </Button>
              <Button
                type="button"
                variant={
                  strategyMode === "single_race_opt" ? "default" : "outline"
                }
                size="sm"
                onClick={() => setStrategyMode("single_race_opt")}
                disabled={predicting}
              >
                単体レース最適化
              </Button>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              onClick={onPredict}
              disabled={predicting}
              variant="default"
            >
              {predicting ? "データ更新・予測中..." : "予測実行"}
            </Button>
          </div>

          {refreshInfo && (
            <div className="bg-muted/40 rounded-md border p-3 text-sm">
              <p>最終更新: {formatJstTimestamp(refreshInfo.snapshot_at)}</p>
              <p className="hidden sm:block">
                データ世代:{" "}
                {formatDataVersionTimestamp(refreshInfo.data_version)}
              </p>
            </div>
          )}
          {refreshError && (
            <div className="border-destructive/50 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
              {refreshError}
            </div>
          )}
          {predictionError && (
            <div className="border-destructive/50 bg-destructive/10 text-destructive rounded-md border p-3 text-sm">
              {predictionError}
            </div>
          )}
          {jobNotice && (
            <div className="rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
              {jobNotice}
              {pendingJobId && (
                <p className="mt-1 break-all text-xs">job_id: {pendingJobId}</p>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {prediction && <PredictionResultCard prediction={prediction} />}
    </div>
  );
}
