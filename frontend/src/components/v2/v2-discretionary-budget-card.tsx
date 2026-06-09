import { DASHBOARD_COPY } from "@/constants/dashboard-ui-labels";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { DiscretionaryBudgetSnapshot } from "@/lib/api-client";
import { cn } from "@/lib/utils";

interface V2DiscretionaryBudgetCardProps {
  snapshot: DiscretionaryBudgetSnapshot | null;
  className?: string;
}

function formatJpy(value: number): string {
  return `${value.toLocaleString("ja-JP")} 円`;
}

export function V2DiscretionaryBudgetCard({
  snapshot,
  className,
}: V2DiscretionaryBudgetCardProps) {
  if (snapshot == null) {
    return (
      <Card variant="edge" className={cn(className)}>
        <CardHeader>
          <CardTitle>{DASHBOARD_COPY.discretionaryBudget}</CardTitle>
          <CardDescription>
            {DASHBOARD_COPY.discretionaryBudgetDescription}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground text-sm">
            データを読み込めなかった
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card variant="edge" className={cn(className)}>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center gap-2">
          {DASHBOARD_COPY.discretionaryBudget}
          <Badge variant="outline">隔離記録</Badge>
        </CardTitle>
        <CardDescription>
          {DASHBOARD_COPY.discretionaryBudgetDescription}
        </CardDescription>
      </CardHeader>
      <CardContent className="grid gap-3 text-sm sm:grid-cols-2">
        <div>
          <p className="text-muted-foreground">
            {DASHBOARD_COPY.discretionaryBudgetCap}
          </p>
          <p className="font-numeric text-lg font-semibold tabular-nums">
            {formatJpy(snapshot.cap_jpy)}
          </p>
        </div>
        <div>
          <p className="text-muted-foreground">
            {DASHBOARD_COPY.discretionaryBudgetUsed}
          </p>
          <p className="font-numeric text-lg font-semibold tabular-nums">
            {formatJpy(snapshot.used_jpy)}
          </p>
        </div>
        <div>
          <p className="text-muted-foreground">
            {DASHBOARD_COPY.discretionaryBudgetRemaining}
          </p>
          <p className="font-numeric text-lg font-semibold tabular-nums">
            {formatJpy(snapshot.remaining_jpy)}
          </p>
        </div>
        <div>
          <p className="text-muted-foreground">
            {DASHBOARD_COPY.discretionaryBudgetBets}
          </p>
          <p className="font-numeric text-lg font-semibold tabular-nums">
            {snapshot.n_bets}
          </p>
        </div>
        <p className="text-muted-foreground col-span-full border-t pt-3 text-xs">
          対象週: {snapshot.week_label} · 基準資金:{" "}
          {formatJpy(snapshot.reference_bankroll_jpy)}
        </p>
      </CardContent>
    </Card>
  );
}
