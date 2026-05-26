import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  AUTO_HALT_RECOVERY_NOTICE,
  AUTO_HALT_STATUS_LABELS,
  resolveAutoHaltTriggerLabel,
} from "@/constants/auto-halt-labels";
import type { AutoHaltSnapshot } from "@/lib/v2-monitoring";
import { cn } from "@/lib/utils";

function statusVariant(
  status: string | null,
): "default" | "secondary" | "destructive" | "outline" {
  if (status === "halt") {
    return "destructive";
  }
  if (status === "warn") {
    return "outline";
  }
  return "secondary";
}

interface V2AutoHaltCardProps {
  snapshot: AutoHaltSnapshot;
  className?: string;
}

export function V2AutoHaltCard({ snapshot, className }: V2AutoHaltCardProps) {
  const statusLabel =
    snapshot.status != null
      ? (AUTO_HALT_STATUS_LABELS[snapshot.status] ?? snapshot.status)
      : "—";

  return (
    <Card variant="edge" className={cn(className)}>
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center gap-2">
          auto-halt
          <Badge variant={statusVariant(snapshot.status)}>{statusLabel}</Badge>
        </CardTitle>
        <CardDescription>
          発火トリガ名のみ表示。復帰手順は operations-guide §4.3.4 に従う。
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {snapshot.triggered.length > 0 ? (
          <ul className="list-inside list-disc space-y-1">
            {snapshot.triggered.map((trigger) => (
              <li key={trigger}>{resolveAutoHaltTriggerLabel(trigger)}</li>
            ))}
          </ul>
        ) : (
          <p className="text-muted-foreground">発火トリガなし</p>
        )}
        <p className="text-muted-foreground border-t pt-3 text-xs">
          {AUTO_HALT_RECOVERY_NOTICE}
        </p>
      </CardContent>
    </Card>
  );
}
