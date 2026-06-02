"use client";

import { useCallback, useEffect, useState } from "react";

import { DevDataQualityPanel } from "@/components/v2/dev-data-quality-panel";
import { DevDryRunPanel } from "@/components/v2/dev-dry-run-panel";
import { DevGateWaterfallPanel } from "@/components/v2/dev-gate-waterfall-panel";
import { DevInferencePathPanel } from "@/components/v2/dev-inference-path-panel";
import {
  DevBetRatingDecompositionPanel,
  DevModelHealthPanel,
  DevSourceDivergencePanel,
} from "@/components/v2/dev-inspection-subpanels";
import { DevDebugReportDownloadButton } from "@/components/v2/dev-debug-report-download";
import { DevSnapshotDiffPanel } from "@/components/v2/dev-snapshot-diff-panel";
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
import type { RaceDevInspectionResponse } from "@/lib/dev-inspection-types";
import type {
  LatestPredictionResponse,
  PredictionSnapshotListItem,
} from "@/lib/types";

interface DevRaceInspectionSectionProps {
  raceId: string;
  prediction: LatestPredictionResponse | null;
  snapshots: PredictionSnapshotListItem[];
  getPredictionByVersion: (
    version: string,
  ) => Promise<LatestPredictionResponse | null>;
  onDryRunResult?: (prediction: LatestPredictionResponse) => void;
}

export function DevRaceInspectionSection({
  raceId,
  prediction,
  snapshots,
  getPredictionByVersion,
  onDryRunResult,
}: DevRaceInspectionSectionProps) {
  const [inspection, setInspection] =
    useState<RaceDevInspectionResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const predictionVersion = prediction?.prediction_version ?? null;

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchRaceDevInspection(raceId, { predictionVersion });
      setInspection(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "監査の取得に失敗した");
      setInspection(null);
    } finally {
      setLoading(false);
    }
  }, [raceId, predictionVersion]);

  useEffect(() => {
    let cancelled = false;
    void fetchRaceDevInspection(raceId, { predictionVersion })
      .then((data) => {
        if (!cancelled) {
          setInspection(data);
          setError(null);
        }
      })
      .catch((e) => {
        if (!cancelled) {
          setError(e instanceof Error ? e.message : "監査の取得に失敗した");
          setInspection(null);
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
  }, [raceId, predictionVersion]);

  const devDebug = prediction?.dev_debug;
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
            disabled={loading}
            onClick={() => void reload()}
          >
            {loading ? "更新中…" : "監査を再取得"}
          </Button>
          <DevDebugReportDownloadButton
            raceId={raceId}
            predictionVersion={predictionVersion}
            inspection={inspection}
            disabled={loading}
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
          onResult={(p) => {
            onDryRunResult?.(p);
            void reload();
          }}
        />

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
