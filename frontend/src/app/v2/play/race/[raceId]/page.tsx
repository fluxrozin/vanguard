"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { PlayRaceStanceField } from "@/components/v2/play-race-stance-field";
import { PredictionTimelinePanel } from "@/components/v2/prediction-timeline-panel";
import { V2PredictionResult } from "@/components/v2/v2-prediction-result";
import { V2RaceDetailLayout } from "@/components/v2/v2-race-detail-layout";
import { V2RaceStickyHeader } from "@/components/v2/v2-race-sticky-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RaceCardTable } from "@/components/race-card-table";
import { useV2RacePredict } from "@/lib/use-v2-race-predict";
import { useV2PlaySession } from "@/lib/v2-play-session-context";
import { useV2RaceSiblingNav } from "@/lib/use-v2-race-sibling-nav";
import {
  redirectUnlessPlaySession,
  returnToProHome,
} from "@/lib/v2-route-guards";
import { useV2Session } from "@/lib/use-v2-session";
import {
  formatJstTimestamp,
  formatDataVersionTimestamp,
  formatYen,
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

  useEffect(() => {
    redirectUnlessPlaySession(router);
  }, [router, session]);

  const {
    record: playRecord,
    remaining,
    loading: sessionLoading,
    reload: reloadSession,
  } = useV2PlaySession();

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

  const { prevRace, nextRace, buildSiblingHref, isCurrentNextRace } =
    useV2RaceSiblingNav({
      raceId,
      backDate,
      backCourse,
      raceBasePath: "/v2/play/race",
      raceDate: race?.race_date,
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
    const racesHref =
      backDate && backCourse
        ? `/v2/play/races?date=${encodeURIComponent(backDate)}&course=${encodeURIComponent(backCourse)}`
        : "/v2/play/races";

    return (
      <div className="space-y-4 px-4 md:px-0">
        <p className="text-sm font-medium text-amber-700">
          予算を使い切った。レース選択はできない。
        </p>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" asChild>
            <Link href={racesHref}>レース選択へ</Link>
          </Button>
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => returnToProHome(router)}
          >
            本格運用に戻る
          </Button>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="border-destructive/50 bg-destructive/10 text-destructive w-full border-y px-4 py-4 text-sm md:rounded-lg md:border md:px-6">
        {error}
      </div>
    );
  }

  if (!race) return null;

  return (
    <V2RaceDetailLayout
      raceHeader={
        <V2RaceStickyHeader
          race={race}
          vessel="play"
          prevRace={prevRace}
          nextRace={nextRace}
          buildSiblingHref={buildSiblingHref}
          isNextRace={isCurrentNextRace}
          dataDivision={race.data_division}
        />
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

          <Card variant="edge">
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
                variant="play"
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
