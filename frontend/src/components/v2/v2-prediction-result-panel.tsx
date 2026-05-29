"use client";

import type { ComponentProps } from "react";
import { PredictionEvaluationPanel } from "@/components/prediction-evaluation-panel";
import { PredictionSourceAudit } from "@/components/v2/prediction-source-audit";
import { PredictionTimelinePanel } from "@/components/v2/prediction-timeline-panel";
import { V2PredictionResult } from "@/components/v2/v2-prediction-result";
import { V2PredictionUpdateMetadata } from "@/components/v2/v2-prediction-update-metadata";
import type {
  LatestPredictionResponse,
  PredictionEvaluationResponse,
  RaceDetail,
} from "@/lib/types";
import { cn } from "@/lib/utils";

type PredictionTimelinePanelProps = ComponentProps<
  typeof PredictionTimelinePanel
>;

interface V2PredictionResultPanelProps {
  snapshotsLoading: boolean;
  timeline: PredictionTimelinePanelProps;
  prediction: LatestPredictionResponse | null;
  race?: RaceDetail | null;
  vessel?: "pro" | "play";
  /** Dev `/dev/pro` のみ: 券種別見送り理由等の診断表示 */
  showDevDiagnostics?: boolean;
  predictionQueryLoading?: boolean;
  playPurchase?: ComponentProps<typeof V2PredictionResult>["playPurchase"];
  predictionEvaluation?: PredictionEvaluationResponse | null;
  predictionEvaluationLoading?: boolean;
  predictionEvaluationError?: string | null;
}

/** 予測結果見出し・履歴・詳細を一括表示する。 */
export function V2PredictionResultPanel({
  snapshotsLoading,
  timeline,
  prediction,
  race = null,
  vessel = "pro",
  showDevDiagnostics = false,
  predictionQueryLoading = false,
  playPurchase,
  predictionEvaluation = null,
  predictionEvaluationLoading = false,
  predictionEvaluationError = null,
}: V2PredictionResultPanelProps) {
  const hasSnapshots = timeline.items.length > 0;
  const shouldShow =
    snapshotsLoading ||
    hasSnapshots ||
    prediction != null ||
    predictionQueryLoading;

  if (!shouldShow) {
    return null;
  }

  return (
    <section aria-label="予測結果" className="space-y-4 text-sm">
      <h3 className="px-4 text-base font-semibold md:px-0">予測結果</h3>

      {prediction && (
        <div
          className={cn(
            "px-4 md:px-0",
            predictionQueryLoading &&
              "pointer-events-none opacity-60 transition-opacity",
          )}
          aria-busy={predictionQueryLoading}
        >
          <PredictionSourceAudit prediction={prediction} vessel={vessel} />
        </div>
      )}

      {showDevDiagnostics && prediction && (
        <div className="bg-muted/40 rounded-md border px-4 py-3 text-sm md:mx-0">
          <p className="text-muted-foreground mb-1 text-xs font-medium">
            表示中の予測の更新情報
          </p>
          <V2PredictionUpdateMetadata
            snapshotAt={prediction.snapshot_at}
            dataVersion={prediction.data_version}
          />
        </div>
      )}

      {!snapshotsLoading && hasSnapshots && (
        <PredictionTimelinePanel
          {...timeline}
          showDevDiagnostics={showDevDiagnostics}
        />
      )}

      {prediction && (
        <div
          className={cn(
            "px-4 md:px-0",
            predictionQueryLoading &&
              "pointer-events-none opacity-60 transition-opacity",
          )}
          aria-busy={predictionQueryLoading}
        >
          <V2PredictionResult
            prediction={prediction}
            race={race}
            showDevDiagnostics={showDevDiagnostics}
            playPurchase={playPurchase}
          />
          <PredictionEvaluationPanel
            prediction={prediction}
            evaluation={predictionEvaluation}
            evaluating={predictionEvaluationLoading}
            evaluationError={predictionEvaluationError}
            race={race}
          />
        </div>
      )}
    </section>
  );
}
