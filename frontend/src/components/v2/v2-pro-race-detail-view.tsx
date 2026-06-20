"use client";

import { useParams, useSearchParams } from "next/navigation";
import {
  Suspense,
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from "react";

import { DevDebugReportDownloadButton } from "@/components/v2/dev-debug-report-download";
import { DevInternalMetricsPanel } from "@/components/v2/dev-internal-metrics-panel";
import { DevRaceInspectionSection } from "@/components/v2/dev-race-inspection-section";
import {
  DevPredictionPreviewToggle,
  type DevPredictionPreviewSource,
} from "@/components/v2/dev-prediction-preview-toggle";
import type {
  DevPredictDryRunResponse,
  RaceDevInspectionResponse,
} from "@/lib/dev-inspection-types";
import { ProRaceTacticField } from "@/components/v2/pro-race-tactic-field";
import type { ProRaceTacticFieldValue } from "@/components/v2/pro-race-tactic-field";
import { V2PredictionResultPanel } from "@/components/v2/v2-prediction-result-panel";
import { V2PredictionUpdateMetadata } from "@/components/v2/v2-prediction-update-metadata";
import { V2RaceDetailLayout } from "@/components/v2/v2-race-detail-layout";
import { V2RaceStickyHeader } from "@/components/v2/v2-race-sticky-header";
import { RaceCardTable } from "@/components/race-card-table";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  normalizeProRaceTacticForUi,
  type ProRaceTacticKey,
} from "@/constants/pro-race-tactic";
import {
  isTrialPresetSegmentKey,
  toProRaceTacticApiValue,
  type TrialPresetSegmentKey,
} from "@/constants/preset-trial-ui";
import {
  fetchPortfolioBudget,
  fetchPredictionByVersion,
} from "@/lib/api-client";
import type {
  LatestPredictionResponse,
  PortfolioBudgetSnapshot,
} from "@/lib/types";
import { syncProSessionForRoute } from "@/lib/v2-route-guards";
import { useRaceEntryDisplay } from "@/lib/use-race-entry-display";
import { useV2RacePredict } from "@/lib/use-v2-race-predict";
import { useV2RaceSiblingNav } from "@/lib/use-v2-race-sibling-nav";
import type { ProRaceTacticBudgetCaps } from "@/components/v2/pro-race-tactic-field";
import { parseProRaceTacticStreakReference } from "@/constants/pro-race-tactic-streak";

export interface V2ProRaceDetailViewProps {
  /** Operator または Dev のレース詳細ベースパス */
  raceBasePath: string;
  readOnly?: boolean;
  showInternalMetrics?: boolean;
}

function V2ProRaceDetailViewContent({
  raceBasePath,
  readOnly = false,
  showInternalMetrics = false,
}: V2ProRaceDetailViewProps) {
  const params = useParams<{ raceId: string }>();
  const searchParams = useSearchParams();
  const raceId = params.raceId;
  const backDate = searchParams.get("date") ?? "";
  const backCourse = searchParams.get("course") ?? "";
  const predictionVersionFromUrl = searchParams.get("pv");

  const [raceTacticOverride, setRaceTacticOverride] = useState<
    ProRaceTacticFieldValue | undefined
  >(undefined);
  const [raceCardOnlyRaceId, setRaceCardOnlyRaceId] = useState<string | null>(
    null,
  );
  const preferRaceCardOnly =
    raceCardOnlyRaceId === raceId && predictionVersionFromUrl == null;
  const [portfolioBudget, setPortfolioBudget] =
    useState<PortfolioBudgetSnapshot | null>(null);
  const [dryRunPreview, setDryRunPreview] =
    useState<LatestPredictionResponse | null>(null);
  const [dryRunInspection, setDryRunInspection] =
    useState<RaceDevInspectionResponse | null>(null);
  const [devPreviewSource, setDevPreviewSource] =
    useState<DevPredictionPreviewSource>("production");

  useEffect(() => {
    if (!readOnly) {
      syncProSessionForRoute();
    }
  }, [readOnly]);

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

  const tacticStreakReference = useMemo(
    () =>
      parseProRaceTacticStreakReference(
        portfolioBudget?.pro_race_tactic_streak_reference,
      ),
    [portfolioBudget?.pro_race_tactic_streak_reference],
  );

  const predictRequest = useMemo(
    () => ({
      session_mode: "pro" as const,
      strategy_mode: "long_horizon" as const,
    }),
    [],
  );

  const resolveProRaceTacticLiveRef = useRef<
    () => ProRaceTacticKey | TrialPresetSegmentKey | null
  >(() => null);

  const resolveProRaceTacticForPredict = useCallback(
    (): ProRaceTacticKey | TrialPresetSegmentKey | null =>
      resolveProRaceTacticLiveRef.current(),
    [],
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
    clearAdoptedPrediction,
    adoptingPrediction,
    adoptPredictionError,
    defaultSnapshotVersion,
    predictionEvaluation,
    predictionEvaluationLoading,
    predictionEvaluationError,
  } = useV2RacePredict({
    raceId,
    predictRequest,
    resolveProRaceTactic: resolveProRaceTacticForPredict,
    preferRaceCardOnly,
  });

  const effectiveDryRunPreview =
    dryRunPreview?.race_id === raceId ? dryRunPreview : null;
  const effectiveDryRunInspection =
    effectiveDryRunPreview != null ? dryRunInspection : null;

  const resolvedPreviewSource: DevPredictionPreviewSource =
    devPreviewSource === "dry_run" && effectiveDryRunPreview != null
      ? "dry_run"
      : "production";

  const activeDevPrediction =
    resolvedPreviewSource === "dry_run" && effectiveDryRunPreview != null
      ? effectiveDryRunPreview
      : prediction;

  const entryDisplay = useRaceEntryDisplay(race, activeDevPrediction);

  useLayoutEffect(() => {
    resolveProRaceTacticLiveRef.current = ():
      | ProRaceTacticKey
      | TrialPresetSegmentKey
      | null => {
      if (raceTacticOverride !== undefined) {
        return toProRaceTacticApiValue(raceTacticOverride) ?? null;
      }
      const raw = prediction?.pro_race_tactic ?? null;
      if (isTrialPresetSegmentKey(raw)) {
        return raw;
      }
      return normalizeProRaceTacticForUi(raw, {
        tacticProfileVersion: prediction?.tactic_profile_version ?? null,
      });
    };
  }, [
    raceTacticOverride,
    prediction?.pro_race_tactic,
    prediction?.tactic_profile_version,
  ]);

  const {
    prevRace,
    nextRace,
    prevCourse,
    nextCourse,
    buildSiblingHref,
    buildCourseHref,
    isCurrentNextRace,
  } = useV2RaceSiblingNav({
    raceId,
    backDate,
    backCourse,
    raceBasePath,
    raceDate: race?.race_date,
  });

  const displayedRaceTactic = useMemo((): ProRaceTacticFieldValue => {
    if (raceTacticOverride !== undefined) {
      return raceTacticOverride;
    }
    const raw = prediction?.pro_race_tactic ?? null;
    if (isTrialPresetSegmentKey(raw)) {
      return raw;
    }
    return normalizeProRaceTacticForUi(raw, {
      tacticProfileVersion: prediction?.tactic_profile_version ?? null,
    });
  }, [
    raceTacticOverride,
    prediction?.pro_race_tactic,
    prediction?.tactic_profile_version,
  ]);

  const handleSelectPredictionVersion = useCallback(
    (predictionVersion: string | null) => {
      setRaceTacticOverride(undefined);
      setRaceCardOnlyRaceId(predictionVersion === null ? raceId : null);
      setDryRunPreview(null);
      setDryRunInspection(null);
      setDevPreviewSource("production");
      selectPredictionVersion(predictionVersion);
    },
    [raceId, selectPredictionVersion],
  );

  const handleDryRunResult = useCallback((result: DevPredictDryRunResponse) => {
    setDryRunPreview(result.prediction);
    setDryRunInspection(result.inspection);
    setDevPreviewSource("dry_run");
  }, []);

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
      entryTableHeadingParenthetical={entryDisplay.headingParenthetical}
      entryTableFallbackNotice={entryDisplay.fallbackNotice}
      singleColumn={false}
      denseTwoColumn={showInternalMetrics}
      topToolbar={
        showInternalMetrics && effectiveDryRunPreview ? (
          <DevPredictionPreviewToggle
            source={resolvedPreviewSource}
            onSourceChange={setDevPreviewSource}
            savedVersion={prediction?.prediction_version}
            dryRunVersion={effectiveDryRunPreview.prediction_version}
          />
        ) : undefined
      }
      raceHeader={
        <V2RaceStickyHeader
          race={race}
          prevRace={prevRace}
          nextRace={nextRace}
          prevCourse={prevCourse}
          nextCourse={nextCourse}
          buildSiblingHref={buildSiblingHref}
          buildCourseHref={buildCourseHref}
          isNextRace={isCurrentNextRace}
          compactMargins={showInternalMetrics}
        />
      }
      entryTable={
        <RaceCardTable
          entries={entryDisplay.entries}
          prediction={activeDevPrediction ?? null}
          showDevColumns={showInternalMetrics}
          resultConfirmed={race.result_confirmed}
        />
      }
      predictionPanel={
        <>
          <V2PredictionResultPanel
            snapshotsLoading={snapshotsLoading}
            timeline={{
              items: predictionSnapshots,
              selectedVersion: predictionVersionFromUrl,
              onSelect: handleSelectPredictionVersion,
              disabled: predicting,
              deleting: readOnly ? false : snapshotsDeleting,
              deleteError: readOnly ? null : snapshotsDeleteError,
              onDeleteSelected: readOnly ? undefined : deleteSelectedSnapshot,
              onDeleteAll: readOnly ? undefined : deleteAllSnapshots,
              defaultVersion: defaultSnapshotVersion,
              showBlankOption: true,
              preferRaceCardOnly,
              enableAdopt: !readOnly,
              onAdopt: readOnly ? undefined : adoptPredictionVersion,
              onClearAdoption: readOnly ? undefined : clearAdoptedPrediction,
              adopting: readOnly ? false : adoptingPrediction,
              adoptError: readOnly ? null : adoptPredictionError,
            }}
            prediction={prediction}
            race={race}
            portfolioBudget={portfolioBudget}
            showDevDiagnostics={showInternalMetrics}
            compactPadding={showInternalMetrics}
            predictionQueryLoading={predictionQueryLoading}
            predictionEvaluation={predictionEvaluation}
            predictionEvaluationLoading={predictionEvaluationLoading}
            predictionEvaluationError={predictionEvaluationError}
          />

          {showInternalMetrics ? (
            <div className="space-y-4">
              <div className="bg-muted/30 flex flex-wrap items-center justify-between gap-3 rounded-md border px-3 py-2">
                <p className="text-muted-foreground text-xs">
                  予測結果と Dev 監査を1つの Markdown
                  に集約してダウンロードする（Cursor 原因究明用）
                </p>
                <DevDebugReportDownloadButton
                  raceId={raceId}
                  predictionVersion={activeDevPrediction?.prediction_version}
                  inspection={
                    resolvedPreviewSource === "dry_run"
                      ? effectiveDryRunInspection
                      : null
                  }
                />
              </div>
              <DevRaceInspectionSection
                raceId={raceId}
                race={race}
                savedPrediction={prediction}
                dryRunPreview={effectiveDryRunPreview}
                previewSource={resolvedPreviewSource}
                snapshots={predictionSnapshots}
                getPredictionByVersion={(version) =>
                  fetchPredictionByVersion(raceId, version)
                }
                dryRunInspection={effectiveDryRunInspection}
                onDryRunResult={handleDryRunResult}
                portfolioBudget={portfolioBudget}
              />
              <DevInternalMetricsPanel
                prediction={activeDevPrediction}
                portfolioBudget={portfolioBudget}
              />
            </div>
          ) : null}

          {!readOnly ? (
            <section
              aria-label="予測実行"
              className="space-y-3 px-4 text-sm md:px-0"
            >
              <h3 className="text-base font-semibold">予測実行</h3>
              <ProRaceTacticField
                value={displayedRaceTactic}
                onChange={setRaceTacticOverride}
                disabled={predicting}
                tacticBudgetCaps={tacticBudgetCaps}
                tacticStreakReference={tacticStreakReference}
                rawProRaceTactic={prediction?.pro_race_tactic ?? null}
                tacticProfileVersion={
                  prediction?.tactic_profile_version ?? null
                }
                sealedTactics={
                  portfolioBudget?.q4_sealed_pro_race_tactics ?? null
                }
              />
              <Button
                type="button"
                variant="pro"
                className="w-full"
                onClick={handlePredict}
                disabled={predicting}
              >
                {predicting ? "データ更新・予測中..." : "予測実行"}
              </Button>

              {showInternalMetrics && refreshInfo && (
                <div className="bg-muted/40 rounded-md border p-3 text-sm">
                  <p className="text-muted-foreground mb-1 text-xs font-medium">
                    直近の予測実行の更新情報
                  </p>
                  <V2PredictionUpdateMetadata
                    snapshotAt={refreshInfo.snapshot_at}
                    dataVersion={refreshInfo.data_version}
                  />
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
            </section>
          ) : null}
        </>
      }
    />
  );
}

export function V2ProRaceDetailView(props: V2ProRaceDetailViewProps) {
  return (
    <Suspense
      fallback={
        <div className="space-y-4">
          <Skeleton className="h-8 w-48" />
          <Skeleton className="h-32 w-full" />
        </div>
      }
    >
      <V2ProRaceDetailViewContent {...props} />
    </Suspense>
  );
}
