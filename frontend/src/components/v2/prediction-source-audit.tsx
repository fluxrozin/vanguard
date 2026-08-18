"use client";

import { Badge } from "@/components/ui/badge";
import { BetStrengthStars } from "@/components/v2/bet-strength-stars";
import { PredictionConfidenceStars } from "@/components/v2/prediction-confidence-stars";
import { getStrategyNameLabel } from "@/constants/prediction-source-labels";
import { getAppliedOddsReferenceParts, formatYen } from "@/lib/format-utils";
import {
  advisoryRecommendedTotal,
  isUnanalyzablePrediction,
} from "@/lib/prediction-advisory";
import {
  isStakingExecutionHalted,
  resolveEffectiveStrategyName,
  shouldShowDegradedSourceWarning,
} from "@/lib/resolve-effective-no-bet-reason";
import type {
  LatestPredictionResponse,
  PortfolioBudgetSnapshot,
  RaceDetail,
} from "@/lib/types";
import { VG_STATE_BADGE } from "@/lib/vg-state-badge";
import { cn } from "@/lib/utils";

interface PredictionSourceAuditProps {
  prediction: LatestPredictionResponse;
  /** 参照オッズの JST 実日時併記に使用 */
  race?: RaceDetail | null;
  /** portfolio/budget。購入停止中の strategy 読み替えに使う */
  portfolioBudget?: PortfolioBudgetSnapshot | null;
}

const PRO_ACCENT_BADGE = "border-vg-pro-accent/40 text-vg-pro-primary";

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
  portfolioBudget = null,
}: PredictionSourceAuditProps) {
  const effectiveStrategyName = resolveEffectiveStrategyName(
    prediction.strategy_summary.strategy_name,
    prediction.realtime_ml_diagnostics,
    portfolioBudget,
  );
  const isDegraded = shouldShowDegradedSourceWarning(
    prediction,
    portfolioBudget,
  );
  const stakingHalted = isStakingExecutionHalted(portfolioBudget);
  const isPastPostTime = isPastRacePostTime(prediction.computed_minutes_before);
  const unanalyzable = isUnanalyzablePrediction(prediction, portfolioBudget);
  const recommendedTotal = advisoryRecommendedTotal(
    prediction,
    portfolioBudget,
  );

  return (
    <div
      className="space-y-2 rounded-md border px-3 py-2 text-xs"
      data-testid="prediction-source-audit"
    >
      <div className="flex flex-wrap items-center gap-2">
        <PredictionConfidenceStars
          score={prediction.prediction_confidence_score}
          stars={prediction.prediction_confidence_stars}
          compact
        />
        <BetStrengthStars
          score={prediction.bet_recommendation_score}
          stars={prediction.bet_recommendation_stars}
          compact
        />
        {unanalyzable && (
          <Badge variant="outline" className={VG_STATE_BADGE.warning}>
            分析できない
          </Badge>
        )}
        <Badge
          variant="outline"
          className={cn("font-medium", PRO_ACCENT_BADGE)}
        >
          {getStrategyNameLabel(effectiveStrategyName)}
        </Badge>
        {stakingHalted && (
          <Badge variant="outline" className={VG_STATE_BADGE.warning}>
            購入停止中
          </Badge>
        )}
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
        / 推奨合計: {formatYen(recommendedTotal)}
      </p>
      {stakingHalted && (
        <p className="text-muted-foreground">
          週次の安全装置により購入を停止している。ML 推論は動作するが推奨合計は
          0 円となる。
        </p>
      )}
      {isDegraded && (
        <p className="text-vg-warning-fg">
          リアルタイム予測以外の経路で生成している。推奨内容が通常と異なる場合がある。
        </p>
      )}
    </div>
  );
}
