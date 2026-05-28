"use client";

import { V2Cg1ProgressDetailCard } from "@/components/v2/v2-cg1-progress-detail-card";
import { V2WeeklyRecentActionsCard } from "@/components/v2/v2-weekly-recent-actions-card";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
} from "@/components/ui/card";
import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import { resolveRollbackStatusLabel } from "@/constants/no-bet-labels";
import type {
  WeeklyProgressSummary,
  WeeklyRecentActionRow,
} from "@/lib/api-client";
import {
  parseCg1WeeklyIncrement,
  type Cg1WeeklyIncrementSnapshot,
} from "@/lib/v2-weekly-monitoring-display";

interface KpiTileProps {
  label: string;
  value: string;
  hint?: string;
}

function KpiTile({ label, value, hint }: KpiTileProps) {
  return (
    <Card variant="edge">
      <CardHeader className="pb-2">
        <CardDescription>{label}</CardDescription>
      </CardHeader>
      <CardContent>
        <p className="text-vg-pro-primary font-numeric text-3xl font-semibold tabular-nums">
          {value}
        </p>
        {hint ? (
          <p className="text-muted-foreground mt-1 text-xs">{hint}</p>
        ) : null}
      </CardContent>
    </Card>
  );
}

function formatRate(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return `${(value * 100).toFixed(1)}%`;
}

function formatCount(value: number | null | undefined): string {
  if (value == null || !Number.isFinite(value)) {
    return "—";
  }
  return value.toLocaleString("ja-JP");
}

function latestWeekLabel(
  latest: Record<string, unknown> | null,
): string | null {
  if (
    latest &&
    "week_label" in latest &&
    typeof latest.week_label === "string"
  ) {
    return latest.week_label;
  }
  return null;
}

export interface V2DevDashboardOpsSectionProps {
  progress: WeeklyProgressSummary | null;
  latest: Record<string, unknown> | null;
  recentActions: WeeklyRecentActionRow[];
  /** 省略時は latest から CG-1 今週増分を算出する */
  cg1WeeklyIncrement?: Cg1WeeklyIncrementSnapshot;
}

/** Dev ダッシュボード統合用 — CG-1 KPI・詳細・推奨アクション推移 */
export function V2DevDashboardOpsSection({
  progress,
  latest,
  recentActions,
  cg1WeeklyIncrement,
}: V2DevDashboardOpsSectionProps) {
  const weeklyIncrement = cg1WeeklyIncrement ?? parseCg1WeeklyIncrement(latest);
  const weekLabelNote = latestWeekLabel(latest);

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-0 px-4 md:grid-cols-3 md:gap-6 md:px-0">
        <KpiTile
          label={DASHBOARD_COPY.cumulativeBets}
          value={formatCount(progress?.cg1_cumulative_n_bets)}
          hint={
            progress?.cg1_target_n_bets != null
              ? `目標 ${formatCount(progress.cg1_target_n_bets)} 件`
              : undefined
          }
        />
        <KpiTile
          label={DASHBOARD_COPY.adoptionGateProgress}
          value={formatRate(progress?.cg1_progress_rate)}
        />
        <KpiTile
          label={DASHBOARD_COPY.recentNoBetRate}
          value={formatRate(progress?.latest_no_bet_rate)}
          hint={
            progress?.latest_rollback_status
              ? `${DASHBOARD_COPY.rollbackStatusPrefix}: ${resolveRollbackStatusLabel(progress.latest_rollback_status)}`
              : DASHBOARD_COPY.recentNoBetRateHint
          }
        />
      </div>

      <V2Cg1ProgressDetailCard
        className="mx-4 md:mx-0"
        progress={progress}
        weeklyIncrement={weeklyIncrement}
      />

      <V2WeeklyRecentActionsCard
        className="mx-4 md:mx-0"
        rows={recentActions}
        latestWeekLabel={weekLabelNote}
      />
    </div>
  );
}
