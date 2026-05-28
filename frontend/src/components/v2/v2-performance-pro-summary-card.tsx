import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  performanceVerdictBadgeVariant,
  resolvePerformanceDrawdownVerdictLabel,
  resolvePerformanceModelVerdictLabel,
  resolvePerformanceOverallVerdictLabel,
  resolvePerformanceRoiVerdictLabel,
} from "@/constants/performance-summary-labels";
import type { PerformanceProSummarySnapshot } from "@/lib/v2-performance-dashboard";
import { cn } from "@/lib/utils";

interface V2PerformanceProSummaryCardProps {
  snapshot: PerformanceProSummarySnapshot | null;
  className?: string;
}

function VerdictRow({
  label,
  verdictLabel,
  verdict,
}: {
  label: string;
  verdictLabel: string;
  verdict: string | null;
}) {
  return (
    <div className="border-border/60 flex flex-wrap items-center justify-between gap-2 border-b py-2 last:border-0">
      <span className="text-muted-foreground">{label}</span>
      <Badge variant={performanceVerdictBadgeVariant(verdict)}>
        {verdictLabel}
      </Badge>
    </div>
  );
}

export function V2PerformanceProSummaryCard({
  snapshot,
  className,
}: V2PerformanceProSummaryCardProps) {
  if (!snapshot) {
    return null;
  }

  return (
    <Card variant="edge" className={cn(className)}>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center gap-2">
          {DASHBOARD_COPY.performanceSummaryTitle}
          <Badge
            variant={performanceVerdictBadgeVariant(snapshot.overallVerdict)}
          >
            {resolvePerformanceOverallVerdictLabel(snapshot.overallVerdict)}
          </Badge>
        </CardTitle>
        <CardDescription>
          {DASHBOARD_COPY.performanceSummaryProHint}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {!snapshot.available ? (
          <p className="text-muted-foreground">
            {snapshot.recommendationComment ??
              DASHBOARD_COPY.performanceSummaryUnavailable}
          </p>
        ) : (
          <>
            <div>
              <VerdictRow
                label="回収"
                verdict={snapshot.roiVerdict}
                verdictLabel={resolvePerformanceRoiVerdictLabel(
                  snapshot.roiVerdict,
                )}
              />
              <VerdictRow
                label="モデル優位性"
                verdict={snapshot.modelVerdict}
                verdictLabel={resolvePerformanceModelVerdictLabel(
                  snapshot.modelVerdict,
                )}
              />
              <VerdictRow
                label="ドローダウン"
                verdict={snapshot.drawdownVerdict}
                verdictLabel={resolvePerformanceDrawdownVerdictLabel(
                  snapshot.drawdownVerdict,
                )}
              />
            </div>
            {snapshot.recommendedPresetLabel ? (
              <p className="text-muted-foreground text-xs">
                推奨プリセット: {snapshot.recommendedPresetLabel}
              </p>
            ) : null}
            {snapshot.recommendationComment ? (
              <p>{snapshot.recommendationComment}</p>
            ) : null}
            {snapshot.strongConditionLabel ? (
              <p className="text-muted-foreground text-xs">
                強い条件: {snapshot.strongConditionLabel}
              </p>
            ) : null}
          </>
        )}
      </CardContent>
    </Card>
  );
}
