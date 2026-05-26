"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { ArrowLeft, ArrowRight, Wallet } from "lucide-react";
import { PlayRaceStanceField } from "@/components/v2/play-race-stance-field";
import { PredictionTimelinePanel } from "@/components/v2/prediction-timeline-panel";
import { RaceNumberBadge } from "@/components/v2/race-number-badge";
import { V2PredictionResult } from "@/components/v2/v2-prediction-result";
import { V2RaceDetailLayout } from "@/components/v2/v2-race-detail-layout";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RaceCardTable } from "@/components/race-card-table";
import { fetchRacesByDate } from "@/lib/api-client";
import type { RaceSummary } from "@/lib/types";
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
  const [sameDayRaces, setSameDayRaces] = useState<RaceSummary[]>([]);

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

  // Stage 3b §5.3: 同日同 course の前後レース raceId を計算 (◀R / R▶ ナビ用)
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
      ? `/v2/play/race/${raceIdToGo}?${query}`
      : `/v2/play/race/${raceIdToGo}`;
  };

  return (
    <V2RaceDetailLayout
      toolbar={
        <div className="space-y-2">
          {/* Stage 3b §5.3: 残額バナーを上部 sticky で常時表示 (コーラル subtle bg) */}
          {remaining != null && (
            <div className="bg-vg-play-subtle-bg border-vg-play-primary/30 sticky top-16 z-30 -mx-4 flex items-center justify-between gap-3 border-y px-4 py-2 md:mx-0 md:rounded-md md:border">
              <span className="flex items-center gap-2 text-xs font-medium text-neutral-900">
                <Wallet
                  aria-hidden="true"
                  className="text-vg-play-accent size-4"
                />
                残額
              </span>
              <span className="text-vg-play-accent font-mono text-lg font-semibold tabular-nums">
                {remaining.toLocaleString("ja-JP")} 円
              </span>
            </div>
          )}
          <Link href={backHref} className="inline-block">
            <Button variant="ghost" size="sm">
              <ArrowLeft className="mr-2 h-4 w-4" />
              レース一覧に戻る
            </Button>
          </Link>
        </div>
      }
      raceHeader={
        <Card className="border-vg-play-primary/30">
          <CardHeader>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <CardTitle className="flex flex-wrap items-center gap-3">
                <RaceNumberBadge
                  vessel="play"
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
            <span className="font-mono tabular-nums">
              {race.starter_count}頭
            </span>
            <span className="font-mono tabular-nums">{race.race_date}</span>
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
