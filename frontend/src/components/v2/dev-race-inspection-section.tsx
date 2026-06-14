"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import { DevDataQualityPanel } from "@/components/v2/dev-data-quality-panel";
import { DevDryRunPanel } from "@/components/v2/dev-dry-run-panel";
import { DevGateWaterfallPanel } from "@/components/v2/dev-gate-waterfall-panel";
import { DevInferencePathPanel } from "@/components/v2/dev-inference-path-panel";
import {
  DevBetRatingDecompositionPanel,
  DevModelHealthPanel,
  DevSourceDivergencePanel,
} from "@/components/v2/dev-inspection-subpanels";
import type { DevPredictionPreviewSource } from "@/components/v2/dev-prediction-preview-toggle";
import { DevDebugReportDownloadButton } from "@/components/v2/dev-debug-report-download";
import { DevSnapshotDiffPanel } from "@/components/v2/dev-snapshot-diff-panel";
import { V2PredictionResult } from "@/components/v2/v2-prediction-result";
import { getProRaceTacticHeadingSegment } from "@/constants/pro-race-tactic";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  copyInvestigationBundle,
  fetchRaceDevInspection,
} from "@/lib/dev-api-client";
import type {
  DevPredictDryRunResponse,
  RaceDevInspectionResponse,
} from "@/lib/dev-inspection-types";
import type {
  LatestPredictionResponse,
  PortfolioBudgetSnapshot,
  PredictionSnapshotListItem,
  RaceDetail,
} from "@/lib/types";

interface DevRaceInspectionSectionProps {
  raceId: string;
  race: RaceDetail;
  savedPrediction: LatestPredictionResponse | null;
  dryRunPreview: LatestPredictionResponse | null;
  previewSource: DevPredictionPreviewSource;
  snapshots: PredictionSnapshotListItem[];
  getPredictionByVersion: (
    version: string,
  ) => Promise<LatestPredictionResponse | null>;
  dryRunInspection?: RaceDevInspectionResponse | null;
  onDryRunResult?: (result: DevPredictDryRunResponse) => void;
  /** portfolio/budget。見送り理由・ML 警告の読み替えに使う */
  portfolioBudget?: PortfolioBudgetSnapshot | null;
}

export function DevRaceInspectionSection({
  raceId,
  race,
  savedPrediction,
  dryRunPreview,
  previewSource,
  snapshots,
  getPredictionByVersion,
  dryRunInspection = null,
  onDryRunResult,
  portfolioBudget = null,
}: DevRaceInspectionSectionProps) {
  const [fetchedInspection, setFetchedInspection] =
    useState<RaceDevInspectionResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const activePrediction = useMemo((): LatestPredictionResponse | null => {
    if (previewSource === "dry_run" && dryRunPreview != null) {
      return dryRunPreview;
    }
    return savedPrediction;
  }, [dryRunPreview, previewSource, savedPrediction]);

  const useDryRunInspection =
    previewSource === "dry_run" &&
    dryRunPreview != null &&
    dryRunInspection != null;
  const inspection = useDryRunInspection ? dryRunInspection : fetchedInspection;
  const effectiveLoading = useDryRunInspection ? false : loading;

  const savedPredictionVersion = savedPrediction?.prediction_version ?? null;

  const reload = useCallback(async () => {
    if (useDryRunInspection) {
      setError(null);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await fetchRaceDevInspection(raceId, {
        predictionVersion: savedPredictionVersion,
      });
      setFetchedInspection(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "監査の取得に失敗した");
      setFetchedInspection(null);
    } finally {
      setLoading(false);
    }
  }, [raceId, savedPredictionVersion, useDryRunInspection]);

  useEffect(() => {
    if (useDryRunInspection) {
      return;
    }

    let cancelled = false;
    void fetchRaceDevInspection(raceId, {
      predictionVersion: savedPredictionVersion,
    })
      .then((data) => {
        if (!cancelled) {
          setFetchedInspection(data);
          setError(null);
        }
      })
      .catch((e) => {
        if (!cancelled) {
          setError(e instanceof Error ? e.message : "監査の取得に失敗した");
          setFetchedInspection(null);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [raceId, savedPredictionVersion, useDryRunInspection]);

  const devDebug = activePrediction?.dev_debug;
  const dataQuality = inspection?.data_quality ?? devDebug?.data_quality;
  const modelHealth = inspection?.model_health ?? devDebug?.model_health;
  const gateWaterfall =
    inspection?.gate_waterfall ?? devDebug?.gate_waterfall ?? [];
  const batchGates =
    inspection?.batch_sim_gates ?? devDebug?.batch_sim_gates ?? [];
  const inferencePath =
    inspection?.inference_path ?? devDebug?.inference_path ?? [];
  const betDecomp =
    inspection?.bet_rating_decomposition ?? devDebug?.bet_rating_decomposition;

  const previewSourceLabel =
    previewSource === "dry_run" ? "dry-run（未保存）" : "本番（保存済み）";

  const predictionResultHeading = activePrediction
    ? `${getProRaceTacticHeadingSegment(
        activePrediction.pro_race_tactic,
        activePrediction.tactic_profile_version,
      )}・予測結果・推奨馬券`
    : "予測結果・推奨馬券";

  return (
    <Card variant="edge" className="border-neutral-300">
      <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-2">
        <div>
          <CardTitle className="text-base">Dev 監査パネル</CardTitle>
          <CardDescription>
            データ品質・ゲート・推論経路・ソース乖離 (read-only / dry-run)
          </CardDescription>
        </div>
        <div className="flex flex-wrap items-start gap-2">
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={effectiveLoading}
            onClick={() => void reload()}
          >
            {effectiveLoading ? "更新中…" : "監査を再取得"}
          </Button>
          <DevDebugReportDownloadButton
            raceId={raceId}
            predictionVersion={activePrediction?.prediction_version}
            inspection={inspection}
            disabled={effectiveLoading}
          />
          {inspection?.investigation_bundle ? (
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() =>
                void copyInvestigationBundle(
                  inspection.investigation_bundle as Record<string, unknown>,
                )
              }
            >
              調査 JSON をコピー
            </Button>
          ) : null}
        </div>
      </CardHeader>
      <CardContent className="space-y-6">
        {error ? <p className="text-destructive text-sm">{error}</p> : null}

        <DevDryRunPanel
          raceId={raceId}
          onResult={(result) => {
            onDryRunResult?.(result);
          }}
        />

        {activePrediction ? (
          <section
            aria-label="予測結果プレビュー"
            className="space-y-3 rounded-md border border-dashed border-neutral-400 p-3"
          >
            <div className="flex flex-wrap items-center gap-2">
              <h4 className="text-sm font-semibold">
                {predictionResultHeading}
              </h4>
              <Badge variant="secondary">{previewSourceLabel}</Badge>
            </div>
            <V2PredictionResult
              prediction={activePrediction}
              race={race}
              portfolioBudget={portfolioBudget}
              showDevDiagnostics
            />
          </section>
        ) : null}

        {dataQuality ? <DevDataQualityPanel data={dataQuality} /> : null}
        {modelHealth ? <DevModelHealthPanel data={modelHealth} /> : null}

        <DevGateWaterfallPanel title="ライブゲート" items={gateWaterfall} />
        <DevGateWaterfallPanel
          title="バッチ sim プレビュー"
          items={batchGates}
        />
        <DevInferencePathPanel steps={inferencePath} />
        <DevBetRatingDecompositionPanel data={betDecomp} />
        <DevSourceDivergencePanel data={inspection?.source_divergence} />

        <DevSnapshotDiffPanel
          snapshots={snapshots}
          getPredictionByVersion={getPredictionByVersion}
        />
      </CardContent>
    </Card>
  );
}
