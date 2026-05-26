"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { V2PredictionResult } from "@/components/v2/v2-prediction-result";
import { PredictionTimelinePanel } from "@/components/v2/prediction-timeline-panel";
import { V2RaceDetailLayout } from "@/components/v2/v2-race-detail-layout";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RaceCardTable } from "@/components/race-card-table";
import {
  PRO_RACE_TACTIC_KEYS,
  PRO_RACE_TACTIC_LABELS,
  type ProRaceTacticKey,
} from "@/constants/pro-race-tactic";
import { useV2RacePredict } from "@/lib/use-v2-race-predict";
import {
  formatJstTimestamp,
  formatDataVersionTimestamp,
  formatLastUpdatedText,
  gradeColors,
} from "@/lib/format-utils";
import { readV2Session } from "@/lib/v2-session";

type ProStrategyChoice = "long_horizon" | ProRaceTacticKey;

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

  const [strategyChoice, setStrategyChoice] =
    useState<ProStrategyChoice>("long_horizon");

  useEffect(() => {
    const session = readV2Session();
    if (!session || session.vessel !== "pro") {
      router.replace("/v2");
    }
  }, [router]);

  const predictRequest = useMemo(
    () =>
      strategyChoice === "long_horizon"
        ? {
            session_mode: "pro" as const,
            strategy_mode: "long_horizon" as const,
            pro_race_tactic: null,
          }
        : {
            session_mode: "pro" as const,
            strategy_mode: "long_horizon" as const,
            pro_race_tactic: strategyChoice,
          },
    [strategyChoice],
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
  } = useV2RacePredict({
    raceId,
    vessel: "pro",
    predictRequest,
  });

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
      }
      entryTable={<RaceCardTable entries={race.entries} />}
      predictionPanel={
        <>
          {(predictionSnapshots.length > 0 || predictionVersionFromUrl) &&
            !snapshotsLoading && (
              <PredictionTimelinePanel
                items={predictionSnapshots}
                selectedVersion={predictionVersionFromUrl}
                onSelect={selectPredictionVersion}
                disabled={predicting}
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
              <CardTitle className="text-base">予測実行（PRO）</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="space-y-1">
                <p className="text-muted-foreground text-xs font-medium">
                  運用方針
                </p>
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    variant={
                      strategyChoice === "long_horizon" ? "default" : "outline"
                    }
                    size="sm"
                    onClick={() => setStrategyChoice("long_horizon")}
                    disabled={predicting}
                  >
                    長期運用
                  </Button>
                  {PRO_RACE_TACTIC_KEYS.map((key) => (
                    <Button
                      key={key}
                      type="button"
                      variant={strategyChoice === key ? "default" : "outline"}
                      size="sm"
                      onClick={() => setStrategyChoice(key)}
                      disabled={predicting}
                    >
                      {PRO_RACE_TACTIC_LABELS[key]}
                    </Button>
                  ))}
                </div>
                <p className="text-muted-foreground text-xs">
                  内部数値（EV・Kelly・MILP）は非表示。理由ラベルのみ表示する。
                </p>
              </div>
              <Button
                type="button"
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
