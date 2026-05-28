import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { formatPercent } from "@/lib/v2-doctrine-alignment";
import type { HitRateContextSnapshot } from "@/lib/v2-monitoring";
import { cn } from "@/lib/utils";

function verdictVariant(
  verdict: string | null,
): "default" | "secondary" | "destructive" | "outline" {
  if (verdict === "below_low") {
    return "destructive";
  }
  if (verdict === "above_high") {
    return "outline";
  }
  return "secondary";
}

function formatExpectedRange(low: number | null, high: number | null): string {
  if (low == null || high == null) {
    return "—";
  }
  return `${formatPercent(low)} – ${formatPercent(high)}`;
}

interface V2HitRateContextCardProps {
  snapshot: HitRateContextSnapshot;
  className?: string;
  /** Dev UI: 生の的中率・期待レンジ等を表示する（§9.11.6） */
  showRawValues?: boolean;
}

function MetricRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="border-border/60 flex flex-wrap items-baseline justify-between gap-2 border-b py-2 last:border-0">
      <span className="text-muted-foreground text-sm">{label}</span>
      <span className="font-numeric text-sm font-medium tabular-nums">
        {value}
      </span>
    </div>
  );
}

export function V2HitRateContextCard({
  snapshot,
  className,
  showRawValues = false,
}: V2HitRateContextCardProps) {
  return (
    <Card variant="edge" className={cn(className)}>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center gap-2">
          {DASHBOARD_COPY.hitRateContextTitle}
          <Badge variant={verdictVariant(snapshot.verdict)}>
            {snapshot.verdictLabel}
          </Badge>
        </CardTitle>
        <CardDescription>
          {showRawValues
            ? DASHBOARD_COPY.hitRateContextDevHint
            : DASHBOARD_COPY.hitRateContextProHint}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        {!snapshot.available ? (
          <p className="text-muted-foreground">{DASHBOARD_COPY.dataNone}</p>
        ) : (
          <>
            {showRawValues ? (
              <div className="space-y-1">
                <MetricRow
                  label={DASHBOARD_COPY.hitRateThisWeek}
                  value={formatPercent(snapshot.current)}
                />
                <MetricRow
                  label={DASHBOARD_COPY.hitRateExpectedRange}
                  value={formatExpectedRange(
                    snapshot.expectedRangeLow,
                    snapshot.expectedRangeHigh,
                  )}
                />
                <MetricRow
                  label={DASHBOARD_COPY.hitRateBacktestMean}
                  value={formatPercent(snapshot.backtestMean)}
                />
                <MetricRow
                  label={DASHBOARD_COPY.hitRatePsychologicalFloor}
                  value={formatPercent(snapshot.psychologicalFloor)}
                />
              </div>
            ) : null}
            <p>
              {DASHBOARD_COPY.hitRateVerdictPrefix}: {snapshot.verdictLabel}
              {snapshot.tacticBaselineKey
                ? `（${DASHBOARD_COPY.hitRateBaselinePrefix}: ${snapshot.tacticBaselineKey}）`
                : ""}
            </p>
            {snapshot.psychologicalFloorBreached ? (
              <p className="text-destructive text-xs">
                {DASHBOARD_COPY.hitRateFloorWarning}
              </p>
            ) : null}
          </>
        )}
      </CardContent>
    </Card>
  );
}
