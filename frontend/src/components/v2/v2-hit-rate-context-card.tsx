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
      <span className="text-muted-foreground">{label}</span>
      <span className="font-numeric font-medium tabular-nums">{value}</span>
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
          <p className="text-muted-foreground">データなし</p>
        ) : (
          <>
            {showRawValues ? (
              <div className="space-y-1">
                <MetricRow
                  label="今週的中率"
                  value={formatPercent(snapshot.current)}
                />
                <MetricRow
                  label="期待レンジ"
                  value={formatExpectedRange(
                    snapshot.expectedRangeLow,
                    snapshot.expectedRangeHigh,
                  )}
                />
                <MetricRow
                  label="バックテスト平均"
                  value={formatPercent(snapshot.backtestMean)}
                />
                <MetricRow
                  label="心理的下限"
                  value={formatPercent(snapshot.psychologicalFloor)}
                />
              </div>
            ) : null}
            <p>
              判定: {snapshot.verdictLabel}
              {snapshot.tacticBaselineKey
                ? `（基準: ${snapshot.tacticBaselineKey}）`
                : ""}
            </p>
            {snapshot.psychologicalFloorBreached && (
              <p className="text-destructive text-xs">
                心理的下限を 2
                週連続で下回っている可能性がある。四半期合議のレビュー対象。
              </p>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}
