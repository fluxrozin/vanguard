"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { PlayRaceStanceField } from "@/components/v2/play-race-stance-field";
import { PredictionTimelinePanel } from "@/components/v2/prediction-timeline-panel";
import { V2PredictionResult } from "@/components/v2/v2-prediction-result";
import { V2RaceDetailLayout } from "@/components/v2/v2-race-detail-layout";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RaceCardTable } from "@/components/race-card-table";
import {
  usePlaySessionRecord,
  useV2RacePredict,
} from "@/lib/use-v2-race-predict";
import { redirectUnlessPlaySession } from "@/lib/v2-route-guards";
import { useV2Session } from "@/lib/use-v2-session";
import {
  formatJstTimestamp,
  formatDataVersionTimestamp,
  formatLastUpdatedText,
  formatYen,
  gradeColors,
} from "@/lib/format-utils";
import type { PlayRaceDecision } from "@/lib/types";
import type { PlayRaceStanceUiKey } from "@/constants/play-race-stance";

function V2PlayRaceDetailContent() {
  const params = useParams<{ raceId: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const raceId = params.raceId;
  const backDate = searchParams.get("date") ?? "";
  const backCourse = searchParams.get("course") ?? "";
  const predictionVersionFromUrl = searchParams.get("pv");
  const session = useV2Session();
  const playSessionId = session?.playSessionId;
  const [playRaceStance, setPlayRaceStance] =
    useState<PlayRaceStanceUiKey>("normal");

  const backHref = (() => {
    const p = new URLSearchParams();
    if (backDate) p.set("date", backDate);
    if (backCourse) p.set("course", backCourse);
    const query = p.toString();
    return query ? `/v2/play/races?${query}` : "/v2/play/races";
  })();

  useEffect(() => {
    redirectUnlessPlaySession(router);
  }, [router, session]);

  const {
    record: playRecord,
    remaining,
    loading: sessionLoading,
    reload: reloadSession,
  } = usePlaySessionRecord(playSessionId);

  useEffect(() => {
    if (remaining != null && remaining <= 0) {
      router.replace("/v2/play");
    }
  }, [remaining, router]);

  const predictRequest = useMemo(
    () => ({
      session_mode: "play" as const,
      strategy_mode: "long_horizon" as const,
      play_session_id: playSessionId ?? null,
      play_race_stance: playRaceStance,
    }),
    [playSessionId, playRaceStance],
  );

  const {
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
    reloadPredictionSnapshots,
    deleteSelectedSnapshot,
    deleteAllSnapshots,
    snapshotsDeleting,
    snapshotsDeleteError,
  } = useV2RacePredict({
    raceId,
    vessel: "play",
    playSessionId,
    predictRequest,
    onPredictSuccess: reloadSession,
    onSnapshotsMutated: reloadSession,
  });

  const raceDecision: PlayRaceDecision | undefined =
    playRecord?.race_decisions?.[raceId];
  const isRaceResolved =
    raceDecision?.status === "committed" || raceDecision?.status === "passed";
  const showPurchasePanel =
    prediction?.decision === "BET" &&
    raceDecision?.status === "pending" &&
    raceDecision.prediction_version === prediction.prediction_version;

  const handlePredict = useCallback(() => {
    void onPredict();
  }, [onPredict]);

  const handlePurchaseResolved = useCallback(() => {
    reloadSession();
    reloadPredictionSnapshots();
  }, [reloadSession, reloadPredictionSnapshots]);

  if (loading || sessionLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  if (remaining != null && remaining <= 0) {
    return (
      <div className="space-y-4">
        <p className="text-sm font-medium text-amber-700">
          予算を使い切った。残額画面へ戻る。
        </p>
        <Button variant="outline" size="sm" asChild>
          <Link href="/v2/play">残額を確認</Link>
        </Button>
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
    <V2RaceDetailLayout
      toolbar={
        <div className="flex flex-wrap items-center justify-between gap-3">
          <Link href={backHref} className="inline-block">
            <Button variant="ghost" size="sm">
              <ArrowLeft className="mr-2 h-4 w-4" />
              レース一覧に戻る
            </Button>
          </Link>
          {remaining != null && (
            <p className="text-sm tabular-nums">
              残額:{" "}
              <span className="text-lg font-semibold">
                {remaining.toLocaleString("ja-JP")} 円
              </span>
            </p>
          )}
        </div>
      }
      raceHeader={
        <Card>
          <CardHeader>
            <CardTitle className="flex flex-wrap items-center gap-3">
              <span className="bg-muted text-foreground inline-flex h-9 min-w-14 shrink-0 items-center justify-center rounded-md border px-2 text-sm font-semibold">
                {race.race_number}R
              </span>
              <span className="text-xl">{race.race_name}</span>
              {race.grade && (
                <Badge
                  className={
                    gradeColors[race.grade] ?? "bg-gray-500 text-white"
                  }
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
            <span>{race.starter_count}頭</span>
            <span>{race.race_date}</span>
            <span>最終更新: {formatLastUpdatedText(race)}</span>
          </CardContent>
        </Card>
      }
      entryTable={<RaceCardTable entries={race.entries} />}
      predictionPanel={
        <>
          {!snapshotsLoading && (
            <PredictionTimelinePanel
              items={predictionSnapshots}
              selectedVersion={predictionVersionFromUrl}
              onSelect={selectPredictionVersion}
              disabled={predicting}
              deleting={snapshotsDeleting}
              deleteError={snapshotsDeleteError}
              onDeleteSelected={deleteSelectedSnapshot}
              onDeleteAll={deleteAllSnapshots}
            />
          )}

          {prediction && (
            <div
              className={
                predictionQueryLoading
                  ? "pointer-events-none opacity-60 transition-opacity"
                  : undefined
              }
              aria-busy={predictionQueryLoading}
            >
              <V2PredictionResult
                prediction={prediction}
                race={race}
                playPurchase={
                  showPurchasePanel && playSessionId
                    ? {
                        playSessionId,
                        remainingJpy: remaining,
                        onResolved: handlePurchaseResolved,
                      }
                    : undefined
                }
              />
            </div>
          )}

          {raceDecision?.status === "committed" && (
            <div className="rounded-md border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-900">
              購入確定済み — {formatYen(raceDecision.spent_jpy)}{" "}
              を残額から控除した。
            </div>
          )}

          {raceDecision?.status === "passed" && (
            <div className="bg-muted/40 text-muted-foreground rounded-md border p-3 text-sm">
              見送り確定済み — 残額は控除していない。
            </div>
          )}

          {prediction?.decision === "NO_BET" && !isRaceResolved && (
            <div className="rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
              現時点では購入推奨なし。オッズ更新後に再予測できる。残額は確定まで変わらない。
            </div>
          )}

          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-base">予測実行</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <PlayRaceStanceField
                value={playRaceStance}
                onChange={setPlayRaceStance}
                disabled={predicting || isRaceResolved}
                remainingJpy={remaining}
              />
              <Button
                type="button"
                onClick={handlePredict}
                disabled={
                  predicting ||
                  isRaceResolved ||
                  (remaining != null && remaining <= 0)
                }
              >
                {predicting ? "データ更新・予測中..." : "予測実行"}
              </Button>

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
                    <p className="mt-1 text-xs break-all">
                      job_id: {pendingJobId}
                    </p>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        </>
      }
    />
  );
}

export default function V2PlayRaceDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="space-y-4">
          <Skeleton className="h-8 w-48" />
          <Skeleton className="h-32 w-full" />
        </div>
      }
    >
      <V2PlayRaceDetailContent />
    </Suspense>
  );
}
