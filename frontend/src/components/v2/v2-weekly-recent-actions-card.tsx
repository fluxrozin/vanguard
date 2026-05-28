import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { WeeklyRecentActionRow } from "@/lib/api-client";
import {
  formatRecommendedAction,
  recommendedActionToneClass,
} from "@/lib/v2-weekly-monitoring-display";

interface V2WeeklyRecentActionsCardProps {
  rows: WeeklyRecentActionRow[];
  /** 週次 latest の week_label（テーブル下の注記用） */
  latestWeekLabel?: string | null;
  className?: string;
}

/** legacy /monitoring の推奨アクション推移（直近5週）テーブル */
export function V2WeeklyRecentActionsCard({
  rows,
  latestWeekLabel = null,
  className,
}: V2WeeklyRecentActionsCardProps) {
  return (
    <Card variant="edge" className={className}>
      <CardHeader>
        <CardTitle>{DASHBOARD_COPY.recentActionsTitle}</CardTitle>
        <CardDescription>{DASHBOARD_COPY.recentActionsHint}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {rows.length === 0 ? (
          <p className="text-muted-foreground text-sm">データなし</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="pr-4 pb-2 font-medium">週</th>
                  <th className="pr-4 pb-2 font-medium">推奨アクション</th>
                  <th className="pr-4 pb-2 text-right font-medium">
                    bet_size_scale
                  </th>
                  <th className="pb-2 font-medium">ガードレール</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row, index) => (
                  <tr
                    key={`${row.week_label ?? "unknown"}-${index}`}
                    className="border-b last:border-0"
                  >
                    <td className="font-numeric py-1.5 pr-4 tabular-nums">
                      {row.week_label ?? "—"}
                    </td>
                    <td className="py-1.5 pr-4">
                      <span
                        className={`inline-flex rounded px-2 py-0.5 text-xs font-medium ${recommendedActionToneClass(row.action)}`}
                      >
                        {formatRecommendedAction(
                          row.action ?? "不明",
                          row.reason ?? undefined,
                        )}
                      </span>
                    </td>
                    <td className="font-numeric py-1.5 pr-4 text-right tabular-nums">
                      {row.recommended_bet_size_scale != null
                        ? row.recommended_bet_size_scale
                        : "—"}
                    </td>
                    <td
                      className={`py-1.5 ${
                        row.guardrail_triggered
                          ? "text-amber-600"
                          : "text-muted-foreground"
                      }`}
                    >
                      {row.guardrail_triggered
                        ? `発動: ${row.guardrail_reasons ?? ""}`
                        : "なし"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {latestWeekLabel ? (
          <p className="text-muted-foreground text-xs tabular-nums">
            対象週（latest）: {latestWeekLabel}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
