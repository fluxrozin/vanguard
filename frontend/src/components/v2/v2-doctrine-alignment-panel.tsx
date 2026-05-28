import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  AUTO_HALT_STATUS_LABELS,
  resolveAutoHaltTriggerLabel,
} from "@/constants/auto-halt-labels";
import { resolveHitRateVerdictLabel } from "@/constants/hit-rate-context-labels";
import {
  formatPercent,
  formatShareRecord,
  type DoctrineAlignmentSnapshot,
} from "@/lib/v2-doctrine-alignment";
import { parseHitRateContextFromLatest } from "@/lib/v2-monitoring";
import {
  DASHBOARD_COPY,
  resolveDoctrineSignedKlCellLabel,
} from "@/constants/dashboard-ui-labels";
import { cn } from "@/lib/utils";

interface V2DoctrineAlignmentPanelProps {
  snapshot: DoctrineAlignmentSnapshot;
  latest: Record<string, unknown> | null;
  /** ダッシュボード埋め込み時は auto-halt / 的中率 verdict を親画面に任せる */
  embedded?: boolean;
  className?: string;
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

export function V2DoctrineAlignmentPanel({
  snapshot,
  latest,
  embedded = false,
  className,
}: V2DoctrineAlignmentPanelProps) {
  const hitRateContext = parseHitRateContextFromLatest(latest);
  const haltLabel =
    snapshot.autoHaltStatus != null
      ? (AUTO_HALT_STATUS_LABELS[snapshot.autoHaltStatus] ??
        "状態を特定できない")
      : "—";

  return (
    <div className={cn("space-y-4", className)}>
      <Card variant="edge">
        <CardHeader>
          <CardTitle className="flex flex-wrap items-center gap-2">
            {DASHBOARD_COPY.doctrineAlignmentTitle}
            {snapshot.weekLabel ? (
              <Badge variant="secondary">{snapshot.weekLabel}</Badge>
            ) : null}
            {!snapshot.available ? (
              <Badge variant="outline">データ待ち</Badge>
            ) : null}
          </CardTitle>
          <CardDescription>
            {DASHBOARD_COPY.doctrineAlignmentHint}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-1">
          {snapshot.reason && !snapshot.available ? (
            <p className="text-muted-foreground mb-3 text-sm">
              {snapshot.reason}
            </p>
          ) : null}
          <MetricRow
            label={DASHBOARD_COPY.hitRate}
            value={formatPercent(snapshot.hitRate)}
          />
          <MetricRow
            label="平均払戻倍率（1的中あたり）"
            value={
              snapshot.avgPayoutMultiplier != null
                ? snapshot.avgPayoutMultiplier.toFixed(3)
                : "—"
            }
          />
          <MetricRow
            label={DASHBOARD_COPY.doctrineSchoolClassification}
            value={snapshot.schoolClassification ?? "—"}
          />
          <MetricRow
            label={DASHBOARD_COPY.doctrinePenaltyAlpha}
            value={snapshot.doctrinePenaltyAlpha?.toFixed(2) ?? "—"}
          />
          <MetricRow
            label={DASHBOARD_COPY.doctrineZoneShare}
            value={formatShareRecord(snapshot.zoneShare)}
          />
          <MetricRow
            label={DASHBOARD_COPY.doctrineWithinAnchor}
            value={
              snapshot.zoneShareWithinAnchor == null
                ? "—"
                : snapshot.zoneShareWithinAnchor
                  ? "はい"
                  : "いいえ"
            }
          />
        </CardContent>
      </Card>

      <Card variant="edge">
        <CardHeader>
          <CardTitle>{DASHBOARD_COPY.doctrineSignedKlTitle}</CardTitle>
          <CardDescription>
            {DASHBOARD_COPY.doctrineSignedKlHint}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {snapshot.signedKl ? (
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm sm:grid-cols-3">
              {(
                [
                  ["A+", snapshot.signedKl.cell_a_plus_count],
                  ["A− skip", snapshot.signedKl.cell_a_minus_skip_count],
                  ["B+ buy", snapshot.signedKl.cell_b_plus_buy_count],
                  ["B− fade", snapshot.signedKl.cell_b_minus_fade_count],
                  ["C+ dream", snapshot.signedKl.cell_c_plus_dream_count],
                  [
                    "C− spurious",
                    snapshot.signedKl.cell_c_minus_spurious_count,
                  ],
                ] as const
              ).map(([key, count]) => (
                <div key={key}>
                  <dt className="text-muted-foreground">
                    {resolveDoctrineSignedKlCellLabel(key)}
                  </dt>
                  <dd className="font-numeric font-medium tabular-nums">
                    {count}
                  </dd>
                </div>
              ))}
            </dl>
          ) : (
            <p className="text-muted-foreground text-sm">—</p>
          )}
        </CardContent>
      </Card>

      {embedded ? (
        <Card variant="edge">
          <CardHeader>
            <CardTitle>{DASHBOARD_COPY.doctrineTacticSwitchTitle}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1">
            <MetricRow
              label={DASHBOARD_COPY.doctrineSwitchCount}
              value={snapshot.tacticSwitchCount?.toString() ?? "—"}
            />
            <MetricRow
              label={DASHBOARD_COPY.doctrineSwitchReview}
              value={
                snapshot.tacticSwitchReviewRequired
                  ? DASHBOARD_COPY.doctrineSwitchReviewRequired
                  : "—"
              }
            />
          </CardContent>
        </Card>
      ) : (
        <Card variant="edge">
          <CardHeader>
            <CardTitle>{DASHBOARD_COPY.doctrineDisciplineTitle}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-1">
            <MetricRow label={DASHBOARD_COPY.autoHalt} value={haltLabel} />
            {snapshot.autoHaltTriggered.length > 0 ? (
              <ul className="text-muted-foreground list-inside list-disc py-2 text-sm">
                {snapshot.autoHaltTriggered.map((trigger) => (
                  <li key={trigger}>{resolveAutoHaltTriggerLabel(trigger)}</li>
                ))}
              </ul>
            ) : null}
            <MetricRow
              label={DASHBOARD_COPY.doctrineHitRateVerdict}
              value={
                hitRateContext.available
                  ? resolveHitRateVerdictLabel(hitRateContext.verdict)
                  : "—"
              }
            />
            <MetricRow
              label={DASHBOARD_COPY.doctrineTacticSwitchTitle}
              value={snapshot.tacticSwitchCount?.toString() ?? "—"}
            />
            <MetricRow
              label={DASHBOARD_COPY.doctrineSwitchReview}
              value={
                snapshot.tacticSwitchReviewRequired
                  ? DASHBOARD_COPY.doctrineSwitchReviewRequired
                  : "—"
              }
            />
          </CardContent>
        </Card>
      )}

      {Object.keys(snapshot.lossWeekLabels).length > 0 ? (
        <Card variant="edge">
          <CardHeader>
            <CardTitle>{DASHBOARD_COPY.doctrineLossWeekTitle}</CardTitle>
            <CardDescription>
              {DASHBOARD_COPY.doctrineLossWeekHint}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-1">
            {Object.entries(snapshot.lossWeekLabels).map(([label, count]) => (
              <MetricRow key={label} label={label} value={String(count)} />
            ))}
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
