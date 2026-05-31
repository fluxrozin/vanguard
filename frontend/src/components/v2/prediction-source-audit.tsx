"use client";

import { Badge } from "@/components/ui/badge";
import { BetStrengthStars } from "@/components/v2/bet-strength-stars";
import { PredictionConfidenceStars } from "@/components/v2/prediction-confidence-stars";
import {
  getStrategyNameLabel,
  isCanonicalRealtimeStrategy,
} from "@/constants/prediction-source-labels";
import { getPredictionDecisionLabel } from "@/constants/prediction-decision-labels";
import { getAppliedOddsReferenceParts, formatYen } from "@/lib/format-utils";
import type { LatestPredictionResponse, RaceDetail } from "@/lib/types";
import { VG_STATE_BADGE } from "@/lib/vg-state-badge";
import { cn } from "@/lib/utils";

interface PredictionSourceAuditProps {
  prediction: LatestPredictionResponse;
  /** 参照オッズの JST 実日時併記に使用 */
  race?: RaceDetail | null;
  /** Stage 3b §5.1: vessel ごとに strategy badge のアクセント色を切替 */
  vessel?: "pro" | "play";
}

function formatMinutesOffset(value: number | null | undefined): string {
  if (value == null) {
    return "—";
  }
  return `${value} 分`;
}

function isPastRacePostTime(
  computedMinutesBefore: number | null | undefined,
): boolean {
  return computedMinutesBefore != null && computedMinutesBefore <= 0;
}

const VESSEL_ACCENT_BADGE: Record<"pro" | "play", string> = {
  pro: "border-vg-pro-accent/40 text-vg-pro-primary",
  play: "border-vg-play-accent/40 text-vg-play-accent",
};

function AppliedOddsReferenceLabel({
  race,
  appliedMinutesBefore,
}: {
  race: RaceDetail | null | undefined;
  appliedMinutesBefore: number | null | undefined;
}) {
  const parts = getAppliedOddsReferenceParts(
    race ?? undefined,
    appliedMinutesBefore,
  );
  if (!parts) return "—";
  return (
    <>
      {parts.relative}
      {parts.jst ? (
        <span className="hidden md:inline">（{parts.jst}）</span>
      ) : null}
    </>
  );
}

export function PredictionSourceAudit({
  prediction,
  race = null,
  vessel = "pro",
}: PredictionSourceAuditProps) {
  const strategyName = prediction.strategy_summary.strategy_name;
  const isDegraded =
    prediction.fallback_used || !isCanonicalRealtimeStrategy(strategyName);
  const isPastPostTime = isPastRacePostTime(prediction.computed_minutes_before);

  return (
    <div
      className="space-y-2 rounded-md border px-3 py-2 text-xs"
      data-testid="prediction-source-audit"
      data-vessel={vessel}
    >
      <div className="flex flex-wrap items-center gap-2">
        <Badge
          variant={prediction.decision === "BET" ? "default" : "secondary"}
        >
          {getPredictionDecisionLabel(prediction.decision)}
        </Badge>
        <Badge
          variant="outline"
          className={cn("font-medium", VESSEL_ACCENT_BADGE[vessel])}
        >
          {getStrategyNameLabel(strategyName)}
        </Badge>
        {prediction.fallback_used && (
          <Badge variant="outline" className={VG_STATE_BADGE.warning}>
            フォールバック
          </Badge>
        )}
        {isDegraded && !prediction.fallback_used && (
          <Badge variant="outline" className={VG_STATE_BADGE.warning}>
            通常と異なる経路
          </Badge>
        )}
        {isPastPostTime && <Badge variant="destructive">発走時刻超過</Badge>}
        <PredictionConfidenceStars
          score={prediction.prediction_confidence_score}
          stars={prediction.prediction_confidence_stars}
          compact
        />
        <BetStrengthStars
          score={prediction.bet_recommendation_score}
          stars={prediction.bet_recommendation_stars}
          decision={prediction.decision}
          compact
        />
      </div>
      <p className="text-muted-foreground">
        {isPastPostTime ? (
          <>
            参照オッズ:{" "}
            <AppliedOddsReferenceLabel
              race={race}
              appliedMinutesBefore={prediction.applied_minutes_before}
            />
          </>
        ) : (
          <>
            発走まで: {formatMinutesOffset(prediction.computed_minutes_before)}{" "}
            / 参照オッズ:{" "}
            <AppliedOddsReferenceLabel
              race={race}
              appliedMinutesBefore={prediction.applied_minutes_before}
            />
          </>
        )}
      </p>
      <p className="text-muted-foreground font-numeric tabular-nums">
        レース予算上限: {formatYen(prediction.strategy_summary.budget_per_race)}{" "}
        / 推奨合計:{" "}
        {formatYen(prediction.strategy_summary.total_recommended_bet)}
      </p>
      {isDegraded && (
        <p className="text-vg-warning-fg">
          リアルタイム予測以外の経路で生成している。推奨内容が通常と異なる場合がある。
        </p>
      )}
    </div>
  );
}
