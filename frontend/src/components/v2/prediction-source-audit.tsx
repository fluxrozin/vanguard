"use client";

import { Badge } from "@/components/ui/badge";
import {
  getStrategyNameLabel,
  isCanonicalRealtimeStrategy,
} from "@/constants/prediction-source-labels";
import { formatYen } from "@/lib/format-utils";
import type { LatestPredictionResponse } from "@/lib/types";

interface PredictionSourceAuditProps {
  prediction: LatestPredictionResponse;
}

function formatMinutesOffset(value: number | null | undefined): string {
  if (value == null) {
    return "—";
  }
  return `${value} 分`;
}

function formatAppliedOddsMinutesLabel(
  value: number | null | undefined,
): string {
  if (value == null) {
    return "—";
  }
  return `発走 ${value} 分前 時点`;
}

export function PredictionSourceAudit({
  prediction,
}: PredictionSourceAuditProps) {
  const strategyName = prediction.strategy_summary.strategy_name;
  const isDegraded =
    prediction.fallback_used || !isCanonicalRealtimeStrategy(strategyName);

  return (
    <div
      className="space-y-2 rounded-md border px-3 py-2 text-xs"
      data-testid="prediction-source-audit"
    >
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-foreground font-medium">
          {getStrategyNameLabel(strategyName)}
        </span>
        {prediction.fallback_used && (
          <Badge variant="outline" className="border-amber-400 text-amber-800">
            フォールバック
          </Badge>
        )}
        {isDegraded && !prediction.fallback_used && (
          <Badge variant="outline" className="border-amber-400 text-amber-800">
            通常と異なる経路
          </Badge>
        )}
      </div>
      <p className="text-muted-foreground">
        発走まで: {formatMinutesOffset(prediction.computed_minutes_before)} /
        参照オッズ:{" "}
        {formatAppliedOddsMinutesLabel(prediction.applied_minutes_before)}
      </p>
      <p className="text-muted-foreground tabular-nums">
        レース予算上限: {formatYen(prediction.strategy_summary.budget_per_race)}{" "}
        / 推奨合計:{" "}
        {formatYen(prediction.strategy_summary.total_recommended_bet)}
      </p>
      {isDegraded && (
        <p className="text-amber-800 dark:text-amber-200">
          リアルタイム予測以外の経路で生成している。推奨内容が通常と異なる場合がある。
        </p>
      )}
    </div>
  );
}
