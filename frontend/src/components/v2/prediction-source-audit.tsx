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

function formatMinutesBefore(value: number | null | undefined): string {
  if (value == null) {
    return "—";
  }
  return `${value} 分前`;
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
        <span className="text-muted-foreground font-medium">採用経路</span>
        <Badge variant={isDegraded ? "secondary" : "default"}>
          {getStrategyNameLabel(strategyName)}
        </Badge>
        {prediction.fallback_used && (
          <Badge variant="outline" className="border-amber-400 text-amber-800">
            フォールバック
          </Badge>
        )}
        {isDegraded && !prediction.fallback_used && (
          <Badge variant="outline" className="border-amber-400 text-amber-800">
            監査正本と異なる経路
          </Badge>
        )}
      </div>
      <p className="text-muted-foreground">
        発走まで: {formatMinutesBefore(prediction.computed_minutes_before)} /
        参照オッズ: {formatMinutesBefore(prediction.applied_minutes_before)}
      </p>
      <p className="text-muted-foreground tabular-nums">
        レース予算上限: {formatYen(prediction.strategy_summary.budget_per_race)}{" "}
        / 推奨合計:{" "}
        {formatYen(prediction.strategy_summary.total_recommended_bet)}
      </p>
      {isDegraded && (
        <p className="text-amber-800 dark:text-amber-200">
          週次採用ゲートの正本（パイプライン）と数値が一致しない場合がある。当日判断は本表示の経路を正とする。
        </p>
      )}
    </div>
  );
}
