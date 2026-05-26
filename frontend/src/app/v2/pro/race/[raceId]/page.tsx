"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { V2PredictionResult } from "@/components/v2/v2-prediction-result";
import { PredictionTimelinePanel } from "@/components/v2/prediction-timeline-panel";
import { ProRaceTacticField } from "@/components/v2/pro-race-tactic-field";
import { RaceNumberBadge } from "@/components/v2/race-number-badge";
import { V2RaceDetailLayout } from "@/components/v2/v2-race-detail-layout";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RaceCardTable } from "@/components/race-card-table";
import {
  normalizeProRaceTacticForUi,
  type ProRaceTacticUiKey,
} from "@/constants/pro-race-tactic";
import { useV2RacePredict } from "@/lib/use-v2-race-predict";
import {
  formatJstTimestamp,
  formatDataVersionTimestamp,
  formatLastUpdatedText,
  gradeColors,
} from "@/lib/format-utils";
import { syncProSessionForRoute } from "@/lib/v2-route-guards";
import { fetchPortfolioBudget, fetchRacesByDate } from "@/lib/api-client";
import type { PortfolioBudgetSnapshot, RaceSummary } from "@/lib/types";
import type { ProRaceTacticBudgetCaps } from "@/components/v2/pro-race-tactic-field";

function V2ProRaceDetailContent() {
  const params = useParams<{ raceId: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const raceId = params.raceId;
  const backDate = searchParams.get("date") ?? "";
  const backCourse = searchParams.get("course") ?? "";
  const predictionVersionFromUrl = searchParams.get("pv");
  const backHref = (() => {
    const p = new URLSearchParams();
    if (backDate) p.set("date", backDate);
    if (backCourse) p.set("course", backCourse);
    const query = p.toString();
    return query ? `/v2/pro/races?${query}` : "/v2/pro/races";
  })();

  const [raceTacticOverride, setRaceTacticOverride] = useState<
    ProRaceTacticUiKey | null | undefined
  >(undefined);
  const [portfolioBudget, setPortfolioBudget] =
    useState<PortfolioBudgetSnapshot | null>(null);
  const [sameDayRaces, setSameDayRaces] = useState<RaceSummary[]>([]);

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

  useEffect(() => {
    if (!backDate) return;
    let cancelled = false;
    void fetchRacesByDate(backDate)
      .then((rows) => {
        if (!cancelled) setSameDayRaces(rows);
      })
      .catch(() => {
        if (!cancelled) setSameDayRaces([]);
      });
    return () => {
      cancelled = true;
    };
  }, [backDate]);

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

  // Stage 3b §5.2: 同日同 course の前後レース raceId を計算 (◀R / R▶ ナビ用)。
  // RaceDetail は course_cd を持たないため sameDayRaces から自レースの course_cd を解決する。
  const currentSummary = sameDayRaces.find((r) => r.race_id === race.race_id);
  const sameCourseRaces = currentSummary
    ? sameDayRaces.filter((r) => r.course_cd === currentSummary.course_cd)
    : [];
  const sortedSameCourse = [...sameCourseRaces].sort(
    (a, b) => a.race_number - b.race_number,
  );
  const currentIdx = sortedSameCourse.findIndex(
    (r) => r.race_id === race.race_id,
  );
  const prevRace = currentIdx > 0 ? sortedSameCourse[currentIdx - 1] : null;
  const nextRace =
    currentIdx >= 0 && currentIdx < sortedSameCourse.length - 1
      ? sortedSameCourse[currentIdx + 1]
      : null;
  const buildSiblingHref = (raceIdToGo: string): string => {
    const p = new URLSearchParams();
    if (backDate) p.set("date", backDate);
    if (backCourse) p.set("course", backCourse);
    const query = p.toString();
    return query
      ? `/v2/pro/race/${raceIdToGo}?${query}`
      : `/v2/pro/race/${raceIdToGo}`;
  };

  return (
    <V2RaceDetailLayout
      toolbar={
        <Link href={backHref} className="inline-block">
          <Button variant="ghost" size="sm">
            <ArrowLeft className="mr-2 h-4 w-4" />
            レース一覧に戻る
          </Button>
        </Link>
      }
      raceHeader={
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <CardTitle className="flex flex-wrap items-center gap-3">
                <RaceNumberBadge
                  vessel="pro"
                  size="lg"
                  label={race.race_number}
                />
                <span className="text-xl font-semibold">{race.race_name}</span>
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
              <div className="flex items-center gap-1.5">
                <Button
                  variant="outline"
                  size="sm"
                  asChild
                  disabled={!prevRace}
                  aria-label="前のレース"
                >
                  {prevRace ? (
                    <Link href={buildSiblingHref(prevRace.race_id)}>
                      <ArrowLeft className="size-4" />
                      <span className="font-mono tabular-nums">
                        {prevRace.race_number}R
                      </span>
                    </Link>
                  ) : (
                    <span aria-disabled="true" className="opacity-40">
                      <ArrowLeft className="size-4" />
                      <span>前</span>
                    </span>
                  )}
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  asChild
                  disabled={!nextRace}
                  aria-label="次のレース"
                >
                  {nextRace ? (
                    <Link href={buildSiblingHref(nextRace.race_id)}>
                      <span className="font-mono tabular-nums">
                        {nextRace.race_number}R
                      </span>
                      <ArrowRight className="size-4" />
                    </Link>
                  ) : (
                    <span aria-disabled="true" className="opacity-40">
                      <span>次</span>
                      <ArrowRight className="size-4" />
                    </span>
                  )}
                </Button>
              </div>
            </div>
          </CardHeader>
          <CardContent className="text-muted-foreground flex flex-wrap gap-x-4 gap-y-1 text-sm">
            <span>{race.course_name}</span>
            <span className="font-mono tabular-nums">
              {race.track_type}
              {race.distance}m
            </span>
            <span>{race.track_condition}</span>
            <span>{race.weather}</span>
            <span className="font-mono tabular-nums">
              {race.starter_count}頭
            </span>
            <span className="font-mono tabular-nums">{race.race_date}</span>
            <span>
              最終更新: {formatLastUpdatedText(race)}
              {race.db_timestamp_source ? ` (${race.db_timestamp_source})` : ""}
            </span>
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
              <V2PredictionResult prediction={prediction} race={race} />
            </div>
          )}

          <Card>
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
