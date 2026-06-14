"use client";

import type { ComponentProps } from "react";
import { PredictionSourceAudit } from "@/components/v2/prediction-source-audit";
import { PredictionConfidenceStars } from "@/components/v2/prediction-confidence-stars";
import { PredictionTimelinePanel } from "@/components/v2/prediction-timeline-panel";
import { V2PredictionResult } from "@/components/v2/v2-prediction-result";
import type {
  LatestPredictionResponse,
  PortfolioBudgetSnapshot,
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
  /** portfolio/budget。見送り理由・ML 警告の読み替えに使う */
  portfolioBudget?: PortfolioBudgetSnapshot | null;
  /** Dev UI のみ: 券種別見送り理由等の診断表示 */
  showDevDiagnostics?: boolean;
  /** Dev: 水平 padding を省略 */
  compactPadding?: boolean;
  predictionQueryLoading?: boolean;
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
  portfolioBudget = null,
  showDevDiagnostics = false,
  compactPadding = false,
  predictionQueryLoading = false,
  predictionEvaluation = null,
  predictionEvaluationLoading = false,
  predictionEvaluationError = null,
}: V2PredictionResultPanelProps) {
  const hasSnapshots = timeline.items.length > 0;
  const showBlankTimeline = timeline.showBlankOption === true;
  const shouldShow =
    snapshotsLoading ||
    hasSnapshots ||
    showBlankTimeline ||
    prediction != null ||
    predictionQueryLoading;

  if (!shouldShow) {
    return null;
  }

  const horizontalPad = compactPadding ? "px-0" : "px-4 md:px-0";

  return (
    <section aria-label="予測結果" className="space-y-4 text-sm">
      <div
        className={cn(
          "flex flex-wrap items-center justify-between gap-x-3 gap-y-2",
          horizontalPad,
        )}
      >
        <h3 className="text-base font-semibold">予測結果</h3>
        {prediction && (
          <PredictionConfidenceStars
            score={prediction.prediction_confidence_score}
            stars={prediction.prediction_confidence_stars}
            compact
          />
        )}
      </div>

      {prediction && (
        <div
          className={cn(
            horizontalPad,
            predictionQueryLoading &&
              "pointer-events-none opacity-60 transition-opacity",
          )}
          aria-busy={predictionQueryLoading}
        >
          <PredictionSourceAudit
            prediction={prediction}
            race={race}
            portfolioBudget={portfolioBudget}
          />
        </div>
      )}

      {!snapshotsLoading && (hasSnapshots || showBlankTimeline) && (
        <PredictionTimelinePanel
          {...timeline}
          showDevDiagnostics={showDevDiagnostics}
          compactPadding={compactPadding}
        />
      )}

      {prediction && (
        <div
          className={cn(
            horizontalPad,
            predictionQueryLoading &&
              "pointer-events-none opacity-60 transition-opacity",
          )}
          aria-busy={predictionQueryLoading}
        >
          <V2PredictionResult
            prediction={prediction}
            race={race}
            portfolioBudget={portfolioBudget}
            showDevDiagnostics={showDevDiagnostics}
            predictionEvaluation={predictionEvaluation}
            predictionEvaluationLoading={predictionEvaluationLoading}
            predictionEvaluationError={predictionEvaluationError}
          />
        </div>
      )}
    </section>
  );
}
