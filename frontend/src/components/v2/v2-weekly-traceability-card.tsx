import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  formatRoiMultiplier,
  type WeeklyTraceabilitySnapshot,
} from "@/lib/v2-weekly-performance";

interface V2WeeklyTraceabilityCardProps {
  snapshot: WeeklyTraceabilitySnapshot;
  generatedAt?: string | null;
}

export function V2WeeklyTraceabilityCard({
  snapshot,
  generatedAt = null,
}: V2WeeklyTraceabilityCardProps) {
  const periodLabel =
    snapshot.weekStart && snapshot.weekEnd
      ? `${snapshot.weekStart} 〜 ${snapshot.weekEnd}`
      : "—";

  return (
    <Card variant="edge">
      <CardHeader>
        <CardTitle>{DASHBOARD_COPY.weeklySummaryTitle}</CardTitle>
        <CardDescription>{DASHBOARD_COPY.weeklySummaryHint}</CardDescription>
      </CardHeader>
      <CardContent>
        <dl className="grid grid-cols-1 gap-x-6 gap-y-3 text-sm sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <dt className="text-muted-foreground">
              {DASHBOARD_COPY.weekLabelField}
            </dt>
            <dd className="font-numeric font-medium tabular-nums">
              {snapshot.weekLabel ?? "—"}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">対象期間</dt>
            <dd className="font-numeric tabular-nums">{periodLabel}</dd>
          </div>
          <div>
            <dt className="text-muted-foreground">
              {DASHBOARD_COPY.weeklyBetsField}
            </dt>
            <dd className="font-numeric font-medium tabular-nums">
              {snapshot.nBets?.toLocaleString("ja-JP") ?? "—"}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">
              {DASHBOARD_COPY.correctedRoi}
            </dt>
            <dd className="font-numeric font-medium tabular-nums">
              {formatRoiMultiplier(snapshot.roiProxyCorrected)}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">
              {DASHBOARD_COPY.maxDrawdown}
            </dt>
            <dd className="font-numeric font-medium tabular-nums">
              {snapshot.maxDrawdown?.toFixed(4) ?? "—"}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">データ日数</dt>
            <dd className="font-numeric tabular-nums">
              {snapshot.uniqueRaceDates ?? "—"}
              {snapshot.dataRangeStart && snapshot.dataRangeEnd
                ? `（${snapshot.dataRangeStart}〜${snapshot.dataRangeEnd}）`
                : ""}
            </dd>
          </div>
        </dl>
        {generatedAt ? (
          <p className="text-muted-foreground mt-4 text-xs tabular-nums">
            {DASHBOARD_COPY.progressUpdatedAt}: {generatedAt}
          </p>
        ) : null}
        <p className="text-muted-foreground mt-2 text-xs">
          {DASHBOARD_COPY.weeklySummaryFootnote}
        </p>
      </CardContent>
    </Card>
  );
}
