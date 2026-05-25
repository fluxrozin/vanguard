"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { V2PredictionResult } from "@/components/v2/v2-prediction-result";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { RaceCardTable } from "@/components/race-card-table";
import {
  usePlaySessionBalance,
  useV2RacePredict,
} from "@/lib/use-v2-race-predict";
import { useV2Session } from "@/lib/use-v2-session";
import {
  formatJstTimestamp,
  formatDataVersionTimestamp,
  formatLastUpdatedText,
  gradeColors,
} from "@/lib/format-utils";

function V2PlayRaceDetailContent() {
  const params = useParams<{ raceId: string }>();
  const searchParams = useSearchParams();
  const router = useRouter();
  const raceId = params.raceId;
  const backDate = searchParams.get("date") ?? "";
  const backCourse = searchParams.get("course") ?? "";
  const session = useV2Session();
  const playSessionId = session?.playSessionId;

  const backHref = (() => {
    const p = new URLSearchParams();
    if (backDate) p.set("date", backDate);
    if (backCourse) p.set("course", backCourse);
    const query = p.toString();
    return query ? `/v2/play/races?${query}` : "/v2/play/races";
  })();

  useEffect(() => {
    if (!session || session.vessel !== "play" || !session.playSessionId) {
      router.replace("/v2");
    }
  }, [router, session]);

  const {
    remaining,
    loading: balanceLoading,
    reload,
  } = usePlaySessionBalance(playSessionId);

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
    }),
    [playSessionId],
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
    jobNotice,
    pendingJobId,
    onPredict,
  } = useV2RacePredict({
    raceId,
    predictRequest,
    onPredictSuccess: reload,
  });

  const handlePredict = useCallback(() => {
    void onPredict();
  }, [onPredict]);

  if (loading || balanceLoading) {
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
          残額 0 — セッション終了。モード選択へ戻る。
        </p>
        <Button variant="outline" size="sm" asChild>
          <Link href="/v2/play">PLAY セッションへ</Link>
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
    <div className="space-y-6">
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
          <span>{race.starter_count}頭</span>
          <span>{race.race_date}</span>
          <span>最終更新: {formatLastUpdatedText(race)}</span>
        </CardContent>
      </Card>

      <div>
        <h3 className="mb-3 text-lg font-semibold">出馬表</h3>
        <RaceCardTable entries={race.entries} />
      </div>

      {prediction && !predictionQueryLoading && (
        <V2PredictionResult prediction={prediction} />
      )}

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">予測実行（PLAY）</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-muted-foreground text-xs">
            内部 1 レース予算は非表示。残額のみ表示する。
          </p>
          <Button
            type="button"
            onClick={handlePredict}
            disabled={predicting || (remaining != null && remaining <= 0)}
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
                <p className="mt-1 text-xs break-all">job_id: {pendingJobId}</p>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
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
