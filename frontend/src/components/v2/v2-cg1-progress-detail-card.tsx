import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { WeeklyProgressSummary } from "@/lib/api-client";
import type { Cg1WeeklyIncrementSnapshot } from "@/lib/v2-weekly-monitoring-display";

function formatCount(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return value.toLocaleString("ja-JP");
}

function formatRate(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return `${(value * 100).toFixed(1)}%`;
}

interface V2Cg1ProgressDetailCardProps {
  progress: WeeklyProgressSummary | null;
  weeklyIncrement: Cg1WeeklyIncrementSnapshot;
  className?: string;
}

/** legacy /monitoring の CG-1 達成度カード相当 */
export function V2Cg1ProgressDetailCard({
  progress,
  weeklyIncrement,
  className,
}: V2Cg1ProgressDetailCardProps) {
  const { nBets, eligible, increment, weekLabel } = weeklyIncrement;

  return (
    <Card variant="edge" className={className}>
      <CardHeader>
        <CardTitle>{DASHBOARD_COPY.cg1DetailTitle}</CardTitle>
        <CardDescription>{DASHBOARD_COPY.cg1DetailHint}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        <p>
          累積件数: {formatCount(progress?.cg1_cumulative_n_bets)} /{" "}
          {formatCount(progress?.cg1_target_n_bets)}（目標）
        </p>
        {nBets != null && eligible != null && increment != null ? (
          <p>
            今週増分: +{formatCount(increment)}
            {eligible ? "（加算対象）" : "（加算対象外）"}
          </p>
        ) : null}
        {progress?.cg1_progress_rate != null ? (
          <p>達成率: {formatRate(progress.cg1_progress_rate)}</p>
        ) : null}
        {progress?.generated_at ? (
          <p className="text-muted-foreground text-xs tabular-nums">
            {DASHBOARD_COPY.progressUpdatedAt}: {progress.generated_at}
          </p>
        ) : null}
        {weekLabel ? (
          <p className="text-muted-foreground text-xs tabular-nums">
            対象週（latest）: {weekLabel}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
