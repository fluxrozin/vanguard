"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import type {
  WeeklyProgressSummary,
  WeeklyRecentActionRow,
} from "@/lib/api-client";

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

export interface V2DevDashboardOpsSectionProps {
  progress: WeeklyProgressSummary | null;
  recentRow: WeeklyRecentActionRow | null;
}

/** Dev ダッシュボード統合用 — CG-1 KPI と直近推奨アクション */
export function V2DevDashboardOpsSection({
  progress,
  recentRow,
}: V2DevDashboardOpsSectionProps) {
  return (
    <>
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
          label="直近見送り率"
          value={formatRate(progress?.latest_no_bet_rate)}
          hint={
            progress?.latest_rollback_status
              ? `縮退状態: ${progress.latest_rollback_status}`
              : undefined
          }
        />
      </div>

      <Card variant="edge" className="mx-4 md:mx-0">
        <CardHeader>
          <CardTitle>直近週の推奨アクション</CardTitle>
        </CardHeader>
        <CardContent className="text-sm">
          {recentRow ? (
            <p>
              <span className="font-numeric tabular-nums">
                {recentRow.week_label ?? "—"}
              </span>
              : {recentRow.action ?? "—"}
              {recentRow.reason ? `（${recentRow.reason}）` : ""}
            </p>
          ) : (
            <p className="text-muted-foreground">データなし</p>
          )}
        </CardContent>
      </Card>
    </>
  );
}
