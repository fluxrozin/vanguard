"use client";

import { useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { V2PredictionResult } from "@/components/v2/v2-prediction-result";
import { PredictionTimelinePanel } from "@/components/v2/prediction-timeline-panel";
import { ProRaceTacticField } from "@/components/v2/pro-race-tactic-field";
import { V2RaceDetailLayout } from "@/components/v2/v2-race-detail-layout";
import { V2RaceStickyHeader } from "@/components/v2/v2-race-sticky-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RaceCardTable } from "@/components/race-card-table";
import {
  normalizeProRaceTacticForUi,
  type ProRaceTacticUiKey,
} from "@/constants/pro-race-tactic";
import { useV2RacePredict } from "@/lib/use-v2-race-predict";
import { useV2RaceSiblingNav } from "@/lib/use-v2-race-sibling-nav";
import {
  formatJstTimestamp,
  formatDataVersionTimestamp,
} from "@/lib/format-utils";
import { syncProSessionForRoute } from "@/lib/v2-route-guards";
import { fetchPortfolioBudget } from "@/lib/api-client";
import type { PortfolioBudgetSnapshot } from "@/lib/types";
import type { ProRaceTacticBudgetCaps } from "@/components/v2/pro-race-tactic-field";

function V2ProRaceDetailContent() {
  const params = useParams<{ raceId: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const raceId = params.raceId;
  const backDate = searchParams.get("date") ?? "";
  const backCourse = searchParams.get("course") ?? "";
  const predictionVersionFromUrl = searchParams.get("pv");

  const [raceTacticOverride, setRaceTacticOverride] = useState<
    ProRaceTacticUiKey | null | undefined
  >(undefined);
  const [portfolioBudget, setPortfolioBudget] =
    useState<PortfolioBudgetSnapshot | null>(null);

  const predictTactic =
    raceTacticOverride !== undefined ? raceTacticOverride : null;

  useEffect(() => {
    syncProSessionForRoute(router);
  }, [router]);

  useEffect(() => {
    let cancelled = false;
    void fetchPortfolioBudget()
      .then((snapshot) => {
        if (!cancelled) {
          setPortfolioBudget(snapshot);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setPortfolioBudget(null);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const tacticBudgetCaps = useMemo((): ProRaceTacticBudgetCaps | null => {
    const caps = portfolioBudget?.pro_race_tactic_budget_caps;
    if (!caps || Object.keys(caps).length === 0) {
      return null;
    }
    return caps as ProRaceTacticBudgetCaps;
  }, [portfolioBudget?.pro_race_tactic_budget_caps]);

  const predictRequest = useMemo(
    () => ({
      session_mode: "pro" as const,
      strategy_mode: "long_horizon" as const,
      pro_race_tactic: predictTactic,
    }),
    [predictTactic],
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
    deleteSelectedSnapshot,
    deleteAllSnapshots,
    snapshotsDeleting,
    snapshotsDeleteError,
    adoptPredictionVersion,
    adoptingPrediction,
    adoptPredictionError,
    defaultSnapshotVersion,
  } = useV2RacePredict({
    raceId,
    vessel: "pro",
    predictRequest,
  });

  const { prevRace, nextRace, buildSiblingHref, isCurrentNextRace } =
    useV2RaceSiblingNav({
      raceId,
      backDate,
      backCourse,
      raceBasePath: "/v2/pro/race",
      raceDate: race?.race_date,
    });

  const displayedRaceTactic = useMemo((): ProRaceTacticUiKey | null => {
    if (raceTacticOverride !== undefined) {
      return raceTacticOverride;
    }
    return normalizeProRaceTacticForUi(prediction?.pro_race_tactic ?? null);
  }, [raceTacticOverride, prediction?.pro_race_tactic]);

  const handleSelectPredictionVersion = useCallback(
    (predictionVersion: string | null) => {
      setRaceTacticOverride(undefined);
      selectPredictionVersion(predictionVersion);
    },
    [selectPredictionVersion, setRaceTacticOverride],
  );

  const handlePredict = useCallback(() => {
    void onPredict();
  }, [onPredict]);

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
          vessel="pro"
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
              onSelect={handleSelectPredictionVersion}
              disabled={predicting}
              deleting={snapshotsDeleting}
              deleteError={snapshotsDeleteError}
              onDeleteSelected={deleteSelectedSnapshot}
              onDeleteAll={deleteAllSnapshots}
              defaultVersion={defaultSnapshotVersion}
              enableAdopt
              onAdopt={adoptPredictionVersion}
              adopting={adoptingPrediction}
              adoptError={adoptPredictionError}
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
              <V2PredictionResult prediction={prediction} />
            </div>
          )}

          <Card variant="edge">
            <CardHeader className="pb-3">
              <CardTitle className="text-base">予測実行</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <ProRaceTacticField
                value={displayedRaceTactic}
                onChange={setRaceTacticOverride}
                disabled={predicting}
                tacticBudgetCaps={tacticBudgetCaps}
              />
              <Button
                type="button"
                variant="pro"
                onClick={handlePredict}
                disabled={predicting}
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

export default function V2ProRaceDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="space-y-4">
          <Skeleton className="h-8 w-48" />
          <Skeleton className="h-32 w-full" />
        </div>
      }
    >
      <V2ProRaceDetailContent />
    </Suspense>
  );
}
