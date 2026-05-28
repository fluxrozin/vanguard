import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { getBetTypeLabel } from "@/lib/bet-types";
import {
  formatJpy,
  formatPercent,
  type BetTypeMetricsRow,
  WEEKLY_BET_TYPE_ORDER,
} from "@/lib/v2-weekly-performance";
import { cn } from "@/lib/utils";

function roiToneClass(roi: number): string {
  if (roi >= 1.0) {
    return "text-emerald-600";
  }
  if (roi >= 0.8) {
    return "text-amber-600";
  }
  return "text-red-600";
}

interface V2BetTypeMetricsCardProps {
  metrics: Record<string, BetTypeMetricsRow>;
  /** Dev: 収支・投資額等の追加列 */
  showExpandedColumns?: boolean;
  className?: string;
  title?: string;
  description?: string;
}

export function V2BetTypeMetricsCard({
  metrics,
  showExpandedColumns = false,
  className,
  title = "券種別成績（直近週）",
  description,
}: V2BetTypeMetricsCardProps) {
  const hasAnyBets = WEEKLY_BET_TYPE_ORDER.some(
    (key) => (metrics[key]?.n_bets ?? 0) > 0,
  );

  return (
    <Card variant="edge" className={cn(className)}>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <CardDescription>
          {description ??
            (showExpandedColumns
              ? DASHBOARD_COPY.betTypeMetricsExpandedHint
              : DASHBOARD_COPY.betTypeMetricsDefaultHint)}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {!hasAnyBets ? (
          <p className="text-muted-foreground text-sm">
            券種別集計がまだないか、当週は全券種 0 件である。
          </p>
        ) : null}
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left">
                <th className="pr-4 pb-2 font-medium">券種</th>
                <th className="pr-4 pb-2 text-right font-medium">件数</th>
                <th className="pr-4 pb-2 text-right font-medium">回収率</th>
                <th className="pr-4 pb-2 text-right font-medium">的中率</th>
                {showExpandedColumns ? (
                  <>
                    <th className="pr-4 pb-2 text-right font-medium">収支</th>
                    <th className="pr-4 pb-2 text-right font-medium">投資額</th>
                    <th className="pb-2 text-right font-medium">払戻額</th>
                  </>
                ) : null}
              </tr>
            </thead>
            <tbody>
              {WEEKLY_BET_TYPE_ORDER.map((key) => {
                const m = metrics[key];
                const nBets = m?.n_bets ?? 0;
                const label = getBetTypeLabel(key);
                const hasMetrics = nBets > 0 && m != null;
                return (
                  <tr key={key} className="border-b last:border-0">
                    <td className="py-1.5 pr-4">{label}</td>
                    <td className="font-numeric py-1.5 pr-4 text-right tabular-nums">
                      {nBets}
                    </td>
                    <td
                      className={cn(
                        "font-numeric py-1.5 pr-4 text-right font-medium tabular-nums",
                        !hasMetrics
                          ? "text-muted-foreground"
                          : roiToneClass(m.roi),
                      )}
                    >
                      {hasMetrics ? formatPercent(m.roi) : "—"}
                    </td>
                    <td
                      className={cn(
                        "font-numeric py-1.5 pr-4 text-right tabular-nums",
                        !hasMetrics && "text-muted-foreground",
                      )}
                    >
                      {hasMetrics ? formatPercent(m.hit_rate) : "—"}
                    </td>
                    {showExpandedColumns ? (
                      <>
                        <td className="font-numeric py-1.5 pr-4 text-right tabular-nums">
                          {hasMetrics ? formatJpy(m.total_profit) : "—"}
                        </td>
                        <td className="font-numeric py-1.5 pr-4 text-right tabular-nums">
                          {hasMetrics ? formatJpy(m.total_bet) : "—"}
                        </td>
                        <td className="font-numeric py-1.5 text-right tabular-nums">
                          {hasMetrics ? formatJpy(m.total_return) : "—"}
                        </td>
                      </>
                    ) : null}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </CardContent>
    </Card>
  );
}
